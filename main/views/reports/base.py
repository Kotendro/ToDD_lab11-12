from urllib.parse import urlencode

from django.http import HttpResponse, HttpResponseBadRequest
from django.urls import reverse
from django.views import View
from django.views.generic import TemplateView

from main.reports.pdf import build_pdf_filename
from main.reports.threads import run_in_report_thread

from main.views.common import ModelPermissionMixin


class BaseReportView(ModelPermissionMixin, TemplateView):
    """
    Страница табличного отчёта за период.
    Отчёт строится в отдельном потоке (main/reports/threads.py).

    Наследник задаёт права, шаблон, форму периода, функцию построения
    отчёта, заголовок и имя маршрута PDF-версии.
    """

    report_title = None
    form_class = None
    report_builder = None
    pdf_url_name = None

    def get_form(self):
        return self.form_class(self.request.GET or None)

    def build_report(self, cleaned_data):
        return self.report_builder(
            cleaned_data["period_start"],
            cleaned_data["period_end"],
        )

    def get_pdf_params(self, report):
        params = {}
        if report.period_start:
            params["period_start"] = report.period_start.isoformat()
        if report.period_end:
            params["period_end"] = report.period_end.isoformat()
        return params

    def get_pdf_url(self, report):
        url = reverse(self.pdf_url_name)
        params = self.get_pdf_params(report)
        if params:
            return f"{url}?{urlencode(params)}"
        return url

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = self.get_form()

        context["title"] = self.report_title
        context["form"] = form
        context["report_requested"] = self.request.GET.get("submitted") == "1"
        context["report"] = None
        context["pdf_url"] = None

        if context["report_requested"] and form.is_valid():
            report = run_in_report_thread(self.build_report, form.cleaned_data)
            context["report"] = report
            context["pdf_url"] = self.get_pdf_url(report)

        return context


class BaseReportPdfView(ModelPermissionMixin, View):
    """Скачивание PDF-версии отчёта: данные и PDF формируются в отдельном потоке."""

    http_method_names = ["get"]

    form_class = None
    report_builder = None
    pdf_builder = None
    filename_prefix = "report"
    invalid_period_message = "Некорректный период отчёта."

    def build_report(self, cleaned_data):
        return self.report_builder(
            cleaned_data["period_start"],
            cleaned_data["period_end"],
        )

    def build_report_pdf(self, cleaned_data):
        """Отчёт и его PDF - выполняется целиком в потоке отчётов."""
        report = self.build_report(cleaned_data)
        return report, self.pdf_builder(report)

    def get(self, request):
        form = self.form_class(request.GET)
        if not form.is_valid():
            return HttpResponseBadRequest(self.invalid_period_message)

        report, pdf = run_in_report_thread(self.build_report_pdf, form.cleaned_data)

        response = HttpResponse(pdf, content_type="application/pdf")
        response["Content-Disposition"] = (
            f'attachment; filename="{build_pdf_filename(self.filename_prefix, report)}"'
        )
        return response
