from .common import (
    IndexView,
)

from .income_report import (
    IncomeReportView,
    IncomeReportPdfView,
)

from .location_visits_report import (
    LocationVisitReportView,
    LocationVisitReportPdfView,
)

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
