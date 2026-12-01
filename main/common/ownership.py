__all__ = [
    "CLIENT_OWNER_LOOKUPS",
    "get_user_client",
    "is_owner_model",
    "filter_owned",
    "has_owner_access",
    "can_view_model",
]

from django.core.exceptions import ObjectDoesNotExist


CLIENT_OWNER_LOOKUPS = {
    "client": "pk",
    "skipass": "client",
    "balanceoperation": "ski_pass__client",
    "passlog": "ski_pass__client",
    "drinkpurchase": "ski_pass__client",
}


def get_user_client(user):
    """Клиент, привязанный к пользователю, или None."""
    if not user.is_authenticated:
        return None
    try:
        return user.client
    except ObjectDoesNotExist:
        return None


def is_owner_model(model):
    return model._meta.model_name in CLIENT_OWNER_LOOKUPS


def filter_owned(queryset, client):
    """Оставить в queryset только записи, принадлежащие клиенту."""
    lookup = CLIENT_OWNER_LOOKUPS[queryset.model._meta.model_name]
    return queryset.filter(**{lookup: client.pk})


def has_owner_access(user, model):
    """
    Доступ "только к своим данным": у пользователя нет общего права
    на просмотр модели, но модель принадлежит клиенту и пользователь
    к клиенту привязан.
    """
    opts = model._meta
    return (
        not user.has_perm(f"{opts.app_label}.view_{opts.model_name}")
        and is_owner_model(model)
        and get_user_client(user) is not None
    )


def can_view_model(user, model):
    opts = model._meta
    return user.has_perm(
        f"{opts.app_label}.view_{opts.model_name}"
    ) or has_owner_access(user, model)
