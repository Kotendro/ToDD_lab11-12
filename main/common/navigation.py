MODEL_GROUPS = {
    "Сущности": ["client", "skipass"],
    "Операции": ["passlog", "balanceoperation", "drinkpurchase"],
    "Справочники": ["location", "turnstile", "salepoint", "drink"],
}

DASHBOARD_PERMISSIONS = (
    "main.view_balanceoperation",
    "main.view_passlog",
    "main.view_drinkpurchase",
)

REPORTS = [
    ("Отчёт о доходах", "main:income_report", ("main.view_balanceoperation",)),
    (
        "Отчёт о посещаемости локаций",
        "main:location_visits_report",
        ("main.view_passlog",),
    ),
    ("Отчёт о выручке и загрузке курорта", "main:dashboard_report", DASHBOARD_PERMISSIONS),
]
