from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton

from app.config import BUTTON_COLORS, MODULE_COLORS


def apply_button_style(button, kind):
    color = BUTTON_COLORS[kind]
    hover = QColor(color).lighter(120).name()
    button.setStyleSheet(
        f"""
        QPushButton {{
            background-color: {color};
            color: white;
            border: 2px solid transparent;
            border-radius: 6px;
            padding: 8px 14px;
            font-weight: 700;
            font-size: 20px;
        }}
        QPushButton:hover {{
            background-color: {hover};
            border: 2px solid #ffffff;
            padding: 9px 15px;
        }}
        QPushButton:pressed {{
            background-color: {color};
            border: 2px solid #263238;
        }}
        QPushButton:disabled {{ background-color: #bdbdbd; }}
        """
    )


def make_title(title, module_key):
    label = QLabel(title)
    label.setStyleSheet(
        f"color: {MODULE_COLORS[module_key]}; font-size: 48px; font-weight: 800; padding: 4px 0 10px 0;"
    )
    return label


def add_page_header(layout, title, module_key, on_home):
    header = QHBoxLayout()
    back = QPushButton("返回主页")
    apply_button_style(back, "home")
    back.clicked.connect(on_home)
    header.addWidget(back)
    header.addWidget(make_title(title, module_key))
    header.addStretch()
    layout.addLayout(header)


def style_panel(widget, color):
    widget.setStyleSheet(
        f"""
        QGroupBox {{
            background-color: {color};
            border: 1px solid #d7d7d7;
            border-radius: 8px;
            margin-top: 12px;
            padding: 12px;
            font-weight: 700;
            font-size: 20px;
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            left: 12px;
            padding: 0 6px;
        }}
        """
    )


def style_table(table):
    table.setAlternatingRowColors(True)
    table.verticalHeader().setDefaultSectionSize(34)
    table.horizontalHeader().setDefaultAlignment(Qt.AlignCenter)
    table.setStyleSheet(
        """
        QTableWidget {
            background-color: #fafafa;
            alternate-background-color: #f1f5f9;
            gridline-color: #d0d7de;
            selection-background-color: #bbdefb;
        }
        QHeaderView::section {
            background-color: #455a64;
            color: white;
            font-weight: 800;
            font-size: 20px;
            padding: 7px;
            border: 0;
        }
        """
    )


def decorate_quantity_item(item):
    font = item.font()
    font.setBold(True)
    item.setFont(font)
    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)


def source_label(index):
    return f"生产数量{index}"


