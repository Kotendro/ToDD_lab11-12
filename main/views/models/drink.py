from main.models import Drink
from main.views.common import (
    BaseModelCreateView,
    BaseModelDeleteView,
    BaseModelListView,
    BaseModelUpdateView,
)


class DrinkListView(BaseModelListView):
    model = Drink
    fields = "__all__"


class DrinkCreateView(BaseModelCreateView):
    model = Drink


class DrinkUpdateView(BaseModelUpdateView):
    model = Drink


class DrinkDeleteView(BaseModelDeleteView):
    model = Drink
