from main.models import Client
from main.views.common import (
    BaseModelCreateView,
    BaseModelDeleteView,
    BaseModelListView,
    BaseModelUpdateView,
)


class ClientListView(BaseModelListView):
    model = Client
    fields = "__all__"


class ClientCreateView(BaseModelCreateView):
    model = Client


class ClientUpdateView(BaseModelUpdateView):
    model = Client


class ClientDeleteView(BaseModelDeleteView):
    model = Client
