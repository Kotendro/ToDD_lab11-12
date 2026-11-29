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

from .income import IncomeReport, format_date, format_money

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


def build_pdf_filename(report: IncomeReport) -> str:
    """Имя файла с отчётом (только ASCII, чтобы не ломать заголовки)."""
    if report.period_start and report.period_end:
        return (
            "income_report_"
            f"{report.period_start:%Y-%m-%d}_{report.period_end:%Y-%m-%d}.pdf"
        )
    if report.period_start:
        return f"income_report_from_{report.period_start:%Y-%m-%d}.pdf"
    if report.period_end:
        return f"income_report_to_{report.period_end:%Y-%m-%d}.pdf"
    return "income_report_all_time.pdf"


def build_income_report_pdf(report: IncomeReport) -> bytes:
    """Сформировать PDF-файл отчёта о доходах."""
    _register_fonts()

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title="Отчёт о доходах",
        author="ToDD",
    )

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

    elements = [
        Paragraph("Отчёт о доходах", title_style),
        Paragraph(f"Период: {report.period_label}", normal_style),
        Paragraph(
            f"Сформирован: {format_date(timezone.localdate())}",
            normal_style,
        ),
        Spacer(1, 6 * mm),
    ]

    if not report.has_operations:
        elements.append(
            Paragraph("Операций за выбранный период нет.", empty_style)
        )
    else:
        data = [
            [
                "Период",
                "Пополнения, ₽",
                "Возвраты, ₽",
                "Итого, ₽",
            ]
        ]
        for row in report.rows:
            data.append(
                [
                    row.month_label,
                    format_money(row.topups),
                    format_money(row.refunds),
                    format_money(row.total),
                ]
            )
        data.append(
            [
                "Всего",
                format_money(report.total_topups),
                format_money(report.total_refunds),
                format_money(report.total),
            ]
        )

        table = Table(
            data,
            colWidths=[40 * mm, 45 * mm, 45 * mm, 45 * mm],
            repeatRows=1,
        )
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5e7eb")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#111827")),
                    ("FONTNAME", (0, 0), (-1, 0), "NotoSans-Bold"),
                    ("FONTNAME", (0, 1), (-1, -1), "NotoSans"),
                    ("FONTNAME", (0, -1), (-1, -1), "NotoSans-Bold"),
                    ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#f3f4f6")),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
                    ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        elements.append(table)

    document.build(elements)
    return buffer.getvalue()
