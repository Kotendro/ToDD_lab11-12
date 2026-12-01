from django.urls import path

from . import models
from .views import models as model_views
from .views.index import IndexView
from .views.reports import (
    DashboardReportPdfView,
    DashboardReportView,
    DashboardView,
    IncomeReportPdfView,
    IncomeReportView,
    LocationVisitReportPdfView,
    LocationVisitReportView,
)

app_name = "main"


def crud_paths(prefix, model, list_view, create_view, update_view, delete_view):
    name_prefix = model._meta.model_name
    return [
        path(f"{prefix}/", list_view.as_view(), name=f"{name_prefix}_list"),
        path(f"{prefix}/create/", create_view.as_view(), name=f"{name_prefix}_create"),
        path(
            f"{prefix}/<int:pk>/edit/",
            update_view.as_view(),
            name=f"{name_prefix}_edit",
        ),
        path(
            f"{prefix}/<int:pk>/delete/",
            delete_view.as_view(),
            name=f"{name_prefix}_delete",
        ),
    ]


urlpatterns = [
    path("", IndexView.as_view(), name="index"),
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path(
        "reports/dashboard/",
        DashboardReportView.as_view(),
        name="dashboard_report",
    ),
    path(
        "reports/dashboard/pdf/",
        DashboardReportPdfView.as_view(),
        name="dashboard_report_pdf",
    ),
    path(
        "reports/income/",
        IncomeReportView.as_view(),
        name="income_report",
    ),
    path(
        "reports/income/pdf/",
        IncomeReportPdfView.as_view(),
        name="income_report_pdf",
    ),
    path(
        "reports/location-visits/",
        LocationVisitReportView.as_view(),
        name="location_visits_report",
    ),
    path(
        "reports/location-visits/pdf/",
        LocationVisitReportPdfView.as_view(),
        name="location_visits_report_pdf",
    ),
    *crud_paths(
        "balance",
        models.BalanceOperation,
        model_views.BalanceOperationListView,
        model_views.BalanceOperationCreateView,
        model_views.BalanceOperationUpdateView,
        model_views.BalanceOperationDeleteView,
    ),
    *crud_paths(
        "clients",
        models.Client,
        model_views.ClientListView,
        model_views.ClientCreateView,
        model_views.ClientUpdateView,
        model_views.ClientDeleteView,
    ),
    *crud_paths(
        "drinks",
        models.Drink,
        model_views.DrinkListView,
        model_views.DrinkCreateView,
        model_views.DrinkUpdateView,
        model_views.DrinkDeleteView,
    ),
    *crud_paths(
        "drink-purchases",
        models.DrinkPurchase,
        model_views.DrinkPurchaseListView,
        model_views.DrinkPurchaseCreateView,
        model_views.DrinkPurchaseUpdateView,
        model_views.DrinkPurchaseDeleteView,
    ),
    *crud_paths(
        "locations",
        models.Location,
        model_views.LocationListView,
        model_views.LocationCreateView,
        model_views.LocationUpdateView,
        model_views.LocationDeleteView,
    ),
    *crud_paths(
        "pass-logs",
        models.PassLog,
        model_views.PassLogListView,
        model_views.PassLogCreateView,
        model_views.PassLogUpdateView,
        model_views.PassLogDeleteView,
    ),
    *crud_paths(
        "sale-points",
        models.SalePoint,
        model_views.SalePointListView,
        model_views.SalePointCreateView,
        model_views.SalePointUpdateView,
        model_views.SalePointDeleteView,
    ),
    *crud_paths(
        "ski-passes",
        models.SkiPass,
        model_views.SkiPassListView,
        model_views.SkiPassCreateView,
        model_views.SkiPassUpdateView,
        model_views.SkiPassDeleteView,
    ),
    *crud_paths(
        "turnstiles",
        models.Turnstile,
        model_views.TurnstileListView,
        model_views.TurnstileCreateView,
        model_views.TurnstileUpdateView,
        model_views.TurnstileDeleteView,
    ),
]
