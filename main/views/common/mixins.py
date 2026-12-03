__all__ = [
    "ModelPermissionMixin",
    "ReturnUrlMixin",
]

from django.contrib.auth.mixins import PermissionRequiredMixin
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from main.common.ownership import has_owner_access


class ModelPermissionMixin(PermissionRequiredMixin):
    """
    Миксин - доступ к вьюхе по правам пользователя.
    """

    perm_action = None

    def has_permission(self):
        if super().has_permission():
            return True

        model = getattr(self, "model", None)
        return (
            self.perm_action == "view"
            and model is not None
            and has_owner_access(self.request.user, model)
        )

    def get_permission_required(self):
        if self.permission_required:
            return super().get_permission_required()

        opts = self.model._meta
        return (f"{opts.app_label}.{self.perm_action}_{opts.model_name}",)


class ReturnUrlMixin:
    """
    Миксин - адрес возврата на list после операции.
    Адрес берётся из параметра next (GET или POST), чтобы пользователь
    вернулся на ту же страницу со всеми query (page, сортировка, фильтры).
    """

    return_url_param = "next"

    def get_list_url(self):
        return reverse(f"main:{self.model._meta.model_name}_list")

    def get_return_url(self):
        url = self.request.POST.get(self.return_url_param) or self.request.GET.get(
            self.return_url_param
        )
        is_safe = url and url_has_allowed_host_and_scheme(
            url,
            allowed_hosts={self.request.get_host()},
            require_https=self.request.is_secure(),
        )
        return url if is_safe else self.get_list_url()
