from main.reports.forms import LocationVisitReportForm
from main.reports.location_visits import build_location_visit_report
from main.reports.pdf import build_location_visit_report_pdf

from .reports_base import BaseReportPdfView, BaseReportView


class LocationVisitReportView(BaseReportView):
    """
    Страница отчёта о посещаемости локаций.
    Отчёт строится по журналу проходов, поэтому нужен доступ к нему.
    """

    permission_required = "main.view_passlog"
    template_name = "main/reports/location_visits_report.html"
    report_title = "Отчёт о посещаемости локаций"
    form_class = LocationVisitReportForm
    report_builder = staticmethod(build_location_visit_report)
    pdf_url_name = "main:location_visits_report_pdf"


class LocationVisitReportPdfView(BaseReportPdfView):
    """Скачивание PDF-версии отчёта о посещаемости локаций."""

    permission_required = "main.view_passlog"
    form_class = LocationVisitReportForm
    report_builder = staticmethod(build_location_visit_report)
    pdf_builder = staticmethod(build_location_visit_report_pdf)
    filename_prefix = "location_visits_report"
