from django import forms

from main.models import Location


class PeriodReportForm(forms.Form):
    """
    Параметры отчёта за период.

    Обе даты необязательны: если они не заполнены, отчёт строится
    за всё время. Если заполнена только одна дата - это ошибка,
    потому что период задаётся двумя точными датами.
    """

    period_start = forms.DateField(
        label="Начало периода",
        required=False,
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(
            format="%Y-%m-%d",
            attrs={"type": "date"},
        ),
    )
    period_end = forms.DateField(
        label="Конец периода",
        required=False,
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(
            format="%Y-%m-%d",
            attrs={"type": "date"},
        ),
    )

    def clean(self):
        cleaned_data = super().clean()
        period_start = cleaned_data.get("period_start")
        period_end = cleaned_data.get("period_end")

        if bool(period_start) != bool(period_end):
            raise forms.ValidationError(
                "Укажите обе даты периода или оставьте оба поля пустыми."
            )

        if period_start and period_end and period_start > period_end:
            raise forms.ValidationError(
                "Дата начала периода не может быть позже даты окончания."
            )

        return cleaned_data


class IncomeReportForm(PeriodReportForm):
    """Параметры отчёта о доходах."""


class LocationVisitReportForm(PeriodReportForm):
    """Параметры отчёта о посещаемости локаций."""


class DashboardForm(PeriodReportForm):
    """Параметры дашборда: период и, при необходимости, одна локация."""

    location = forms.ModelChoiceField(
        label="Локация",
        required=False,
        queryset=Location.objects.order_by("location_name"),
        empty_label="Все локации",
    )
