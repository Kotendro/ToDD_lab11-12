from .balance_operation import (
    BalanceOperationListView,
    BalanceOperationCreateView,
    BalanceOperationUpdateView,
    BalanceOperationDeleteView,
)
from .client import (
    ClientListView,
    ClientCreateView,
    ClientUpdateView,
    ClientDeleteView,
)
from .drink_purchase import (
    DrinkPurchaseListView,
    DrinkPurchaseCreateView,
    DrinkPurchaseUpdateView,
    DrinkPurchaseDeleteView,
)
from .drink import (
    DrinkListView,
    DrinkCreateView,
    DrinkUpdateView,
    DrinkDeleteView,
)
from .location import (
    LocationListView,
    LocationCreateView,
    LocationUpdateView,
    LocationDeleteView,
)
from .pass_log import (
    PassLogListView,
    PassLogCreateView,
    PassLogUpdateView,
    PassLogDeleteView,
)
from .sale_point import (
    SalePointListView,
    SalePointCreateView,
    SalePointUpdateView,
    SalePointDeleteView,
)
from .ski_pass import (
    SkiPassListView,
    SkiPassCreateView,
    SkiPassUpdateView,
    SkiPassDeleteView,
)
from .turnstile import (
    TurnstileListView,
    TurnstileCreateView,
    TurnstileUpdateView,
    TurnstileDeleteView,
)

__all__ = [
    "BalanceOperationListView",
    "BalanceOperationCreateView",
    "BalanceOperationUpdateView",
    "BalanceOperationDeleteView",
    "ClientListView",
    "ClientCreateView",
    "ClientUpdateView",
    "ClientDeleteView",
    "DrinkListView",
    "DrinkCreateView",
    "DrinkUpdateView",
    "DrinkDeleteView",
    "DrinkPurchaseListView",
    "DrinkPurchaseCreateView",
    "DrinkPurchaseUpdateView",
    "DrinkPurchaseDeleteView",
    "LocationListView",
    "LocationCreateView",
    "LocationUpdateView",
    "LocationDeleteView",
    "PassLogListView",
    "PassLogCreateView",
    "PassLogUpdateView",
    "PassLogDeleteView",
    "SalePointListView",
    "SalePointCreateView",
    "SalePointUpdateView",
    "SalePointDeleteView",
    "SkiPassListView",
    "SkiPassCreateView",
    "SkiPassUpdateView",
    "SkiPassDeleteView",
    "TurnstileListView",
    "TurnstileCreateView",
    "TurnstileUpdateView",
    "TurnstileDeleteView",
]
