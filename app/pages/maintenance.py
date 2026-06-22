import shutil
import sqlite3

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QMessageBox, QPushButton, QSpinBox, QTabWidget,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from app.ui.helpers import download_import_template, message, parse_active, read_import_file, build_import_records
from app.ui.styles import add_page_header, apply_button_style, style_panel, style_table
from app.utils.dates import today_text


class RefDataTab(QWidget):
    def __init__(self, db, changed_callback, on_home):
        super().__init__()
        self.db = db
        self.changed_callback = changed_callback
        layout = QVBoxLayout(self)
        add_page_header(layout, "数据库维护", "maintenance", on_home)
        tabs = QTabWidget()
        employees = MasterTable(db, "employees", ["员工编号", "员工姓名", "备注", "是否启用"], ["code", "name", "note", "is_active"], changed_callback)
        products = MasterTable(db, "products", ["产品代码", "产品品名", "备注", "是否启用"], ["code", "name", "note", "is_active"], changed_callback)
        methods = PackagingMethodTable(db, changed_callback)
        backup = BackupRestoreTab(db, changed_callback)
        employees.setStyleSheet("background-color: #fff3e0;")
        products.setStyleSheet("background-color: #fffde7;")
        methods.setStyleSheet("background-color: #f5f0e6;")
        backup.setStyleSheet("background-color: #f5f5f5;")
        tabs.addTab(employees, "员工信息")
        tabs.addTab(products, "产品信息")
        tabs.addTab(methods, "包装方式")
        tabs.addTab(backup, "备份与恢复")
        layout.addWidget(tabs)


class MasterTable(QWidget):
    def __init__(self, db, table_name, headers, fields, changed_callback):
        super().__init__()
        self.db = db
        self.table_name = table_name
        self.headers = headers
        self.fields = fields
        self.changed_callback = changed_callback
        self.editing_id = None
        self.build()
        self.load()

    def build(self):
        layout = QVBoxLayout(self)
        form = QGridLayout()
        self.code = QLineEdit()
        self.name = QLineEdit()
        self.note = QLineEdit()
        self.active = QCheckBox("启用")
        self.active.setChecked(True)
        form.addWidget(QLabel(self.headers[0]), 0, 0)
        form.addWidget(self.code, 0, 1)
        form.addWidget(QLabel(self.headers[1]), 0, 2)
        form.addWidget(self.name, 0, 3)
        form.addWidget(QLabel("备注"), 1, 0)
        form.addWidget(self.note, 1, 1, 1, 3)
        form.addWidget(self.active, 2, 1)
        layout.addLayout(form)

        buttons = QHBoxLayout()
        self.save_btn = QPushButton("保存")
        self.clear_btn = QPushButton("清空")
        self.import_btn = QPushButton("批量导入")
        self.template_btn = QPushButton("导入模板下载")
        apply_button_style(self.save_btn, "save")
        apply_button_style(self.clear_btn, "clear")
        apply_button_style(self.import_btn, "backup")
        apply_button_style(self.template_btn, "export")
        buttons.addWidget(self.save_btn)
        buttons.addWidget(self.clear_btn)
        buttons.addWidget(self.import_btn)
        buttons.addWidget(self.template_btn)
        buttons.addStretch()
        layout.addLayout(buttons)

        self.table = QTableWidget(0, len(self.headers) + 1)
        self.table.setHorizontalHeaderLabels(["ID"] + self.headers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        style_table(self.table)
        layout.addWidget(self.table)

        self.save_btn.clicked.connect(self.save)
        self.clear_btn.clicked.connect(self.clear)
        self.import_btn.clicked.connect(self.import_batch)
        self.template_btn.clicked.connect(self.download_template)
        self.table.itemSelectionChanged.connect(self.pick)

    def load(self):
        rows = self.db.rows(f"SELECT id, code, name, note, is_active FROM {self.table_name} ORDER BY id DESC")
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            values = [row["id"], row["code"], row["name"], row["note"], "是" if row["is_active"] else "否"]
            for c, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                self.table.setItem(r, c, item)

    def pick(self):
        selected = self.table.selectedItems()
        if not selected:
            return
        row = selected[0].row()
        self.editing_id = int(self.table.item(row, 0).text())
        self.code.setText(self.table.item(row, 1).text())
        self.name.setText(self.table.item(row, 2).text())
        self.note.setText(self.table.item(row, 3).text())
        self.active.setChecked(self.table.item(row, 4).text() == "是")

    def clear(self):
        self.editing_id = None
        self.table.clearSelection()
        self.code.clear()
        self.name.clear()
        self.note.clear()
        self.active.setChecked(True)

    def save(self):
        code = self.code.text().strip()
        name = self.name.text().strip()
        if not code or not name:
            message(self, "提示", "编号/代码和名称不能为空。", QMessageBox.Warning)
            return
        try:
            if self.editing_id:
                self.db.execute(
                    f"UPDATE {self.table_name} SET code=?, name=?, note=?, is_active=? WHERE id=?",
                    (code, name, self.note.text().strip(), int(self.active.isChecked()), self.editing_id),
                )
            else:
                self.db.execute(
                    f"INSERT INTO {self.table_name} (code, name, note, is_active) VALUES (?, ?, ?, ?)",
                    (code, name, self.note.text().strip(), int(self.active.isChecked())),
                )
        except sqlite3.IntegrityError:
            message(self, "提示", "编号/代码不能重复。", QMessageBox.Warning)
            return
        self.clear()
        self.load()
        self.changed_callback()

    def import_batch(self):
        raw_rows = read_import_file(self)
        if raw_rows is None:
            return
        aliases = {
            "code": {"编号", "员工编号", "产品代码", "代码", "code", "employeecode", "productcode"},
            "name": {"名称", "姓名", "员工姓名", "产品品名", "品名", "name", "employeename", "productname"},
            "note": {"备注", "note", "remark", "remarks"},
            "is_active": {"是否启用", "启用", "状态", "isactive", "active", "enabled"},
        }
        records = build_import_records(raw_rows, aliases, ["code", "name", "note", "is_active"])
        inserted = updated = skipped = 0
        with self.db.connect() as conn:
            for record in records:
                code = record.get("code", "").strip()
                name = record.get("name", "").strip()
                if not code or not name:
                    skipped += 1
                    continue
                note = record.get("note", "").strip()
                is_active = parse_active(record.get("is_active", ""))
                existing = conn.execute(f"SELECT id FROM {self.table_name} WHERE code=?", (code,)).fetchone()
                if existing:
                    conn.execute(
                        f"UPDATE {self.table_name} SET name=?, note=?, is_active=? WHERE code=?",
                        (name, note, is_active, code),
                    )
                    updated += 1
                else:
                    conn.execute(
                        f"INSERT INTO {self.table_name} (code, name, note, is_active) VALUES (?, ?, ?, ?)",
                        (code, name, note, is_active),
                    )
                    inserted += 1
        self.clear()
        self.load()
        self.changed_callback()
        message(self, "导入完成", f"新增 {inserted} 条，更新 {updated} 条，跳过 {skipped} 条。")

    def download_template(self):
        if self.table_name == "employees":
            download_import_template(
                self,
                "员工信息导入模板.xlsx",
                ["员工编号", "员工姓名", "备注", "是否启用"],
                ["E001", "张三", "示例员工", "是"],
            )
        else:
            download_import_template(
                self,
                "产品信息导入模板.xlsx",
                ["产品代码", "产品品名", "备注", "是否启用"],
                ["P001", "示例产品", "示例产品备注", "是"],
            )


class PackagingMethodTable(QWidget):
    def __init__(self, db, changed_callback):
        super().__init__()
        self.db = db
        self.changed_callback = changed_callback
        self.editing_id = None
        self.build()
        self.load()

    def build(self):
        layout = QVBoxLayout(self)
        form = QGridLayout()
        self.name = QLineEdit()
        self.unit_qty = QSpinBox()
        self.unit_qty.setRange(1, 999999)
        self.note = QLineEdit()
        self.active = QCheckBox("启用")
        self.active.setChecked(True)
        form.addWidget(QLabel("包装方式名称"), 0, 0)
        form.addWidget(self.name, 0, 1)
        form.addWidget(QLabel("单元数量"), 0, 2)
        form.addWidget(self.unit_qty, 0, 3)
        form.addWidget(QLabel("备注"), 1, 0)
        form.addWidget(self.note, 1, 1, 1, 3)
        form.addWidget(self.active, 2, 1)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        save = QPushButton("保存")
        clear = QPushButton("清空")
        import_btn = QPushButton("批量导入")
        template_btn = QPushButton("导入模板下载")
        apply_button_style(save, "save")
        apply_button_style(clear, "clear")
        apply_button_style(import_btn, "backup")
        apply_button_style(template_btn, "export")
        buttons.addWidget(save)
        buttons.addWidget(clear)
        buttons.addWidget(import_btn)
        buttons.addWidget(template_btn)
        buttons.addStretch()
        layout.addLayout(buttons)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["ID", "包装方式名称", "单元数量", "备注", "是否启用"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        style_table(self.table)
        layout.addWidget(self.table)
        save.clicked.connect(self.save)
        clear.clicked.connect(self.clear)
        import_btn.clicked.connect(self.import_batch)
        template_btn.clicked.connect(self.download_template)
        self.table.itemSelectionChanged.connect(self.pick)

    def load(self):
        rows = self.db.rows("SELECT id, name, unit_qty, note, is_active FROM packaging_methods ORDER BY id DESC")
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            values = [row["id"], row["name"], row["unit_qty"], row["note"], "是" if row["is_active"] else "否"]
            for c, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                self.table.setItem(r, c, item)

    def pick(self):
        selected = self.table.selectedItems()
        if not selected:
            return
        row = selected[0].row()
        self.editing_id = int(self.table.item(row, 0).text())
        self.name.setText(self.table.item(row, 1).text())
        self.unit_qty.setValue(int(self.table.item(row, 2).text()))
        self.note.setText(self.table.item(row, 3).text())
        self.active.setChecked(self.table.item(row, 4).text() == "是")

    def clear(self):
        self.editing_id = None
        self.table.clearSelection()
        self.name.clear()
        self.unit_qty.setValue(1)
        self.note.clear()
        self.active.setChecked(True)

    def save(self):
        name = self.name.text().strip()
        if not name:
            message(self, "提示", "包装方式名称不能为空。", QMessageBox.Warning)
            return
        try:
            if self.editing_id:
                self.db.execute(
                    "UPDATE packaging_methods SET name=?, unit_qty=?, note=?, is_active=? WHERE id=?",
                    (name, self.unit_qty.value(), self.note.text().strip(), int(self.active.isChecked()), self.editing_id),
                )
            else:
                self.db.execute(
                    "INSERT INTO packaging_methods (name, unit_qty, note, is_active) VALUES (?, ?, ?, ?)",
                    (name, self.unit_qty.value(), self.note.text().strip(), int(self.active.isChecked())),
                )
        except sqlite3.IntegrityError:
            message(self, "提示", "包装方式名称不能重复。", QMessageBox.Warning)
            return
        self.clear()
        self.load()
        self.changed_callback()

    def import_batch(self):
        raw_rows = read_import_file(self)
        if raw_rows is None:
            return
        aliases = {
            "name": {"包装方式", "包装方式名称", "名称", "name", "method", "methodname"},
            "unit_qty": {"单元数量", "单位数量", "数量", "unitqty", "unitquantity", "qty"},
            "note": {"备注", "note", "remark", "remarks"},
            "is_active": {"是否启用", "启用", "状态", "isactive", "active", "enabled"},
        }
        records = build_import_records(raw_rows, aliases, ["name", "unit_qty", "note", "is_active"])
        inserted = updated = skipped = 0
        with self.db.connect() as conn:
            for record in records:
                name = record.get("name", "").strip()
                try:
                    unit_qty = int(float(record.get("unit_qty", "").strip()))
                except ValueError:
                    unit_qty = 0
                if not name or unit_qty <= 0:
                    skipped += 1
                    continue
                note = record.get("note", "").strip()
                is_active = parse_active(record.get("is_active", ""))
                existing = conn.execute("SELECT id FROM packaging_methods WHERE name=?", (name,)).fetchone()
                if existing:
                    conn.execute(
                        "UPDATE packaging_methods SET unit_qty=?, note=?, is_active=? WHERE name=?",
                        (unit_qty, note, is_active, name),
                    )
                    updated += 1
                else:
                    conn.execute(
                        "INSERT INTO packaging_methods (name, unit_qty, note, is_active) VALUES (?, ?, ?, ?)",
                        (name, unit_qty, note, is_active),
                    )
                    inserted += 1
        self.clear()
        self.load()
        self.changed_callback()
        message(self, "导入完成", f"新增 {inserted} 条，更新 {updated} 条，跳过 {skipped} 条。")

    def download_template(self):
        download_import_template(
            self,
            "包装方式导入模板.xlsx",
            ["包装方式名称", "单元数量", "备注", "是否启用"],
            ["20个/盒", 20, "示例包装方式", "是"],
        )


class BackupRestoreTab(QWidget):
    def __init__(self, db, changed_callback):
        super().__init__()
        self.db = db
        self.changed_callback = changed_callback
        layout = QVBoxLayout(self)
        backup = QPushButton("备份数据库")
        restore = QPushButton("恢复数据库")
        apply_button_style(backup, "backup")
        apply_button_style(restore, "restore")
        layout.addWidget(QLabel("备份会复制整个 SQLite 数据库文件。恢复会覆盖当前所有数据。"))
        layout.addWidget(backup)
        layout.addWidget(restore)
        layout.addStretch()
        backup.clicked.connect(self.backup)
        restore.clicked.connect(self.restore)

    def backup(self):
        target, _ = QFileDialog.getSaveFileName(self, "选择备份保存位置", f"factory_production_backup_{today_text()}.db", "SQLite DB (*.db)")
        if target:
            shutil.copy2(self.db.path, target)
            message(self, "完成", "数据库备份完成。")

    def restore(self):
        source, _ = QFileDialog.getOpenFileName(self, "选择备份文件", "", "SQLite DB (*.db);;All Files (*.*)")
        if not source:
            return
        answer = QMessageBox.question(self, "确认恢复", "恢复后将覆盖当前所有数据，是否继续？")
        if answer != QMessageBox.Yes:
            return
        shutil.copy2(source, self.db.path)
        self.db.init_db()
        self.changed_callback()
        message(self, "完成", "数据库恢复完成。")


