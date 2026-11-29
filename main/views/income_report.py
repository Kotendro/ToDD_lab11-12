from urllib.parse import urlencode

from django.http import HttpResponse, HttpResponseBadRequest
from django.urls import reverse
from django.views import View
from django.views.generic import TemplateView

from main.reports.forms import IncomeReportForm
from main.reports.income import build_income_report
from main.reports.pdf import build_income_report_pdf, build_pdf_filename
from .common import ModelPermissionMixin


class IncomeReportView(ModelPermissionMixin, TemplateView):
    """
    Страница отчёта о доходах.
    Отчёт строится по балансовым операциям, поэтому нужен доступ к ним.
    """

    permission_required = "main.view_balanceoperation"
    template_name = "main/reports/income_report.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Отчёт о доходах"
        context["form"] = IncomeReportForm(self.request.GET or None)
        context["report_requested"] = self.request.GET.get("submitted") == "1"
        context["report"] = None
        context["pdf_url"] = None

        if context["report_requested"] and context["form"].is_valid():
            report = build_income_report(
                context["form"].cleaned_data["period_start"],
                context["form"].cleaned_data["period_end"],
            )
            context["report"] = report
            context["pdf_url"] = self.get_pdf_url(report)

        return context

    def get_pdf_url(self, report):
        params = {}
        if report.period_start:
            params["period_start"] = report.period_start.isoformat()
        if report.period_end:
            params["period_end"] = report.period_end.isoformat()

        url = reverse("main:income_report_pdf")
        if params:
            return f"{url}?{urlencode(params)}"
        return url


class IncomeReportPdfView(ModelPermissionMixin, View):
    """Скачивание PDF-версии отчёта о доходах."""

    permission_required = "main.view_balanceoperation"
    http_method_names = ["get"]

    def get(self, request):
        form = IncomeReportForm(request.GET)
        if not form.is_valid():
            return HttpResponseBadRequest("Некорректный период отчёта.")

        report = build_income_report(
            form.cleaned_data["period_start"],
            form.cleaned_data["period_end"],
        )
        pdf = build_income_report_pdf(report)

        response = HttpResponse(pdf, content_type="application/pdf")
        response["Content-Disposition"] = (
            f'attachment; filename="{build_pdf_filename(report)}"'
        )
        return response
