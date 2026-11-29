from main.models import Location
from main.views.common import (
    BaseModelCreateView,
    BaseModelDeleteView,
    BaseModelListView,
    BaseModelUpdateView,
)


class LocationListView(BaseModelListView):
    model = Location
    fields = "__all__"


class LocationCreateView(BaseModelCreateView):
    model = Location


class LocationUpdateView(BaseModelUpdateView):
    model = Location


class LocationDeleteView(BaseModelDeleteView):
    model = Location
