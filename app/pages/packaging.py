from datetime import datetime

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QGridLayout, QGroupBox, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton, QSpinBox,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from app.ui.helpers import export_rows, fill_table, message
from app.ui.styles import add_page_header, apply_button_style, decorate_quantity_item, source_label, style_panel, style_table
from app.utils.dates import qdate_to_text


class PackagingTab(QWidget):
    def __init__(self, db, on_home):
        super().__init__()
        self.db = db
        self.on_home = on_home
        self.method_spins = []
        self.build()
        self.refresh_refs()
        self.load_unpacked()
        self.load_today()

    def build(self):
        layout = QVBoxLayout(self)
        add_page_header(layout, "生产核对", "packaging", self.on_home)
        filter_box = QGroupBox("查询条件")
        style_panel(filter_box, "#e3f2fd")
        filters = QGridLayout()
        filters.setHorizontalSpacing(10)
        filters.setVerticalSpacing(10)
        filters.setColumnStretch(0, 0)
        filters.setColumnStretch(1, 1)
        filters.setColumnStretch(2, 0)
        filters.setColumnStretch(3, 1)
        filter_box.setLayout(filters)
        self.pack_date = QDateEdit(QDate.currentDate())
        self.pack_date.setCalendarPopup(True)
        self.pack_employee = QComboBox()
        self.prod_employee = QComboBox()
        self.filter_product = QComboBox()
        self.prod_employee.addItem("全部", None)
        self.filter_product.addItem("全部", None)
        filters.addWidget(QLabel("包装日期"), 0, 0)
        filters.addWidget(self.pack_date, 0, 1)
        filters.addWidget(QLabel("包装员工"), 0, 2)
        filters.addWidget(self.pack_employee, 0, 3)
        filters.addWidget(QLabel("生产员工"), 1, 0)
        filters.addWidget(self.prod_employee, 1, 1)
        filters.addWidget(QLabel("产品品种"), 1, 2)
        filters.addWidget(self.filter_product, 1, 3)
        layout.addWidget(filter_box)
        query = QPushButton("查询未包装数据")
        apply_button_style(query, "query")
        layout.addWidget(query)
        unpacked_box = QGroupBox("未包装数据")
        style_panel(unpacked_box, "#f5f5f5")
        unpacked_layout = QVBoxLayout(unpacked_box)
        self.unpacked = QTableWidget(0, 9)
        self.unpacked.setHorizontalHeaderLabels(["选择", "生产日期", "生产员工", "产品代码", "产品品名", "来源数量栏位", "生产明细编号", "生产数量", "是否已包装"])
        self.unpacked.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        style_table(self.unpacked)
        unpacked_layout.addWidget(self.unpacked)
        layout.addWidget(unpacked_box)

        self.method_box = QGroupBox("包装录入")
        style_panel(self.method_box, "#e3f2fd")
        self.method_layout = QGridLayout(self.method_box)
        layout.addWidget(self.method_box)
        bottom = QGridLayout()
        bottom.setHorizontalSpacing(10)
        bottom.setVerticalSpacing(10)
        self.defective = QSpinBox()
        self.defective.setRange(0, 999999999)
        self.note = QLineEdit()
        self.packed_label = QLabel("0")
        self.leftover_label = QLabel("0")
        bottom.addWidget(QLabel("不合格产品数量"), 0, 0)
        bottom.addWidget(self.defective, 0, 1)
        bottom.addWidget(QLabel("备注"), 0, 2)
        bottom.addWidget(self.note, 0, 3)
        bottom.addWidget(QLabel("已包装数量"), 1, 0)
        bottom.addWidget(self.packed_label, 1, 1)
        bottom.addWidget(QLabel("剩余零头"), 1, 2)
        bottom.addWidget(self.leftover_label, 1, 3)
        layout.addLayout(bottom)
        buttons = QHBoxLayout()
        calc = QPushButton("计算数量")
        save = QPushButton("确认保存")
        clear = QPushButton("清空重填")
        export = QPushButton("导出当天包装记录")
        apply_button_style(calc, "calculate")
        apply_button_style(save, "save")
        apply_button_style(clear, "clear")
        apply_button_style(export, "export")
        buttons.addWidget(calc)
        buttons.addWidget(save)
        buttons.addWidget(clear)
        buttons.addWidget(export)
        buttons.addStretch()
        layout.addLayout(buttons)
        today_box = QGroupBox("当日已包装产品记录")
        style_panel(today_box, "#f5f5f5")
        today_layout = QVBoxLayout(today_box)
        self.today_table = QTableWidget(0, 9)
        self.today_table.setHorizontalHeaderLabels(["包装编号", "包装日期", "生产明细编号", "产品代码", "产品品名", "生产数量", "已包装数量", "不合格", "剩余零头"])
        self.today_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        style_table(self.today_table)
        today_layout.addWidget(self.today_table)
        layout.addWidget(today_box)
        query.clicked.connect(self.load_unpacked)
        calc.clicked.connect(self.calculate)
        save.clicked.connect(self.save)
        clear.clicked.connect(self.clear)
        export.clicked.connect(self.export_today)
        self.pack_date.dateChanged.connect(self.load_today)

    def refresh_refs(self):
        current_pack = self.pack_employee.currentData()
        self.pack_employee.clear()
        self.prod_employee.clear()
        self.filter_product.clear()
        self.prod_employee.addItem("全部", None)
        self.filter_product.addItem("全部", None)
        for row in self.db.rows("SELECT id, code, name FROM employees WHERE is_active=1 ORDER BY code"):
            text = f"{row['code']} - {row['name']}"
            self.pack_employee.addItem(text, row["id"])
            self.prod_employee.addItem(text, row["id"])
        for row in self.db.rows("SELECT id, code, name FROM products WHERE is_active=1 ORDER BY code"):
            self.filter_product.addItem(f"{row['code']} - {row['name']}", row["id"])
        index = self.pack_employee.findData(current_pack)
        if index >= 0:
            self.pack_employee.setCurrentIndex(index)
        self.refresh_methods()

    def refresh_methods(self):
        while self.method_layout.count():
            item = self.method_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.method_spins = []
        methods = self.db.rows("SELECT id, name, unit_qty FROM packaging_methods WHERE is_active=1 ORDER BY id")
        for i, row in enumerate(methods):
            label = QLabel(f"{row['name']} ({row['unit_qty']})")
            spin = QSpinBox()
            spin.setRange(0, 999999999)
            self.method_layout.addWidget(label, i // 3, (i % 3) * 2)
            self.method_layout.addWidget(spin, i // 3, (i % 3) * 2 + 1)
            self.method_spins.append((row["id"], row["name"], row["unit_qty"], spin))

    def selected_detail(self):
        found = []
        for r in range(self.unpacked.rowCount()):
            widget = self.unpacked.cellWidget(r, 0)
            if widget and widget.isChecked():
                found.append({
                    "row": r,
                    "detail_id": int(widget.property("detail_id")),
                    "qty": int(self.unpacked.item(r, 7).text()),
                    "production_date": self.unpacked.item(r, 1).text(),
                    "detail_no": self.unpacked.item(r, 6).text(),
                })
        if len(found) > 1:
            return "multiple"
        return found[0] if found else None

    def load_unpacked(self):
        params = []
        where = ["d.is_packaged=0"]
        if self.prod_employee.currentData():
            where.append("p.employee_id=?")
            params.append(self.prod_employee.currentData())
        if self.filter_product.currentData():
            where.append("p.product_id=?")
            params.append(self.filter_product.currentData())
        rows = self.db.rows(
            f"""
            SELECT d.id AS detail_id, p.production_date, p.product_code, p.product_name,
                   p.employee_name, d.detail_index, d.detail_no, d.qty,
                   CASE WHEN d.is_packaged=1 THEN '已包装' ELSE '未包装' END AS package_status
            FROM production_details d
            JOIN production_records p ON p.id=d.production_record_id
            WHERE {' AND '.join(where)}
            ORDER BY p.production_date, d.id
            """,
            tuple(params),
        )
        self.unpacked.setRowCount(len(rows))
        for r, row in enumerate(rows):
            box = QCheckBox()
            box.setProperty("detail_id", row["detail_id"])
            self.unpacked.setCellWidget(r, 0, box)
            values = [
                row["production_date"],
                row["employee_name"],
                row["product_code"],
                row["product_name"],
                source_label(row["detail_index"]),
                row["detail_no"],
                row["qty"],
                row["package_status"],
            ]
            for c, value in enumerate(values, start=1):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                if c == 7:
                    decorate_quantity_item(item)
                if value == "未包装":
                    item.setForeground(QColor("#ef6c00"))
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                self.unpacked.setItem(r, c, item)

    def calculate(self):
        selected = self.selected_detail()
        if selected == "multiple":
            message(self, "提示", "一次只能选择一条生产明细进行包装。", QMessageBox.Warning)
            return None
        if not selected:
            message(self, "提示", "必须勾选生产数据。", QMessageBox.Warning)
            return None
        packed = sum(unit * spin.value() for _, _, unit, spin in self.method_spins)
        leftover = selected["qty"] - packed - self.defective.value()
        self.packed_label.setText(str(packed))
        self.leftover_label.setText(str(leftover))
        return packed, leftover

    def clear(self):
        for _, _, _, spin in self.method_spins:
            spin.setValue(0)
        self.defective.setValue(0)
        self.note.clear()
        self.packed_label.setText("0")
        self.leftover_label.setText("0")
        for r in range(self.unpacked.rowCount()):
            box = self.unpacked.cellWidget(r, 0)
            if box:
                box.setChecked(False)

    def save(self):
        selected = self.selected_detail()
        if selected == "multiple":
            message(self, "提示", "一次只能选择一条生产明细进行包装。", QMessageBox.Warning)
            return
        if not selected:
            message(self, "提示", "必须勾选生产数据。", QMessageBox.Warning)
            return
        if self.pack_employee.currentData() is None:
            message(self, "提示", "包装员工不能为空。", QMessageBox.Warning)
            return
        pack_date = qdate_to_text(self.pack_date.date())
        if pack_date < selected["production_date"]:
            message(self, "提示", "包装日期不能早于生产日期。", QMessageBox.Warning)
            return
        calc = self.calculate()
        if calc is None:
            return
        packed, leftover = calc
        defective = self.defective.value()
        if leftover < 0:
            message(self, "提示", "剩余零头不能小于 0。", QMessageBox.Warning)
            return
        if packed + defective <= 0:
            message(self, "提示", "已包装数量 + 不合格数量必须大于 0。", QMessageBox.Warning)
            return
        detail = self.db.row(
            """
            SELECT d.*, p.production_date, p.employee_code, p.employee_name, p.product_code, p.product_name
            FROM production_details d
            JOIN production_records p ON p.id=d.production_record_id
            WHERE d.id=?
            """,
            (selected["detail_id"],),
        )
        if not detail or detail["is_packaged"]:
            message(self, "提示", "该生产明细已经包装。", QMessageBox.Warning)
            self.load_unpacked()
            return
        emp = self.db.row("SELECT * FROM employees WHERE id=?", (self.pack_employee.currentData(),))
        with self.db.connect() as conn:
            record_no = self.db.next_no(conn, "B", "packaging_records", "record_no", pack_date)
            now = datetime.now().isoformat(timespec="seconds")
            record_id = conn.execute(
                """
                INSERT INTO packaging_records
                (record_no, packaging_date, packaging_employee_id, packaging_employee_code, packaging_employee_name,
                 production_detail_id, production_detail_no, production_date, production_employee_code,
                 production_employee_name, product_code, product_name, production_qty, packed_qty,
                 defective_qty, leftover_qty, note, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record_no,
                    pack_date,
                    emp["id"],
                    emp["code"],
                    emp["name"],
                    detail["id"],
                    detail["detail_no"],
                    detail["production_date"],
                    detail["employee_code"],
                    detail["employee_name"],
                    detail["product_code"],
                    detail["product_name"],
                    detail["qty"],
                    packed,
                    defective,
                    leftover,
                    self.note.text().strip(),
                    now,
                ),
            ).lastrowid
            for _, name, unit, spin in self.method_spins:
                count = spin.value()
                if count > 0:
                    conn.execute(
                        """
                        INSERT INTO packaging_record_details
                        (packaging_record_id, method_name, unit_qty, package_count, amount)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (record_id, name, unit, count, unit * count),
                    )
            conn.execute("UPDATE production_details SET is_packaged=1 WHERE id=?", (detail["id"],))
        self.clear()
        self.load_unpacked()
        self.load_today()
        message(self, "完成", "包装记录已保存。")

    def load_today(self):
        pack_date = qdate_to_text(self.pack_date.date())
        rows = self.db.rows(
            """
            SELECT record_no, packaging_date, production_detail_no, product_code, product_name,
                   production_qty, packed_qty, defective_qty, leftover_qty
            FROM packaging_records WHERE packaging_date=? ORDER BY id DESC
            """,
            (pack_date,),
        )
        fill_table(self.today_table, rows, ["record_no", "packaging_date", "production_detail_no", "product_code", "product_name", "production_qty", "packed_qty", "defective_qty", "leftover_qty"])

    def export_today(self):
        pack_date = qdate_to_text(self.pack_date.date())
        rows = self.db.rows(
            """
            SELECT record_no, packaging_date, packaging_employee_code, packaging_employee_name,
                   production_detail_no, product_code, product_name, production_qty,
                   packed_qty, defective_qty, leftover_qty, note
            FROM packaging_records WHERE packaging_date=? ORDER BY id
            """,
            (pack_date,),
        )
        export_rows(self, f"包装记录_{pack_date.replace('-', '')}.xlsx", ["编号", "包装日期", "包装员工编号", "包装员工姓名", "生产明细编号", "产品代码", "产品品名", "生产数量", "总包装数量", "总不合格数量", "总剩余零头", "备注"], rows)


