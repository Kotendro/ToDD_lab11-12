from main.reports.forms import IncomeReportForm
from main.reports.income import build_income_report
from main.reports.pdf import build_income_report_pdf

from .reports_base import BaseReportPdfView, BaseReportView


class IncomeReportView(BaseReportView):
    """
    Страница отчёта о доходах.
    Отчёт строится по балансовым операциям, поэтому нужен доступ к ним.
    """

    permission_required = "main.view_balanceoperation"
    template_name = "main/reports/income_report.html"
    report_title = "Отчёт о доходах"
    form_class = IncomeReportForm
    report_builder = staticmethod(build_income_report)
    pdf_url_name = "main:income_report_pdf"


class IncomeReportPdfView(BaseReportPdfView):
    """Скачивание PDF-версии отчёта о доходах."""

    permission_required = "main.view_balanceoperation"
    form_class = IncomeReportForm
    report_builder = staticmethod(build_income_report)
    pdf_builder = staticmethod(build_income_report_pdf)
    filename_prefix = "income_report"
