from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.db.models import Q, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from main.models import BalanceOperation, DrinkPurchase, PassLog

from .common import (
    ZERO,
    PeriodReport,
    filter_by_period,
    format_month,
)


def _iter_months(first_month: date, last_month: date):
    """Все первые числа месяцев от first_month до last_month включительно."""
    current = first_month
    while current <= last_month:
        yield current
        current = (current + timedelta(days=32)).replace(day=1)


def _month_from_value(value: datetime | date) -> date:
    """Первое число месяца из значения TruncMonth."""
    if isinstance(value, datetime):
        if timezone.is_aware(value):
            value = timezone.localtime(value)
        value = value.date()
    return value.replace(day=1)


def _sum_by_month(queryset, datetime_field: str, **sums) -> dict[date, dict[str, Decimal]]:
    """
    Суммы по календарным месяцам одним запросом GROUP BY.
    sums - именованные агрегаты, например topups=Sum("amount", filter=...).
    Результат: {первое число месяца: {имя агрегата: сумма}}.
    """
    values = (
        queryset.annotate(month=TruncMonth(datetime_field))
        .values("month")
        .annotate(**sums)
        .order_by("month")
    )
    return {
        _month_from_value(item["month"]): {name: item[name] or ZERO for name in sums}
        for item in values
    }


@dataclass(frozen=True)
class IncomeReportRow:
    month: date
    topups: Decimal
    refunds: Decimal
    passes: Decimal
    drinks: Decimal

    @property
    def month_label(self) -> str:
        return format_month(self.month)

    @property
    def total(self) -> Decimal:
        return self.passes + self.drinks


@dataclass(frozen=True)
class IncomeReport(PeriodReport):
    rows: list[IncomeReportRow] = field(default_factory=list)
    total_topups: Decimal = ZERO
    total_refunds: Decimal = ZERO
    total_passes: Decimal = ZERO
    total_drinks: Decimal = ZERO
    total: Decimal = ZERO

    @property
    def has_data(self) -> bool:
        return bool(self.rows)


def build_income_report(
    period_start: date | None = None,
    period_end: date | None = None,
) -> IncomeReport:
    """
    Построить отчёт о доходах по месяцам из трёх таблиц.

    Выручка - то, что клиенты реально потратили: списания за успешные
    проходы (PassLog) и покупки в кафе (DrinkPurchase). Итог - их сумма.
    Пополнения и возвраты (BalanceOperation) - это движение денег
    на балансах карт, а не доход: деньги с баланса можно вернуть,
    поэтому они показываются отдельно и в итог не входят.

    Если период не задан, берутся месяцы от первой до последней записи
    в любой из таблиц. Месяцы без данных выводятся с нулями.
    """
    if period_start and period_end and period_start > period_end:
        raise ValueError("Дата начала периода не может быть позже даты окончания.")

    balance = _sum_by_month(
        filter_by_period(
            BalanceOperation.objects.all(), "operation_datetime", period_start, period_end
        ),
        "operation_datetime",
        topups=Sum("amount", filter=Q(amount__gt=0)),
        refunds=Sum("amount", filter=Q(amount__lt=0)),
    )
    passes = _sum_by_month(
        filter_by_period(
            PassLog.objects.filter(result=PassLog.Result.SUCCESS),
            "pass_datetime",
            period_start,
            period_end,
        ),
        "pass_datetime",
        revenue=Sum("charged_amount"),
    )
    drinks = _sum_by_month(
        filter_by_period(
            DrinkPurchase.objects.all(), "purchase_datetime", period_start, period_end
        ),
        "purchase_datetime",
        revenue=Sum("charged_amount"),
    )

    months = set(balance) | set(passes) | set(drinks)
    if not months:
        return IncomeReport(period_start=period_start, period_end=period_end)

    first_month = period_start.replace(day=1) if period_start else min(months)
    last_month = period_end.replace(day=1) if period_end else max(months)

    rows = [
        IncomeReportRow(
            month=month,
            topups=balance.get(month, {}).get("topups", ZERO),
            refunds=abs(balance.get(month, {}).get("refunds", ZERO)),
            passes=passes.get(month, {}).get("revenue", ZERO),
            drinks=drinks.get(month, {}).get("revenue", ZERO),
        )
        for month in _iter_months(first_month, last_month)
    ]

    total_passes = sum((row.passes for row in rows), ZERO)
    total_drinks = sum((row.drinks for row in rows), ZERO)

    return IncomeReport(
        period_start=period_start,
        period_end=period_end,
        rows=rows,
        total_topups=sum((row.topups for row in rows), ZERO),
        total_refunds=sum((row.refunds for row in rows), ZERO),
        total_passes=total_passes,
        total_drinks=total_drinks,
        total=total_passes + total_drinks,
    )
