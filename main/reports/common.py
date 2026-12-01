from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

ZERO = Decimal("0.00")
MONEY_STEP = Decimal("0.01")


def format_date(value: date | None) -> str:
    """Дата в формате ДД.ММ.ГГГГ."""
    if value is None:
        return ""
    return value.strftime("%d.%m.%Y")


def format_month(value: date) -> str:
    """Месяц в формате ММ.ГГГГ."""
    return value.strftime("%m.%Y")


def format_money(value: Decimal | int | float | None) -> str:
    """
    Денежная сумма в русском формате: 1 234 567,89.

    В отчётах возвраты показываются положительной суммой,
    поэтому знак минус здесь нужен только для общего итога.
    """
    if value is None:
        value = ZERO

    amount = Decimal(str(value)).quantize(MONEY_STEP, rounding=ROUND_HALF_UP)
    sign = "-" if amount < 0 else ""
    integer, fraction = f"{abs(amount):.2f}".split(".")

    groups = []
    while len(integer) > 3:
        groups.insert(0, integer[-3:])
        integer = integer[:-3]
    groups.insert(0, integer)

    return f"{sign}{' '.join(groups)},{fraction}"


def filter_by_period(
    queryset,
    field_name: str,
    period_start: date | None = None,
    period_end: date | None = None,
):
    """Ограничить queryset по дате поля field_name (включительно)."""
    if period_start:
        queryset = queryset.filter(**{f"{field_name}__date__gte": period_start})
    if period_end:
        queryset = queryset.filter(**{f"{field_name}__date__lte": period_end})
    return queryset


@dataclass(frozen=True)
class PeriodReport:
    """Общая часть отчёта: период и его текстовая подпись."""

    period_start: date | None = None
    period_end: date | None = None

    @property
    def period_label(self) -> str:
        if self.period_start and self.period_end:
            return (
                f"с {format_date(self.period_start)} "
                f"по {format_date(self.period_end)}"
            )
        if self.period_start:
            return f"с {format_date(self.period_start)}"
        if self.period_end:
            return f"по {format_date(self.period_end)}"
        return "за всё время"
