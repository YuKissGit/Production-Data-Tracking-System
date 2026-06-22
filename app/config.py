from pathlib import Path


APP_DIR = Path(__file__).resolve().parent.parent
DB_PATH = APP_DIR / "factory_production.db"

MODULE_COLORS = {
    "production": "#2e7d32",
    "packaging": "#1565c0",
    "maintenance": "#ef6c00",
    "reports": "#6a1b9a",
}

BUTTON_COLORS = {
    "save": "#2e7d32",
    "calculate": "#1565c0",
    "query": "#6a1b9a",
    "export": "#0d47a1",
    "clear": "#616161",
    "edit": "#ef6c00",
    "delete": "#c62828",
    "home": "#37474f",
    "backup": "#00897b",
    "restore": "#d84315",
}
