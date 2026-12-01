from main.models import Turnstile
from main.views.common import (
    BaseModelCreateView,
    BaseModelDeleteView,
    BaseModelListView,
    BaseModelUpdateView,
)


class TurnstileListView(BaseModelListView):
    model = Turnstile
    fields = "__all__"


class TurnstileCreateView(BaseModelCreateView):
    model = Turnstile


class TurnstileUpdateView(BaseModelUpdateView):
    model = Turnstile


class TurnstileDeleteView(BaseModelDeleteView):
    model = Turnstile
