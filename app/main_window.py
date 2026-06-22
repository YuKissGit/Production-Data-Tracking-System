from PySide6.QtWidgets import QMainWindow, QStackedWidget

from app.config import DB_PATH
from app.db.database import Database
from app.pages.home import HomePage
from app.pages.maintenance import RefDataTab
from app.pages.packaging import PackagingTab
from app.pages.production import ProductionEntryTab
from app.pages.reports import ReportsTab


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.db = Database(DB_PATH)
        self.setWindowTitle("食品工厂生产管理系统")
        self.resize(1320, 840)
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)
        self.home = HomePage(self.show_module)
        self.production = ProductionEntryTab(self.db, self.show_home)
        self.packaging = PackagingTab(self.db, self.show_home)
        self.refs = RefDataTab(self.db, self.refresh_all, self.show_home)
        self.reports = ReportsTab(self.db, self.refresh_all, self.show_home)
        self.pages = {
            "home": self.home,
            "production": self.production,
            "packaging": self.packaging,
            "maintenance": self.refs,
            "reports": self.reports,
        }
        for page in self.pages.values():
            self.stack.addWidget(page)
        self.show_home()

    def show_home(self):
        self.stack.setCurrentWidget(self.home)

    def show_module(self, module_key):
        self.refresh_all()
        self.stack.setCurrentWidget(self.pages[module_key])

    def refresh_all(self):
        self.db.init_db()
        self.production.refresh_refs()
        self.packaging.refresh_refs()
        self.packaging.load_unpacked()
        self.packaging.load_today()
        self.reports.refresh_refs()
        self.reports.query_production()
        self.reports.query_packaging()


