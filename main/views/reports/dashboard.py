from datetime import timedelta
from urllib.parse import urlencode

from django.utils import timezone

from main.common.navigation import DASHBOARD_PERMISSIONS
from main.reports.charts import build_dashboard_charts
from main.reports.dashboard import build_dashboard_report
from main.reports.forms import DashboardForm
from main.reports.pdf import build_dashboard_pdf
from main.reports.threads import run_in_report_thread

from .base import BaseReportPdfView, BaseReportView

DEFAULT_PERIOD_DAYS = 30
PERIOD_PRESETS = (7, 30, 90)


class DashboardReportMixin:
    """Общие настройки дашборда для страницы, отчёта и PDF."""

    permission_required = DASHBOARD_PERMISSIONS
    form_class = DashboardForm
    pdf_url_name = "main:dashboard_report_pdf"

    def build_report(self, cleaned_data):
        return build_dashboard_report(
            cleaned_data["period_start"],
            cleaned_data["period_end"],
            cleaned_data.get("location"),
        )

    def get_pdf_params(self, report):
        params = super().get_pdf_params(report)
        if report.location_id:
            params["location"] = report.location_id
        return params


class DashboardView(DashboardReportMixin, BaseReportView):
    """
    Страница дашборда. Без параметров показывает последние
    DEFAULT_PERIOD_DAYS дней по всем локациям.
    """

    template_name = "main/reports/dashboard.html"
    report_title = "Выручка и загрузка курорта"

    def get_form(self):
        if self.request.GET:
            return self.form_class(self.request.GET)

        today = timezone.localdate()
        return self.form_class(
            {
                "period_start": (today - timedelta(days=DEFAULT_PERIOD_DAYS - 1)).isoformat(),
                "period_end": today.isoformat(),
            }
        )

    def get_presets(self):
        """Ссылки на быстрый выбор периода "последние N дней" с текущей локацией."""
        today = timezone.localdate()
        location = self.request.GET.get("location", "")
        presets = []
        for days in PERIOD_PRESETS:
            query = {
                "period_start": (today - timedelta(days=days - 1)).isoformat(),
                "period_end": today.isoformat(),
            }
            if location:
                query["location"] = location
            presets.append({"days": days, "url": f"?{urlencode(query)}"})
        return presets

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = context["form"]

        if form.is_valid():
            report = run_in_report_thread(self.build_report, form.cleaned_data)
            context["report"] = report
            context["pdf_url"] = self.get_pdf_url(report)
            context["charts"] = build_dashboard_charts(report)

        context["presets"] = self.get_presets()
        return context


class DashboardReportView(DashboardReportMixin, BaseReportView):
    """Страница отчёта-дашборда: параметры, предпросмотр и сохранение в PDF."""

    template_name = "main/reports/dashboard_report.html"
    report_title = "Отчёт о выручке и загрузке курорта"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if context["report"] is not None:
            context["charts"] = build_dashboard_charts(context["report"])
        return context


class DashboardReportPdfView(DashboardReportMixin, BaseReportPdfView):
    """Скачивание дашборда одной страницей PDF."""

    pdf_builder = staticmethod(build_dashboard_pdf)
    filename_prefix = "revenue_and_load"
