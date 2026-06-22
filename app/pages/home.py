from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QGridLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from app.config import MODULE_COLORS


class HomePage(QWidget):
    def __init__(self, open_module):
        super().__init__()
        self.open_module = open_module
        self.build()

    def build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(42, 36, 42, 36)
        title = QLabel("食品工厂生产管理系统")
        title.setStyleSheet("font-size: 60px; font-weight: 900; color: #263238;")
        subtitle = QLabel("请选择需要进入的业务模块")
        subtitle.setStyleSheet("font-size: 30px; color: #607d8b; margin-bottom: 18px;")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        grid = QGridLayout()
        grid.setSpacing(22)
        modules = [
            ("production", "生产数量录入"),
            ("packaging", "生产核对"),
            ("maintenance", "数据库维护"),
            ("reports", "报表查询"),
        ]
        for index, (key, name) in enumerate(modules):
            card = QPushButton(name)
            card.setMinimumHeight(170)
            card.setCursor(Qt.PointingHandCursor)
            color = MODULE_COLORS[key]
            hover = QColor(color).lighter(118).name()
            card.setStyleSheet(
                f"""
                QPushButton {{
                    background-color: {color};
                    color: white;
                    border: 3px solid transparent;
                    border-radius: 8px;
                    padding: 22px;
                    text-align: center;
                    font-size: 36px;
                    font-weight: 800;
                }}
                QPushButton:hover {{
                    background-color: {hover};
                    border: 3px solid #ffffff;
                    padding: 26px;
                }}
                QPushButton:pressed {{
                    background-color: {color};
                    border: 3px solid #263238;
                }}
                """
            )
            card.clicked.connect(lambda checked=False, module_key=key: self.open_module(module_key))
            grid.addWidget(card, index // 2, index % 2)
        layout.addLayout(grid)
        layout.addStretch()


