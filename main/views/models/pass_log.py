from main.models import PassLog
from main.views.common import (
    BaseModelCreateView,
    BaseModelDeleteView,
    BaseModelListView,
    BaseModelUpdateView,
)


class PassLogListView(BaseModelListView):
    model = PassLog
    fields = "__all__"


class PassLogCreateView(BaseModelCreateView):
    model = PassLog


class PassLogUpdateView(BaseModelUpdateView):
    model = PassLog


class PassLogDeleteView(BaseModelDeleteView):
    model = PassLog
