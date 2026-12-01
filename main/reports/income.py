from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from django.db.models import Q, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from main.models import BalanceOperation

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


@dataclass(frozen=True)
class IncomeReportRow:
    month: date
    topups: Decimal
    refunds: Decimal

    @property
    def month_label(self) -> str:
        return format_month(self.month)

    @property
    def total(self) -> Decimal:
        return self.topups - self.refunds


@dataclass(frozen=True)
class IncomeReport(PeriodReport):
    rows: list[IncomeReportRow] = field(default_factory=list)
    total_topups: Decimal = ZERO
    total_refunds: Decimal = ZERO
    total: Decimal = ZERO

    @property
    def has_data(self) -> bool:
        return bool(self.rows)


def build_income_report(
    period_start: date | None = None,
    period_end: date | None = None,
) -> IncomeReport:
    """
    Построить отчёт о доходах по операциям с балансом.

    Строка отчёта - календарный месяц. Пополнения - сумма
    положительных операций, возвраты - модуль суммы отрицательных.
    Если период не задан, берутся все операции за всё время.
    Если период задан, в таблицу попадают все месяцы периода,
    включая месяцы без операций (с нулями).
    """
    if period_start and period_end and period_start > period_end:
        raise ValueError("Дата начала периода не может быть позже даты окончания.")

    queryset = filter_by_period(
        BalanceOperation.objects.all(),
        "operation_datetime",
        period_start,
        period_end,
    )

    monthly_values = (
        queryset.annotate(month=TruncMonth("operation_datetime"))
        .values("month")
        .annotate(
            topups=Sum("amount", filter=Q(amount__gt=0)),
            refunds=Sum("amount", filter=Q(amount__lt=0)),
        )
        .order_by("month")
    )

    monthly: dict[date, tuple[Decimal, Decimal]] = {}
    for item in monthly_values:
        month = _month_from_value(item["month"])
        topups = item["topups"] or ZERO
        refunds = abs(item["refunds"] or ZERO)
        monthly[month] = (topups, refunds)

    if not monthly:
        return IncomeReport(
            period_start=period_start,
            period_end=period_end,
        )

    first_month = (
        period_start.replace(day=1) if period_start else min(monthly)
    )
    last_month = period_end.replace(day=1) if period_end else max(monthly)

    rows = [
        IncomeReportRow(
            month=month,
            topups=monthly.get(month, (ZERO, ZERO))[0],
            refunds=monthly.get(month, (ZERO, ZERO))[1],
        )
        for month in _iter_months(first_month, last_month)
    ]

    total_topups = sum((row.topups for row in rows), ZERO)
    total_refunds = sum((row.refunds for row in rows), ZERO)

    return IncomeReport(
        period_start=period_start,
        period_end=period_end,
        rows=rows,
        total_topups=total_topups,
        total_refunds=total_refunds,
        total=total_topups - total_refunds,
    )
