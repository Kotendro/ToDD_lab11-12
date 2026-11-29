from .base import (
    BaseModelCreateView,
    BaseModelDeleteView,
    BaseModelListView,
    BaseModelUpdateView,
)
from .mixins import ModelPermissionMixin, ReturnUrlMixin

__all__ = [
    "ModelPermissionMixin",
    "ReturnUrlMixin",
    "BaseModelListView",
    "BaseModelCreateView",
    "BaseModelUpdateView",
    "BaseModelDeleteView",
]
