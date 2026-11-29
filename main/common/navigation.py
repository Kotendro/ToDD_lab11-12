MODEL_GROUPS = {
    "Сущности": ["client", "skipass"],
    "Операции": ["passlog", "balanceoperation", "drinkpurchase"],
    "Справочники": ["location", "turnstile", "salepoint", "drink"],
}

REPORTS = [
    ("Отчёт о доходах", "main:income_report"),
    ("Отчёт о посещаемости локаций", "main:location_visits_report"),
]
