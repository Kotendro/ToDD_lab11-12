from __future__ import annotations

import math
from dataclasses import dataclass, field

from .common import format_money

BLUE = "#2563eb"
AMBER = "#f59e0b"


@dataclass(frozen=True)
class ChartSeries:
    name: str
    color: str
    values: list


@dataclass(frozen=True)
class SvgRect:
    x: float
    y: float
    width: float
    height: float
    fill: str = "transparent"


@dataclass(frozen=True)
class SvgText:
    x: float
    y: float
    text: str
    anchor: str = "middle"


@dataclass(frozen=True)
class SvgLine:
    x1: float
    y1: float
    x2: float
    y2: float


@dataclass(frozen=True)
class SvgMark:
    """Один столбец/полоса: область наведения, закрашенные части и подсказка."""

    hit: SvgRect
    rects: list[SvgRect]
    tooltip: str


@dataclass(frozen=True)
class SvgChart:
    width: int
    height: int
    grid: list[SvgLine] = field(default_factory=list)
    axis: list[SvgLine] = field(default_factory=list)
    marks: list[SvgMark] = field(default_factory=list)
    texts: list[SvgText] = field(default_factory=list)
    legend: list[ChartSeries] = field(default_factory=list)


def format_short(value) -> str:
    """Короткая подпись оси: 950, 12 тыс, 1,2 млн."""
    value = float(value)
    if abs(value) >= 1_000_000:
        return f"{value / 1_000_000:.1f}".rstrip("0").rstrip(".").replace(".", ",") + " млн"
    if abs(value) >= 1_000:
        return f"{value / 1_000:.1f}".rstrip("0").rstrip(".").replace(".", ",") + " тыс"
    return f"{value:.0f}"


def format_average(value) -> str:
    """Среднее с одним знаком после запятой: 17,3."""
    return f"{value:.1f}".replace(".", ",")


def nice_ticks(max_value, count: int = 4) -> list[float]:
    """
    Деления оси от нуля с "круглым" шагом (1, 2, 5 * 10^n),
    последнее деление не меньше max_value.
    """
    max_value = float(max_value)
    if max_value <= 0:
        return [0.0, 1.0]

    raw_step = max_value / count
    magnitude = 10 ** math.floor(math.log10(raw_step))
    step = next(
        multiplier * magnitude
        for multiplier in (1, 2, 2.5, 5, 10)
        if multiplier * magnitude >= raw_step
    )
    ticks = [0.0]
    while ticks[-1] < max_value:
        ticks.append(round(ticks[-1] + step, 10))
    return ticks


def build_column_chart(
    labels: list[str],
    series: list[ChartSeries],
    tooltips: list[str],
    *,
    width: int = 720,
    height: int = 200,
    max_labels: int = 15,
) -> SvgChart:
    """
    Вертикальные столбцы, несколько серий складываются в стопку.
    Подписи по оси X прореживаются до max_labels, вся точная
    информация - в подсказке столбца (tooltips[i]).
    """
    left, right, top, bottom = 44, 6, 8, 20
    plot_width = width - left - right
    plot_height = height - top - bottom
    baseline = top + plot_height

    totals = [
        sum(float(item.values[index]) for item in series) for index in range(len(labels))
    ]
    ticks = nice_ticks(max(totals, default=0))
    scale = plot_height / ticks[-1]

    chart = SvgChart(width=width, height=height, legend=series if len(series) > 1 else [])
    for tick in ticks:
        y = baseline - tick * scale
        chart.grid.append(SvgLine(left, y, width - right, y))
        chart.texts.append(SvgText(left - 6, y + 4, format_short(tick), "end"))
    chart.axis.append(SvgLine(left, baseline, width - right, baseline))

    if not labels:
        return chart

    slot = plot_width / len(labels)
    bar_width = max(slot * 0.7, 1)
    label_every = math.ceil(len(labels) / max_labels)

    for index, label in enumerate(labels):
        x = left + index * slot
        bar_x = x + (slot - bar_width) / 2
        y = baseline
        rects = []
        for item in series:
            segment = float(item.values[index]) * scale
            if segment <= 0:
                continue
            gap = 1 if rects and segment > 2 else 0
            y -= segment
            rects.append(SvgRect(bar_x, y, bar_width, segment - gap, item.color))

        chart.marks.append(
            SvgMark(
                hit=SvgRect(x, top, slot, plot_height),
                rects=rects,
                tooltip=tooltips[index],
            )
        )
        if index % label_every == 0:
            chart.texts.append(SvgText(x + slot / 2, height - 5, label))

    return chart


def build_bar_chart(
    labels: list[str],
    values: list,
    tooltips: list[str],
    *,
    color: str = BLUE,
    value_labels: list[str] | None = None,
    width: int = 360,
    height: int = 200,
    label_width: int = 110,
) -> SvgChart:
    """
    Горизонтальные полосы с подписью категории слева
    и значением справа от полосы.
    """
    right, top, bottom = 56, 4, 4
    plot_width = width - label_width - right
    plot_height = height - top - bottom
    value_labels = value_labels or [format_short(value) for value in values]

    chart = SvgChart(width=width, height=height)
    chart.axis.append(SvgLine(label_width, top, label_width, top + plot_height))
    if not labels:
        return chart

    max_value = max((float(value) for value in values), default=0) or 1
    slot = plot_height / len(labels)
    bar_height = min(slot * 0.65, 24)

    for index, label in enumerate(labels):
        y = top + index * slot
        bar_y = y + (slot - bar_height) / 2
        bar_width = float(values[index]) / max_value * plot_width
        center = bar_y + bar_height / 2 + 4

        chart.marks.append(
            SvgMark(
                hit=SvgRect(0, y, width, slot),
                rects=[SvgRect(label_width, bar_y, bar_width, bar_height, color)],
                tooltip=tooltips[index],
            )
        )
        short_label = label if len(label) <= 16 else f"{label[:15]}…"
        chart.texts.append(SvgText(label_width - 6, center, short_label, "end"))
        chart.texts.append(
            SvgText(label_width + bar_width + 4, center, value_labels[index], "start")
        )

    return chart


def build_dashboard_charts(report) -> dict[str, SvgChart]:
    """SVG-графики дашборда по данным DashboardReport."""
    period_word = "Месяц" if report.is_monthly else "День"
    revenue = build_column_chart(
        [point.label for point in report.revenue],
        [
            ChartSeries("Проходы", BLUE, [point.passes for point in report.revenue]),
            ChartSeries("Напитки", AMBER, [point.drinks for point in report.revenue]),
        ],
        [
            f"{period_word}: {point.label}\n"
            f"Всего: {format_money(point.total)} ₽\n"
            f"Проходы: {format_money(point.passes)} ₽\n"
            f"Напитки: {format_money(point.drinks)} ₽"
            for point in report.revenue
        ],
        width=760,
        height=190,
    )

    weekdays = build_column_chart(
        [row.label for row in report.weekdays],
        [ChartSeries("Проходы", BLUE, [row.average for row in report.weekdays])],
        [
            f"{row.name}\n"
            f"В среднем проходов: {format_average(row.average)}\n"
            f"Всего: {row.passes} за {row.days} дн."
            for row in report.weekdays
        ],
        width=380,
        height=190,
    )

    hours = [f"{hour:02d}" for hour in range(24)]
    hourly = build_column_chart(
        hours,
        [ChartSeries("Проходы", BLUE, report.hourly)],
        [
            f"{hour}:00–{hour}:59\nУспешных проходов: {count}"
            for hour, count in zip(hours, report.hourly)
        ],
        width=420,
        height=200,
        max_labels=8,
    )

    locations = build_bar_chart(
        [row.location_name for row in report.locations],
        [row.success for row in report.locations],
        [
            f"{row.location_name}\n"
            f"Успешных проходов: {row.success}\n"
            f"Отказов: {row.denied} ({row.denied_share:.1f}%)\n"
            f"Выручка: {format_money(row.revenue)} ₽"
            for row in report.locations
        ],
        value_labels=[str(row.success) for row in report.locations],
        width=420,
        height=200,
    )

    drinks = build_bar_chart(
        [row.drink_name for row in report.drinks],
        [row.revenue for row in report.drinks],
        [
            f"{row.drink_name}\n"
            f"Выручка: {format_money(row.revenue)} ₽\n"
            f"Порций: {row.portions}"
            for row in report.drinks
        ],
        color=AMBER,
        width=420,
        height=200,
        label_width=130,
    )

    return {
        "revenue": revenue,
        "weekdays": weekdays,
        "hourly": hourly,
        "locations": locations,
        "drinks": drinks,
    }
