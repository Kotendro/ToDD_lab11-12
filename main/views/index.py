from django.apps import apps
from django.db.models import Sum
from django.urls import NoReverseMatch, reverse
from django.views.generic import TemplateView

from main.common.navigation import MODEL_GROUPS, REPORTS
from main.common.ownership import can_view_model, get_user_client
from main.reports.common import ZERO


class IndexView(TemplateView):
    """
    Вьюха - страничка с ссылками на все таблицы.
    Показываются только разделы, доступные пользователю.
    """

    template_name = "main/common/index.html"

    def get_client_summary(self):
        """ФИО и общий баланс ски-пассов."""
        client = get_user_client(self.request.user)
        if client is None:
            return None

        ski_passes = client.ski_passes.all()
        return {
            "client": client,
            "ski_passes_count": ski_passes.count(),
            "balance": ski_passes.aggregate(total=Sum("balance"))["total"] or ZERO,
        }

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        available_models = {}
        for model in apps.get_app_config("main").get_models():
            if not can_view_model(user, model):
                continue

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
            
            items = []
            for name in model_names:
                if name in available_models:
                    items.append(available_models[name])
                    
            if items:
                sections.append(
                    {
                        "group": group_title,
                        "items": items,
                    }
                )

        report_items = []
        for title, url_name, permissions in REPORTS:
            if user.has_perms(permissions):
                report_items.append({
                    "title": title,
                    "url": reverse(url_name),
                })
                
        if report_items:
            sections.append({"group": "Отчёты", "items": report_items})

        context["sections"] = sections
        context["client_summary"] = self.get_client_summary()
        return context
