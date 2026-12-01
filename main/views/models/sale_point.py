from main.models import SalePoint
from main.views.common import (
    BaseModelCreateView,
    BaseModelDeleteView,
    BaseModelListView,
    BaseModelUpdateView,
)


class SalePointListView(BaseModelListView):
    model = SalePoint
    fields = "__all__"


class SalePointCreateView(BaseModelCreateView):
    model = SalePoint


class SalePointUpdateView(BaseModelUpdateView):
    model = SalePoint


class SalePointDeleteView(BaseModelDeleteView):
    model = SalePoint
