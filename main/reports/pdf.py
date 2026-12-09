from __future__ import annotations

from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.utils import timezone
from reportlab.graphics.charts.barcharts import HorizontalBarChart, VerticalBarChart
from reportlab.graphics.charts.legends import Legend
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .charts import AMBER, BLUE, format_short
from .common import PeriodReport, format_date, format_money

_FONTS_REGISTERED = False


def _register_fonts() -> None:
    """Зарегистрировать шрифты с кириллицей для ReportLab."""
    global _FONTS_REGISTERED
    if _FONTS_REGISTERED:
        return

    font_dir = Path(settings.BASE_DIR) / "static" / "fonts"
    regular = font_dir / "NotoSans-Regular.ttf"
    bold = font_dir / "NotoSans-Bold.ttf"

    if not regular.exists() or not bold.exists():
        raise RuntimeError(
            "Не найдены шрифты для PDF. Ожидались файлы "
            f"{regular} и {bold}."
        )

    pdfmetrics.registerFont(TTFont("NotoSans", str(regular)))
    pdfmetrics.registerFont(TTFont("NotoSans-Bold", str(bold)))
    _FONTS_REGISTERED = True


def _build_styles() -> tuple[ParagraphStyle, ParagraphStyle, ParagraphStyle]:
    """Стили заголовка, обычного текста и сообщения о пустом отчёте."""
    title_style = ParagraphStyle(
        "ReportTitle",
        fontName="NotoSans-Bold",
        fontSize=16,
        leading=20,
        spaceAfter=6,
    )
    normal_style = ParagraphStyle(
        "ReportNormal",
        fontName="NotoSans",
        fontSize=10,
        leading=14,
    )
    empty_style = ParagraphStyle(
        "ReportEmpty",
        fontName="NotoSans",
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#4b5563"),
    )
    return title_style, normal_style, empty_style


def build_pdf_filename(prefix: str, report: PeriodReport) -> str:
    """Имя файла с отчётом (только ASCII, чтобы не ломать заголовки)."""
    if report.period_start and report.period_end:
        return (
            f"{prefix}_"
            f"{report.period_start:%Y-%m-%d}_{report.period_end:%Y-%m-%d}.pdf"
        )
    if report.period_start:
        return f"{prefix}_from_{report.period_start:%Y-%m-%d}.pdf"
    if report.period_end:
        return f"{prefix}_to_{report.period_end:%Y-%m-%d}.pdf"
    return f"{prefix}_all_time.pdf"


def render_report_pdf(
    *,
    title: str,
    report: PeriodReport,
    header: list[str],
    rows: list[list[str]],
    total_row: list[str] | None,
    col_widths: list[float],
    empty_message: str,
    note: str | None = None,
) -> bytes:
    """
    Сформировать PDF-файл табличного отчёта.

    Ширины колонок задаются в миллиметрах. Первая колонка
    выравнивается по левому краю, остальные - по правому.
    Итоговая строка выделяется жирным, если она передана,
    note - пояснение под таблицей.
    """
    _register_fonts()
    title_style, normal_style, empty_style = _build_styles()

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title=title,
        author="ToDD",
    )

    elements = [
        Paragraph(title, title_style),
        Paragraph(f"Период: {report.period_label}", normal_style),
        Paragraph(
            f"Сформирован: {format_date(timezone.localdate())}",
            normal_style,
        ),
        Spacer(1, 6 * mm),
    ]

    if not report.has_data:
        elements.append(Paragraph(empty_message, empty_style))
    else:
        header_style = ParagraphStyle(
            "ReportHeader",
            fontName="NotoSans-Bold",
            fontSize=9,
            leading=11,
            textColor=colors.HexColor("#111827"),
        )
        header_right_style = ParagraphStyle("ReportHeaderRight", parent=header_style, alignment=2)
        data = [
            [
                Paragraph(title, header_style if index == 0 else header_right_style)
                for index, title in enumerate(header)
            ],
            *rows,
        ]
        if total_row:
            data.append(total_row)

        style = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5e7eb")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#111827")),
            ("FONTNAME", (0, 0), (-1, 0), "NotoSans-Bold"),
            ("FONTNAME", (0, 1), (-1, -1), "NotoSans"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
            ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ]
        if total_row:
            style += [
                ("FONTNAME", (0, -1), (-1, -1), "NotoSans-Bold"),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#f3f4f6")),
            ]

        table = Table(
            data,
            colWidths=[width * mm for width in col_widths],
            repeatRows=1,
        )
        table.setStyle(TableStyle(style))
        elements.append(table)
        if note:
            elements += [Spacer(1, 3 * mm), Paragraph(note, empty_style)]

    document.build(elements)
    return buffer.getvalue()


def build_income_report_pdf(report) -> bytes:
    """Сформировать PDF-файл отчёта о доходах."""
    return render_report_pdf(
        title="Отчёт о доходах",
        report=report,
        header=[
            "Период",
            "Пополнения, ₽",
            "Возвраты, ₽",
            "Выручка с проходов, ₽",
            "Выручка кафе, ₽",
            "Итого выручка, ₽",
        ],
        rows=[
            [
                row.month_label,
                format_money(row.topups),
                format_money(row.refunds),
                format_money(row.passes),
                format_money(row.drinks),
                format_money(row.total),
            ]
            for row in report.rows
        ],
        total_row=[
            "Всего",
            format_money(report.total_topups),
            format_money(report.total_refunds),
            format_money(report.total_passes),
            format_money(report.total_drinks),
            format_money(report.total),
        ],
        col_widths=[22, 30, 28, 34, 30, 36],
        empty_message="Операций за выбранный период нет.",
    )


def build_location_visit_report_pdf(report) -> bytes:
    """Сформировать PDF-файл отчёта о посещаемости локаций."""
    return render_report_pdf(
        title="Отчёт о посещаемости локаций",
        report=report,
        header=["Локация", "Количество посещений", "Получено денег, ₽"],
        rows=[
            [
                row.location_name,
                str(row.visits),
                format_money(row.revenue),
            ]
            for row in report.rows
        ],
        total_row=[
            "Всего",
            str(report.total_visits),
            format_money(report.total_revenue),
        ],
        col_widths=[70, 50, 55],
        empty_message="Проходов за выбранный период нет.",
    )


def _chart_drawing(width_mm: float, height_mm: float, title: str) -> Drawing:
    """Пустой рисунок графика с заголовком в левом верхнем углу."""
    drawing = Drawing(width_mm * mm, height_mm * mm)
    drawing.add(
        String(
            0,
            height_mm * mm - 10,
            title,
            fontName="NotoSans-Bold",
            fontSize=9,
            fillColor=colors.HexColor("#374151"),
        )
    )
    return drawing


def _style_axis_labels(chart) -> None:
    for axis in (chart.categoryAxis, chart.valueAxis):
        axis.labels.fontName = "NotoSans"
        axis.labels.fontSize = 6.5
        axis.labels.fillColor = colors.HexColor("#4b5563")
        axis.strokeColor = colors.HexColor("#9ca3af")
    chart.valueAxis.valueMin = 0
    chart.valueAxis.labelTextFormat = format_short
    chart.valueAxis.gridStrokeColor = colors.HexColor("#e5e7eb")
    chart.valueAxis.visibleGrid = True
    chart.categoryAxis.visibleTicks = False


def _column_drawing(
    width_mm, height_mm, title, labels, series, max_labels=15, legend=False
) -> Drawing:
    """
    Вертикальные столбцы (несколько серий - стопкой).
    series - список (название, цвет, значения); подписи оси X прореживаются.
    """
    drawing = _chart_drawing(width_mm, height_mm, title)
    chart = VerticalBarChart()
    chart.x = 30
    chart.y = 14
    chart.width = width_mm * mm - chart.x - 6
    chart.height = height_mm * mm - chart.y - (28 if legend else 18)
    chart.data = [[float(value) for value in values] for _, _, values in series]
    chart.categoryAxis.style = "stacked"
    chart.barSpacing = 0.5
    chart.groupSpacing = 2 if len(labels) > 40 else 4

    step = max(1, -(-len(labels) // max_labels))
    chart.categoryAxis.categoryNames = [
        label if index % step == 0 else "" for index, label in enumerate(labels)
    ]
    for index, (_, color, _) in enumerate(series):
        chart.bars[index].fillColor = colors.HexColor(color)
        chart.bars[index].strokeColor = None
    _style_axis_labels(chart)
    drawing.add(chart)

    if legend:
        legend_widget = Legend()
        legend_widget.x = width_mm * mm - 150
        legend_widget.y = height_mm * mm - 4
        legend_widget.alignment = "right"
        legend_widget.columnMaximum = 1
        legend_widget.deltax = 70
        legend_widget.fontName = "NotoSans"
        legend_widget.fontSize = 7
        legend_widget.boxAnchor = "nw"
        legend_widget.strokeColor = None
        legend_widget.colorNamePairs = [
            (colors.HexColor(color), name) for name, color, _ in series
        ]
        drawing.add(legend_widget)

    return drawing


def _bar_drawing(width_mm, height_mm, title, labels, values, color, value_format) -> Drawing:
    """Горизонтальные полосы, первая категория - сверху."""
    drawing = _chart_drawing(width_mm, height_mm, title)
    chart = HorizontalBarChart()
    available_height = height_mm * mm - 12 - 18
    chart.x = 70
    chart.width = width_mm * mm - chart.x - 30
    chart.height = min(available_height, max(len(labels), 1) * 26)
    chart.y = 12 + available_height - chart.height
    chart.data = [[float(value) for value in reversed(values)]]
    chart.categoryAxis.categoryNames = [
        label if len(label) <= 16 else f"{label[:15]}…" for label in reversed(labels)
    ]
    chart.bars[0].fillColor = colors.HexColor(color)
    chart.bars[0].strokeColor = None
    chart.barLabelFormat = value_format
    chart.barLabels.fontName = "NotoSans"
    chart.barLabels.fontSize = 6.5
    chart.barLabels.boxAnchor = "w"
    chart.barLabels.dx = 3
    _style_axis_labels(chart)
    drawing.add(chart)
    return drawing


def _charts_row(drawings, widths_mm) -> Table:
    """Ряд графиков без отступов между ячейками."""
    row = Table([drawings], colWidths=[width * mm for width in widths_mm])
    row.setStyle(
        TableStyle(
            [
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return row


def build_dashboard_pdf(report) -> bytes:
    """
    Сформировать PDF дашборда на одной альбомной странице A4:
    шапка с периодом, строка показателей, график выручки и загрузка
    по дням недели в верхнем ряду, три графика в нижнем.
    Размеры подобраны так, чтобы всё гарантированно помещалось на один лист.
    """
    _register_fonts()
    title_style, normal_style, empty_style = _build_styles()

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=10 * mm,
        bottomMargin=10 * mm,
        title="Выручка и загрузка курорта",
        author="ToDD",
    )

    elements = [
        Paragraph("Выручка и загрузка курорта", title_style),
        Paragraph(
            f"Период: {report.period_label} · Локация: {report.location_label} · "
            f"Сформирован: {format_date(timezone.localdate())}",
            normal_style,
        ),
        Spacer(1, 3 * mm),
    ]

    if not report.has_data:
        elements.append(Paragraph("Данных за выбранный период нет.", empty_style))
        document.build(elements)
        return buffer.getvalue()

    kpi_style = ParagraphStyle(
        "Kpi",
        fontName="NotoSans",
        fontSize=7.5,
        leading=9,
        textColor=colors.HexColor("#6b7280"),
    )
    kpi_value_style = ParagraphStyle(
        "KpiValue",
        fontName="NotoSans-Bold",
        fontSize=12,
        leading=15,
        textColor=colors.HexColor("#1f2937"),
    )
    kpis = [
        ("Выручка, ₽", format_money(report.revenue_total)),
        ("Пополнения, ₽", format_money(report.topups)),
        ("Успешные проходы", str(report.passes_success)),
        ("Доля отказов", f"{report.denied_share:.1f}%".replace(".", ",")),
        ("Активные ски-пассы", str(report.active_ski_passes)),
    ]
    page_width = 273
    kpi_table = Table(
        [
            [
                [Paragraph(label, kpi_style), Paragraph(value, kpi_value_style)]
                for label, value in kpis
            ]
        ],
        colWidths=[page_width / len(kpis) * mm] * len(kpis),
    )
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f3f4f6")),
                ("LINEAFTER", (0, 0), (-2, -1), 2, colors.white),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements += [kpi_table, Spacer(1, 3 * mm)]

    period_word = "по месяцам" if report.is_monthly else "по дням"
    small_width = page_width / 3
    top_charts = [
        _column_drawing(
            small_width * 2 - 3,
            68,
            f"Выручка {period_word}, ₽",
            [point.label for point in report.revenue],
            [
                ("Проходы", BLUE, [point.passes for point in report.revenue]),
                ("Напитки", AMBER, [point.drinks for point in report.revenue]),
            ],
            max_labels=15,
            legend=True,
        ),
        _column_drawing(
            small_width - 3,
            68,
            "Средняя загрузка по дням недели",
            [row.label for row in report.weekdays],
            [("Проходы в день", BLUE, [row.average for row in report.weekdays])],
        ),
    ]
    bottom_charts = [
        _column_drawing(
            small_width - 3,
            76,
            "Успешные проходы по часам",
            [f"{hour:02d}" for hour in range(24)],
            [("Проходы", BLUE, report.hourly)],
            max_labels=12,
        ),
        _bar_drawing(
            small_width - 3,
            76,
            "Посещаемость локаций (успешные проходы)",
            [row.location_name for row in report.locations],
            [row.success for row in report.locations],
            BLUE,
            "%d",
        ),
        _bar_drawing(
            small_width - 3,
            76,
            "Выручка по напиткам, ₽",
            [row.drink_name for row in report.drinks],
            [row.revenue for row in report.drinks],
            AMBER,
            format_short,
        ),
    ]
    elements += [
        _charts_row(top_charts, [small_width * 2, small_width]),
        Spacer(1, 3 * mm),
        _charts_row(bottom_charts, [small_width] * 3),
    ]

    document.build(elements)
    return buffer.getvalue()
