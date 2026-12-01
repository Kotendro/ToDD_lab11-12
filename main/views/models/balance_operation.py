from main.models import BalanceOperation
from main.views.common import (
    BaseModelCreateView,
    BaseModelDeleteView,
    BaseModelListView,
    BaseModelUpdateView,
)


class BalanceOperationListView(BaseModelListView):
    model = BalanceOperation
    fields = "__all__"


class BalanceOperationCreateView(BaseModelCreateView):
    model = BalanceOperation


class BalanceOperationUpdateView(BaseModelUpdateView):
    model = BalanceOperation


class BalanceOperationDeleteView(BaseModelDeleteView):
    model = BalanceOperation
