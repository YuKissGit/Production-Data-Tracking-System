from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QComboBox, QDateEdit, QDialog, QDialogButtonBox, QFormLayout, QGridLayout,
    QGroupBox, QHBoxLayout, QHeaderView, QLabel, QMessageBox, QPushButton,
    QSpinBox, QTabWidget, QTableWidget, QTextEdit, QVBoxLayout, QWidget,
)

from app.ui.helpers import export_rows, fill_table, message
from app.ui.styles import add_page_header, apply_button_style, style_panel, style_table
from app.utils.dates import qdate_to_text, today_text


class ReportsTab(QWidget):
    def __init__(self, db, refresh_all, on_home):
        super().__init__()
        self.db = db
        self.refresh_all = refresh_all
        self.on_home = on_home
        self.build()
        self.refresh_refs()
        self.query_production()
        self.query_packaging()

    def build(self):
        layout = QVBoxLayout(self)
        add_page_header(layout, "报表查询", "reports", self.on_home)
        tabs = QTabWidget()
        tabs.addTab(self.production_page(), "生产记录")
        tabs.addTab(self.packaging_page(), "包装记录")
        layout.addWidget(tabs)

    def common_filters(self):
        box = QGroupBox("筛选条件")
        style_panel(box, "#f3e5f5")
        grid = QGridLayout(box)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)
        grid.setColumnStretch(0, 0)
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(2, 0)
        grid.setColumnStretch(3, 1)
        start = QDateEdit(QDate.currentDate().addMonths(-1))
        end = QDateEdit(QDate.currentDate())
        start.setCalendarPopup(True)
        end.setCalendarPopup(True)
        employee = QComboBox()
        product = QComboBox()
        employee.addItem("全部", None)
        product.addItem("全部", None)
        grid.addWidget(QLabel("开始日期"), 0, 0)
        grid.addWidget(start, 0, 1)
        grid.addWidget(QLabel("结束日期"), 0, 2)
        grid.addWidget(end, 0, 3)
        grid.addWidget(QLabel("生产员工"), 1, 0)
        grid.addWidget(employee, 1, 1)
        grid.addWidget(QLabel("产品"), 1, 2)
        grid.addWidget(product, 1, 3)
        return box, start, end, employee, product

    def production_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.prod_filter, self.prod_start, self.prod_end, self.prod_emp, self.prod_product = self.common_filters()
        layout.addWidget(self.prod_filter)
        buttons = QHBoxLayout()
        query = QPushButton("查询")
        edit = QPushButton("修改")
        delete = QPushButton("删除")
        export = QPushButton("导出Excel")
        apply_button_style(query, "query")
        apply_button_style(edit, "edit")
        apply_button_style(delete, "delete")
        apply_button_style(export, "export")
        buttons.addWidget(query)
        buttons.addWidget(edit)
        buttons.addWidget(delete)
        buttons.addWidget(export)
        buttons.addStretch()
        layout.addLayout(buttons)
        self.prod_table = QTableWidget(0, 11)
        self.prod_table.setHorizontalHeaderLabels(["ID", "编号", "生产日期", "生产员工", "产品代码", "产品品名", "生产数量1", "生产数量2", "生产数量3", "总生产数量", "备注"])
        self.prod_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.prod_table.setSelectionBehavior(QTableWidget.SelectRows)
        style_table(self.prod_table)
        layout.addWidget(self.prod_table)
        query.clicked.connect(self.query_production)
        edit.clicked.connect(self.edit_production)
        delete.clicked.connect(self.delete_production)
        export.clicked.connect(self.export_production)
        return page

    def packaging_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.pack_filter, self.pack_start, self.pack_end, self.pack_emp, self.pack_product = self.common_filters()
        layout.addWidget(self.pack_filter)
        buttons = QHBoxLayout()
        query = QPushButton("查询")
        edit = QPushButton("修改")
        delete = QPushButton("删除")
        export = QPushButton("导出Excel")
        apply_button_style(query, "query")
        apply_button_style(edit, "edit")
        apply_button_style(delete, "delete")
        apply_button_style(export, "export")
        buttons.addWidget(query)
        buttons.addWidget(edit)
        buttons.addWidget(delete)
        buttons.addWidget(export)
        buttons.addStretch()
        layout.addLayout(buttons)
        self.pack_table = QTableWidget(0, 12)
        self.pack_table.setHorizontalHeaderLabels(["ID", "编号", "包装日期", "包装员工", "生产明细编号", "产品代码", "产品品名", "生产数量", "总包装数量", "总不合格数量", "总剩余零头", "备注"])
        self.pack_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.pack_table.setSelectionBehavior(QTableWidget.SelectRows)
        style_table(self.pack_table)
        layout.addWidget(self.pack_table)
        query.clicked.connect(self.query_packaging)
        edit.clicked.connect(self.edit_packaging)
        delete.clicked.connect(self.delete_packaging)
        export.clicked.connect(self.export_packaging)
        return page

    def refresh_refs(self):
        combos = [self.prod_emp, self.pack_emp]
        products = [self.prod_product, self.pack_product]
        for combo in combos + products:
            current = combo.currentData()
            combo.clear()
            combo.addItem("全部", None)
            if combo in combos:
                rows = self.db.rows("SELECT id, code, name FROM employees ORDER BY code")
            else:
                rows = self.db.rows("SELECT id, code, name FROM products ORDER BY code")
            for row in rows:
                combo.addItem(f"{row['code']} - {row['name']}", row["id"])
            index = combo.findData(current)
            if index >= 0:
                combo.setCurrentIndex(index)

    def production_filters(self):
        where = ["production_date BETWEEN ? AND ?"]
        params = [qdate_to_text(self.prod_start.date()), qdate_to_text(self.prod_end.date())]
        if self.prod_emp.currentData():
            where.append("employee_id=?")
            params.append(self.prod_emp.currentData())
        if self.prod_product.currentData():
            where.append("product_id=?")
            params.append(self.prod_product.currentData())
        return where, params

    def query_production(self):
        where, params = self.production_filters()
        rows = self.db.rows(
            f"""
            SELECT id, record_no, production_date, employee_name, product_code, product_name,
                   qty1, qty2, qty3, COALESCE(qty1,0)+COALESCE(qty2,0)+COALESCE(qty3,0) AS total_qty, note
            FROM production_records WHERE {' AND '.join(where)} ORDER BY production_date DESC, id DESC
            """,
            tuple(params),
        )
        fill_table(self.prod_table, rows, ["id", "record_no", "production_date", "employee_name", "product_code", "product_name", "qty1", "qty2", "qty3", "total_qty", "note"])

    def packaging_filters(self):
        where = ["packaging_date BETWEEN ? AND ?"]
        params = [qdate_to_text(self.pack_start.date()), qdate_to_text(self.pack_end.date())]
        if self.pack_emp.currentData():
            where.append("packaging_employee_id=?")
            params.append(self.pack_emp.currentData())
        if self.pack_product.currentData():
            product = self.db.row("SELECT code FROM products WHERE id=?", (self.pack_product.currentData(),))
            if product:
                where.append("product_code=?")
                params.append(product["code"])
        return where, params

    def query_packaging(self):
        where, params = self.packaging_filters()
        rows = self.db.rows(
            f"""
            SELECT id, record_no, packaging_date, packaging_employee_name, production_detail_no,
                   product_code, product_name, production_qty, packed_qty, defective_qty, leftover_qty, note
            FROM packaging_records WHERE {' AND '.join(where)} ORDER BY packaging_date DESC, id DESC
            """,
            tuple(params),
        )
        fill_table(self.pack_table, rows, ["id", "record_no", "packaging_date", "packaging_employee_name", "production_detail_no", "product_code", "product_name", "production_qty", "packed_qty", "defective_qty", "leftover_qty", "note"])

    def selected_id(self, table):
        selected = table.selectedItems()
        if not selected:
            return None
        return int(table.item(selected[0].row(), 0).text())

    def edit_production(self):
        record_id = self.selected_id(self.prod_table)
        if not record_id:
            message(self, "提示", "请选择一条生产记录。", QMessageBox.Warning)
            return
        row = self.db.row("SELECT * FROM production_records WHERE id=?", (record_id,))
        dialog = ProductionEditDialog(self, row)
        if dialog.exec() != QDialog.Accepted:
            return
        qty1, qty2, qty3, note = dialog.values()
        if not any(q > 0 for q in [qty1, qty2, qty3]):
            message(self, "提示", "至少保留一个大于 0 的生产数量。", QMessageBox.Warning)
            return
        with self.db.connect() as conn:
            details = conn.execute("SELECT id, detail_index, qty, is_packaged FROM production_details WHERE production_record_id=? ORDER BY detail_index", (record_id,)).fetchall()
            by_index = {d["detail_index"]: d for d in details}
            requested = {1: qty1, 2: qty2, 3: qty3}
            for index, detail in by_index.items():
                if detail["is_packaged"] and requested.get(index, 0) != detail["qty"]:
                    message(self, "提示", "已存在包装记录的生产明细数量不能修改。", QMessageBox.Warning)
                    return
            conn.execute("UPDATE production_records SET qty1=?, qty2=?, qty3=?, note=? WHERE id=?", (qty1 or None, qty2 or None, qty3 or None, note, record_id))
            for index, qty in enumerate([qty1, qty2, qty3], start=1):
                existing = by_index.get(index)
                if qty > 0 and existing and not existing["is_packaged"]:
                    conn.execute("UPDATE production_details SET qty=? WHERE id=?", (qty, existing["id"]))
                elif qty > 0 and not existing:
                    detail_no = self.db.next_no(conn, "PD", "production_details", "detail_no", row["production_date"])
                    conn.execute("INSERT INTO production_details (detail_no, production_record_id, detail_index, qty) VALUES (?, ?, ?, ?)", (detail_no, record_id, index, qty))
                elif qty == 0 and existing and not existing["is_packaged"]:
                    conn.execute("DELETE FROM production_details WHERE id=?", (existing["id"],))
        self.query_production()
        self.refresh_all()

    def delete_production(self):
        record_id = self.selected_id(self.prod_table)
        if not record_id:
            message(self, "提示", "请选择一条生产记录。", QMessageBox.Warning)
            return
        packaged = self.db.row(
            "SELECT 1 FROM production_details d JOIN packaging_records b ON b.production_detail_id=d.id WHERE d.production_record_id=? LIMIT 1",
            (record_id,),
        )
        if packaged:
            message(self, "提示", "该生产记录已存在包装记录，不能删除。", QMessageBox.Warning)
            return
        if QMessageBox.question(self, "确认删除", "确定删除该生产记录？") == QMessageBox.Yes:
            self.db.execute("DELETE FROM production_records WHERE id=?", (record_id,))
            self.query_production()
            self.refresh_all()

    def edit_packaging(self):
        record_id = self.selected_id(self.pack_table)
        if not record_id:
            message(self, "提示", "请选择一条包装记录。", QMessageBox.Warning)
            return
        row = self.db.row("SELECT * FROM packaging_records WHERE id=?", (record_id,))
        detail_rows = self.db.rows("SELECT * FROM packaging_record_details WHERE packaging_record_id=? ORDER BY id", (record_id,))
        dialog = PackagingEditDialog(self, row, detail_rows)
        if dialog.exec() != QDialog.Accepted:
            return
        method_values, defective, note = dialog.values()
        packed = sum(item["unit_qty"] * item["package_count"] for item in method_values)
        leftover = row["production_qty"] - packed - defective
        if leftover < 0:
            message(self, "提示", "剩余零头不能小于 0。", QMessageBox.Warning)
            return
        if packed + defective <= 0:
            message(self, "提示", "已包装数量 + 不合格数量必须大于 0。", QMessageBox.Warning)
            return
        with self.db.connect() as conn:
            conn.execute("UPDATE packaging_records SET packed_qty=?, defective_qty=?, leftover_qty=?, note=? WHERE id=?", (packed, defective, leftover, note, record_id))
            for item in method_values:
                conn.execute(
                    "UPDATE packaging_record_details SET package_count=?, amount=? WHERE id=?",
                    (item["package_count"], item["unit_qty"] * item["package_count"], item["id"]),
                )
        self.query_packaging()
        self.refresh_all()

    def delete_packaging(self):
        record_id = self.selected_id(self.pack_table)
        if not record_id:
            message(self, "提示", "请选择一条包装记录。", QMessageBox.Warning)
            return
        if QMessageBox.question(self, "确认删除", "确定删除该包装记录？") != QMessageBox.Yes:
            return
        row = self.db.row("SELECT production_detail_id FROM packaging_records WHERE id=?", (record_id,))
        with self.db.connect() as conn:
            conn.execute("DELETE FROM packaging_records WHERE id=?", (record_id,))
            if row:
                conn.execute("UPDATE production_details SET is_packaged=0 WHERE id=?", (row["production_detail_id"],))
        self.query_packaging()
        self.refresh_all()

    def export_production(self):
        where, params = self.production_filters()
        rows = self.db.rows(
            f"""
            SELECT record_no, production_date, employee_code, employee_name, product_code, product_name,
                   qty1, qty2, qty3, COALESCE(qty1,0)+COALESCE(qty2,0)+COALESCE(qty3,0) AS total_qty, note
            FROM production_records WHERE {' AND '.join(where)} ORDER BY production_date, id
            """,
            tuple(params),
        )
        export_rows(self, f"生产记录_{today_text()}.xlsx", ["编号", "日期", "员工编号", "员工姓名", "产品代码", "产品品名", "数量1", "数量2", "数量3", "总生产数量", "备注"], rows)

    def export_packaging(self):
        where, params = self.packaging_filters()
        rows = self.db.rows(
            f"""
            SELECT record_no, packaging_date, packaging_employee_code, packaging_employee_name,
                   production_detail_no, product_code, product_name, production_qty,
                   packed_qty, defective_qty, leftover_qty, note
            FROM packaging_records WHERE {' AND '.join(where)} ORDER BY packaging_date, id
            """,
            tuple(params),
        )
        export_rows(self, f"包装记录_{today_text()}.xlsx", ["编号", "包装日期", "包装员工编号", "包装员工姓名", "生产明细编号", "产品代码", "产品品名", "生产数量", "总包装数量", "总不合格数量", "总剩余零头", "备注"], rows)


class ProductionEditDialog(QDialog):
    def __init__(self, parent, row):
        super().__init__(parent)
        self.setWindowTitle("修改生产记录")
        layout = QFormLayout(self)
        self.qty1 = QSpinBox()
        self.qty2 = QSpinBox()
        self.qty3 = QSpinBox()
        for spin, value in [(self.qty1, row["qty1"]), (self.qty2, row["qty2"]), (self.qty3, row["qty3"])]:
            spin.setRange(0, 999999999)
            spin.setValue(value or 0)
        self.note = QTextEdit(row["note"] or "")
        layout.addRow("生产数量1", self.qty1)
        layout.addRow("生产数量2", self.qty2)
        layout.addRow("生产数量3", self.qty3)
        layout.addRow("备注", self.note)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        layout.addRow(buttons)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

    def values(self):
        return self.qty1.value(), self.qty2.value(), self.qty3.value(), self.note.toPlainText().strip()


class PackagingEditDialog(QDialog):
    def __init__(self, parent, row, detail_rows):
        super().__init__(parent)
        self.setWindowTitle("修改包装记录")
        self.detail_widgets = []
        layout = QFormLayout(self)
        layout.addRow("生产数量", QLabel(str(row["production_qty"])))
        for detail in detail_rows:
            spin = QSpinBox()
            spin.setRange(0, 999999999)
            spin.setValue(detail["package_count"])
            layout.addRow(f"{detail['method_name']} ({detail['unit_qty']})", spin)
            self.detail_widgets.append((detail["id"], detail["method_name"], detail["unit_qty"], spin))
        self.defective = QSpinBox()
        self.defective.setRange(0, 999999999)
        self.defective.setValue(row["defective_qty"])
        self.note = QTextEdit(row["note"] or "")
        layout.addRow("不合格数量", self.defective)
        layout.addRow("备注", self.note)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        layout.addRow(buttons)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

    def values(self):
        method_values = [
            {"id": item_id, "method_name": name, "unit_qty": unit_qty, "package_count": spin.value()}
            for item_id, name, unit_qty, spin in self.detail_widgets
        ]
        return method_values, self.defective.value(), self.note.toPlainText().strip()


