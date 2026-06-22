import csv
from pathlib import Path

from openpyxl import Workbook, load_workbook
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QFileDialog, QMessageBox, QTableWidgetItem

from app.ui.styles import decorate_quantity_item, style_table


def message(parent, title, text, icon=QMessageBox.Information):
    box = QMessageBox(parent)
    box.setIcon(icon)
    box.setWindowTitle(title)
    box.setText(text)
    box.exec()


def parse_active(value):
    if value is None or str(value).strip() == "":
        return 1
    text = str(value).strip().lower()
    return 0 if text in {"0", "否", "不", "停用", "disabled", "disable", "false", "no", "n"} else 1


def read_import_file(parent):
    path, _ = QFileDialog.getOpenFileName(parent, "选择批量导入文件", "", "Excel/CSV (*.xlsx *.csv);;Excel Files (*.xlsx);;CSV Files (*.csv)")
    if not path:
        return None
    file_path = Path(path)
    if file_path.suffix.lower() == ".xlsx":
        wb = load_workbook(file_path, data_only=True)
        ws = wb.active
        return [[cell for cell in row] for row in ws.iter_rows(values_only=True)]
    if file_path.suffix.lower() == ".csv":
        with file_path.open("r", encoding="utf-8-sig", newline="") as fh:
            return list(csv.reader(fh))
    message(parent, "提示", "仅支持 .xlsx 或 .csv 文件。", QMessageBox.Warning)
    return None


def download_import_template(parent, default_name, headers, sample_row):
    target, _ = QFileDialog.getSaveFileName(parent, "选择模板保存位置", default_name, "Excel Files (*.xlsx)")
    if not target:
        return
    if not target.lower().endswith(".xlsx"):
        target += ".xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "导入模板"
    ws.append(headers)
    ws.append(sample_row)
    for cell in ws[1]:
        font = cell.font.copy(bold=True)
        cell.font = font
    for column_cells in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in column_cells)
        ws.column_dimensions[column_cells[0].column_letter].width = min(max_len + 4, 36)
    wb.save(target)
    message(parent, "完成", "导入模板下载完成。")


def normalize_header(value):
    return str(value or "").strip().replace(" ", "").replace("_", "").lower()


def build_import_records(raw_rows, aliases, fallback_fields):
    rows = [[("" if cell is None else str(cell).strip()) for cell in row] for row in raw_rows if any(str(cell or "").strip() for cell in row)]
    if not rows:
        return []
    first = [normalize_header(cell) for cell in rows[0]]
    has_header = any(alias in first for names in aliases.values() for alias in names)
    data_rows = rows[1:] if has_header else rows
    index_map = {}
    if has_header:
        for field, names in aliases.items():
            for name in names:
                if name in first:
                    index_map[field] = first.index(name)
                    break
    else:
        index_map = {field: index for index, field in enumerate(fallback_fields)}
    records = []
    for row in data_rows:
        record = {}
        for field, index in index_map.items():
            record[field] = row[index].strip() if index < len(row) else ""
        records.append(record)
    return records




def fill_table(table, rows, keys):
    style_table(table)
    table.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, key in enumerate(keys):
            value = row[key]
            item = QTableWidgetItem("" if value is None else str(value))
            item.setFlags(item.flags() & ~Qt.ItemIsEditable)
            key_text = str(key).lower()
            if isinstance(value, (int, float)) or "qty" in key_text or "total" in key_text:
                decorate_quantity_item(item)
            if value == "已包装":
                item.setForeground(QColor("#2e7d32"))
                font = item.font()
                font.setBold(True)
                item.setFont(font)
            elif value == "未包装":
                item.setForeground(QColor("#ef6c00"))
                font = item.font()
                font.setBold(True)
                item.setFont(font)
            elif value == "否":
                item.setForeground(QColor("#757575"))
            table.setItem(r, c, item)


def export_rows(parent, default_name, headers, rows):
    target, _ = QFileDialog.getSaveFileName(parent, "选择保存位置", default_name, "Excel Files (*.xlsx)")
    if not target:
        return
    if not target.lower().endswith(".xlsx"):
        target += ".xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "数据"
    ws.append(headers)
    for row in rows:
        ws.append(["" if value is None else value for value in row])
    for column_cells in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in column_cells)
        ws.column_dimensions[column_cells[0].column_letter].width = min(max_len + 2, 40)
    wb.save(target)
    message(parent, "完成", "Excel 导出完成。")


