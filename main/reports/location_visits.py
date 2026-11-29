from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from django.db.models import Count, Sum

from main.models import PassLog

from .common import ZERO, PeriodReport, filter_by_period


@dataclass(frozen=True)
class LocationVisitRow:
    location_name: str
    visits: int
    revenue: Decimal


@dataclass(frozen=True)
class LocationVisitReport(PeriodReport):
    rows: list[LocationVisitRow] = field(default_factory=list)
    total_visits: int = 0
    total_revenue: Decimal = ZERO

    @property
    def has_data(self) -> bool:
        return bool(self.rows)


def build_location_visit_report(
    period_start: date | None = None,
    period_end: date | None = None,
) -> LocationVisitReport:
    """
    Построить отчёт о посещаемости локаций по журналу проходов.

    Учитываются только успешные проходы (result=success).
    Строка отчёта - локация: количество проходов через её турникеты
    и сумма списанных за эти проходы денег.
    Показываются только локации, которые посещали за период.
    Сортировка - по количеству посещений, затем по названию.
    """
    if period_start and period_end and period_start > period_end:
        raise ValueError("Дата начала периода не может быть позже даты окончания.")

    queryset = filter_by_period(
        PassLog.objects.filter(result=PassLog.Result.SUCCESS),
        "pass_datetime",
        period_start,
        period_end,
    )

    values = (
        queryset.values("turnstile__location__location_name")
        .annotate(
            visits=Count("pass_log_id"),
            revenue=Sum("charged_amount"),
        )
        .order_by("-visits", "turnstile__location__location_name")
    )

    rows = [
        LocationVisitRow(
            location_name=item["turnstile__location__location_name"],
            visits=item["visits"],
            revenue=item["revenue"] or ZERO,
        )
        for item in values
    ]

    return LocationVisitReport(
        period_start=period_start,
        period_end=period_end,
        rows=rows,
        total_visits=sum(row.visits for row in rows),
        total_revenue=sum((row.revenue for row in rows), ZERO),
    )
