from main.models import DrinkPurchase
from main.views.common import (
    BaseModelCreateView,
    BaseModelDeleteView,
    BaseModelListView,
    BaseModelUpdateView,
)


class DrinkPurchaseListView(BaseModelListView):
    model = DrinkPurchase
    fields = "__all__"


class DrinkPurchaseCreateView(BaseModelCreateView):
    model = DrinkPurchase


class DrinkPurchaseUpdateView(BaseModelUpdateView):
    model = DrinkPurchase


class DrinkPurchaseDeleteView(BaseModelDeleteView):
    model = DrinkPurchase
