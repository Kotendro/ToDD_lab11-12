from main.models import SkiPass
from main.views.common import (
    BaseModelCreateView,
    BaseModelDeleteView,
    BaseModelListView,
    BaseModelUpdateView,
)


class SkiPassListView(BaseModelListView):
    model = SkiPass
    fields = "__all__"


class SkiPassCreateView(BaseModelCreateView):
    model = SkiPass


class SkiPassUpdateView(BaseModelUpdateView):
    model = SkiPass


class SkiPassDeleteView(BaseModelDeleteView):
    model = SkiPass
