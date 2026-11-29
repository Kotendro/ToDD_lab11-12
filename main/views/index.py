from django.apps import apps
from django.urls import NoReverseMatch, reverse
from django.views.generic import TemplateView

from main.common.navigation import MODEL_GROUPS, REPORTS


class IndexView(TemplateView):
    """
    Вьюха - страничка с ссылками на все таблицы.
    """

    template_name = "main/common/index.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        available_models = {}
        for model in apps.get_app_config("main").get_models():
            model_name = model._meta.model_name
            url_name = f"main:{model_name}_list"
            try:
                available_models[model_name] = {
                    "title": model._meta.verbose_name_plural,
                    "url": reverse(url_name),
                }
            except NoReverseMatch:
                continue

        sections = []
        for group_title, model_names in MODEL_GROUPS.items():
            items = [
                available_models[name]
                for name in model_names
                if name in available_models
            ]
            if items:
                sections.append(
                    {
                        "group": group_title,
                        "items": items,
                    }
                )

        report_items = [
            {
                "title": title,
                "url": reverse(url_name),
            }
            for title, url_name in REPORTS
        ]
        if report_items:
            sections.append({"group": "Отчёты", "items": report_items})

        context["sections"] = sections
        return context
