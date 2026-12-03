from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.db.models import Count, Max, Min, Q, Sum
from django.db.models.functions import ExtractHour, ExtractIsoWeekDay, TruncDate, TruncMonth
from django.utils import timezone

from main.models import BalanceOperation, DrinkPurchase, Location, PassLog

from .common import ZERO, PeriodReport, filter_by_period, format_date, format_month

DAILY_MAX_DAYS = 62
TOP_DRINKS = 6
WEEKDAYS = ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс")
WEEKDAY_NAMES = (
    "Понедельник",
    "Вторник",
    "Среда",
    "Четверг",
    "Пятница",
    "Суббота",
    "Воскресенье",
)


@dataclass(frozen=True)
class RevenuePoint:
    """Выручка за один день или месяц."""

    period: date
    label: str
    passes: Decimal
    drinks: Decimal

    @property
    def total(self) -> Decimal:
        return self.passes + self.drinks


@dataclass(frozen=True)
class LocationLoad:
    location_name: str
    success: int
    denied: int
    revenue: Decimal

    @property
    def denied_share(self) -> float:
        attempts = self.success + self.denied
        return self.denied / attempts * 100 if attempts else 0.0


@dataclass(frozen=True)
class DrinkSales:
    drink_name: str
    portions: int
    revenue: Decimal


@dataclass(frozen=True)
class WeekdayLoad:
    """Загрузка в один день недели: всего проходов и сколько таких дней было в периоде."""

    index: int
    passes: int
    days: int

    @property
    def label(self) -> str:
        return WEEKDAYS[self.index]

    @property
    def name(self) -> str:
        return WEEKDAY_NAMES[self.index]

    @property
    def average(self) -> float:
        return self.passes / self.days if self.days else 0.0


@dataclass(frozen=True)
class DashboardReport(PeriodReport):
    location_id: int | None = None
    location_name: str | None = None
    is_monthly: bool = False
    revenue_passes: Decimal = ZERO
    revenue_drinks: Decimal = ZERO
    topups: Decimal = ZERO
    passes_success: int = 0
    passes_denied: int = 0
    active_ski_passes: int = 0
    revenue: list[RevenuePoint] = field(default_factory=list)
    hourly: list[int] = field(default_factory=list)
    weekdays: list[WeekdayLoad] = field(default_factory=list)
    locations: list[LocationLoad] = field(default_factory=list)
    drinks: list[DrinkSales] = field(default_factory=list)

    @property
    def has_data(self) -> bool:
        return bool(self.passes_success or self.passes_denied or self.revenue_drinks)

    @property
    def revenue_total(self) -> Decimal:
        return self.revenue_passes + self.revenue_drinks

    @property
    def denied_share(self) -> float:
        attempts = self.passes_success + self.passes_denied
        return self.passes_denied / attempts * 100 if attempts else 0.0

    @property
    def location_label(self) -> str:
        return self.location_name or "все локации"


def _to_date(value: datetime | date) -> date:
    if isinstance(value, datetime):
        if timezone.is_aware(value):
            value = timezone.localtime(value)
        return value.date()
    return value


def _iter_periods(first: date, last: date, monthly: bool):
    """Все дни (или первые числа месяцев) от first до last включительно."""
    current = first.replace(day=1) if monthly else first
    while current <= last:
        yield current
        if monthly:
            current = (current + timedelta(days=32)).replace(day=1)
        else:
            current += timedelta(days=1)


def _sum_by_period(queryset, datetime_field: str, amount_field: str, monthly: bool):
    """Словарь {день или месяц: сумма amount_field}."""
    trunc = TruncMonth if monthly else TruncDate
    values = (
        queryset.annotate(period=trunc(datetime_field))
        .values("period")
        .annotate(total=Sum(amount_field))
    )
    result = {}
    for item in values:
        period = _to_date(item["period"])
        if monthly:
            period = period.replace(day=1)
        result[period] = item["total"] or ZERO
    return result


def _build_revenue(passes, drinks, period_start, period_end):
    """
    Выручка по дням, а если период длиннее DAILY_MAX_DAYS - по месяцам.
    Границы берутся из периода, а без него - из первой и последней записи.
    Дни (месяцы) без продаж заполняются нулями.
    """
    first, last = period_start, period_end
    if first is None or last is None:
        bounds = []
        for queryset, name in ((passes, "pass_datetime"), (drinks, "purchase_datetime")):
            dates = queryset.aggregate(first=Min(name), last=Max(name))
            bounds += [value for value in dates.values() if value]
        if not bounds:
            return False, []
        first = first or min(map(_to_date, bounds))
        last = last or max(map(_to_date, bounds))

    monthly = (last - first).days + 1 > DAILY_MAX_DAYS
    passes_by_period = _sum_by_period(passes, "pass_datetime", "charged_amount", monthly)
    drinks_by_period = _sum_by_period(
        drinks, "purchase_datetime", "charged_amount", monthly
    )

    points = [
        RevenuePoint(
            period=period,
            label=format_month(period) if monthly else format_date(period)[:5],
            passes=passes_by_period.get(period, ZERO),
            drinks=drinks_by_period.get(period, ZERO),
        )
        for period in _iter_periods(first, last, monthly)
    ]
    return monthly, points


def _build_weekdays(success, period_start, period_end):
    """
    Средняя загрузка по дням недели: успешные проходы за каждый день недели,
    делённые на число таких дней в периоде (в периоде может быть, например,
    5 понедельников и 4 вторника - сумма их бы не сравнила честно).
    Без периода границы берутся из первого и последнего прохода.
    """
    first, last = period_start, period_end
    if first is None or last is None:
        bounds = success.aggregate(first=Min("pass_datetime"), last=Max("pass_datetime"))
        if bounds["first"] is None:
            return []
        first = first or _to_date(bounds["first"])
        last = last or _to_date(bounds["last"])

    days = [0] * 7
    for offset in range((last - first).days + 1):
        days[(first + timedelta(days=offset)).weekday()] += 1

    counts = dict(
        success.annotate(weekday=ExtractIsoWeekDay("pass_datetime"))
        .values("weekday")
        .annotate(count=Count("pk"))
        .values_list("weekday", "count")
    )
    return [
        WeekdayLoad(index=index, passes=counts.get(index + 1, 0), days=days[index])
        for index in range(7)
    ]


def build_dashboard_report(
    period_start: date | None = None,
    period_end: date | None = None,
    location: Location | None = None,
) -> DashboardReport:
    """
    Собрать данные дашборда за период (и, если задана, по одной локации).

    Выручка - списания за успешные проходы и покупки напитков.
    Пополнения балансов не привязаны к локации, поэтому считаются
    по всему курорту. Активные ски-пассы - те, по которым был
    хотя бы один проход или покупка за период.
    """
    if period_start and period_end and period_start > period_end:
        raise ValueError("Дата начала периода не может быть позже даты окончания.")

    passes = filter_by_period(
        PassLog.objects.all(), "pass_datetime", period_start, period_end
    )
    drinks = filter_by_period(
        DrinkPurchase.objects.all(), "purchase_datetime", period_start, period_end
    )
    if location is not None:
        passes = passes.filter(turnstile__location=location)
        drinks = drinks.filter(sale_point__location=location)

    success = passes.filter(result=PassLog.Result.SUCCESS)

    pass_totals = passes.aggregate(
        revenue=Sum("charged_amount", filter=Q(result=PassLog.Result.SUCCESS)),
        success=Count("pk", filter=Q(result=PassLog.Result.SUCCESS)),
        denied=Count("pk", filter=Q(result=PassLog.Result.DENIED)),
    )
    revenue_drinks = drinks.aggregate(total=Sum("charged_amount"))["total"] or ZERO
    topups = filter_by_period(
        BalanceOperation.objects.filter(amount__gt=0),
        "operation_datetime",
        period_start,
        period_end,
    ).aggregate(total=Sum("amount"))["total"] or ZERO

    active_ski_passes = len(
        set(passes.values_list("ski_pass_id", flat=True))
        | set(drinks.values_list("ski_pass_id", flat=True))
    )

    is_monthly, revenue = _build_revenue(success, drinks, period_start, period_end)

    hourly_counts = dict(
        success.annotate(hour=ExtractHour("pass_datetime"))
        .values("hour")
        .annotate(count=Count("pk"))
        .values_list("hour", "count")
    )

    locations = [
        LocationLoad(
            location_name=item["turnstile__location__location_name"],
            success=item["success"],
            denied=item["denied"],
            revenue=item["revenue"] or ZERO,
        )
        for item in passes.values("turnstile__location__location_name")
        .annotate(
            success=Count("pk", filter=Q(result=PassLog.Result.SUCCESS)),
            denied=Count("pk", filter=Q(result=PassLog.Result.DENIED)),
            revenue=Sum("charged_amount"),
        )
        .order_by("-success", "turnstile__location__location_name")
    ]

    drink_rows = [
        DrinkSales(
            drink_name=item["drink__drink_name"],
            portions=item["portions"],
            revenue=item["revenue"] or ZERO,
        )
        for item in drinks.values("drink__drink_name")
        .annotate(portions=Sum("quantity"), revenue=Sum("charged_amount"))
        .order_by("-revenue", "drink__drink_name")
    ]
    if len(drink_rows) > TOP_DRINKS:
        rest = drink_rows[TOP_DRINKS - 1 :]
        drink_rows = drink_rows[: TOP_DRINKS - 1] + [
            DrinkSales(
                drink_name="Прочие",
                portions=sum(row.portions for row in rest),
                revenue=sum((row.revenue for row in rest), ZERO),
            )
        ]

    return DashboardReport(
        period_start=period_start,
        period_end=period_end,
        location_id=location.pk if location else None,
        location_name=location.location_name if location else None,
        is_monthly=is_monthly,
        revenue_passes=pass_totals["revenue"] or ZERO,
        revenue_drinks=revenue_drinks,
        topups=topups,
        passes_success=pass_totals["success"],
        passes_denied=pass_totals["denied"],
        active_ski_passes=active_ski_passes,
        revenue=revenue,
        hourly=[hourly_counts.get(hour, 0) for hour in range(24)],
        weekdays=_build_weekdays(success, period_start, period_end),
        locations=locations,
        drinks=drink_rows,
    )
