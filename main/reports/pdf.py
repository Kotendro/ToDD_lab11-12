from __future__ import annotations

from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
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
) -> bytes:
    """
    Сформировать PDF-файл табличного отчёта.

    Ширины колонок задаются в миллиметрах. Первая колонка
    выравнивается по левому краю, остальные - по правому.
    Итоговая строка выделяется жирным, если она передана.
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
        data = [header, *rows]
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

    document.build(elements)
    return buffer.getvalue()


def build_income_report_pdf(report) -> bytes:
    """Сформировать PDF-файл отчёта о доходах."""
    return render_report_pdf(
        title="Отчёт о доходах",
        report=report,
        header=["Период", "Пополнения, ₽", "Возвраты, ₽", "Итого, ₽"],
        rows=[
            [
                row.month_label,
                format_money(row.topups),
                format_money(row.refunds),
                format_money(row.total),
            ]
            for row in report.rows
        ],
        total_row=[
            "Всего",
            format_money(report.total_topups),
            format_money(report.total_refunds),
            format_money(report.total),
        ],
        col_widths=[40, 45, 45, 45],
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
