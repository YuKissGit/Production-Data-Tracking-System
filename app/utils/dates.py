from datetime import date

from PySide6.QtCore import QDate


def today_text():
    return date.today().strftime("%Y%m%d")


def qdate_to_text(value):
    return value.toString("yyyy-MM-dd")


def text_to_qdate(value):
    return QDate.fromString(value, "yyyy-MM-dd")


