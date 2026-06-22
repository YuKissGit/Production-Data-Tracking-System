from datetime import datetime

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QComboBox, QDateEdit, QGridLayout, QGroupBox, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QMessageBox, QPushButton, QSpinBox, QTableWidget,
    QVBoxLayout, QWidget,
)

from app.ui.helpers import export_rows, fill_table, message
from app.ui.styles import add_page_header, apply_button_style, style_panel, style_table
from app.utils.dates import qdate_to_text


class ProductionEntryTab(QWidget):
    def __init__(self, db, on_home):
        super().__init__()
        self.db = db
        self.on_home = on_home
        self.build()
        self.refresh_refs()
        self.load_today()

    def build(self):
        layout = QVBoxLayout(self)
        add_page_header(layout, "生产数量录入", "production", self.on_home)
        input_box = QGroupBox("输入区域")
        style_panel(input_box, "#e8f5e9")
        form = QGridLayout()
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(10)
        form.setColumnStretch(0, 0)
        form.setColumnStretch(1, 1)
        form.setColumnStretch(2, 0)
        form.setColumnStretch(3, 1)
        input_box.setLayout(form)
        self.prod_date = QDateEdit(QDate.currentDate())
        self.prod_date.setCalendarPopup(True)
        self.employee = QComboBox()
        self.product = QComboBox()
        self.qty1 = QSpinBox()
        self.qty2 = QSpinBox()
        self.qty3 = QSpinBox()
        for spin in (self.qty1, self.qty2, self.qty3):
            spin.setRange(0, 999999999)
            spin.setValue(0)
        self.note = QLineEdit()
        form.addWidget(QLabel("生产日期"), 0, 0)
        form.addWidget(self.prod_date, 0, 1)
        form.addWidget(QLabel("生产员工"), 0, 2)
        form.addWidget(self.employee, 0, 3)
        form.addWidget(QLabel("产品"), 1, 0)
        form.addWidget(self.product, 1, 1, 1, 3)
        form.addWidget(QLabel("生产数量1 PC"), 2, 0)
        form.addWidget(self.qty1, 2, 1, 1, 3)
        form.addWidget(QLabel("生产数量2 PC"), 3, 0)
        form.addWidget(self.qty2, 3, 1, 1, 3)
        form.addWidget(QLabel("生产数量3 PC"), 4, 0)
        form.addWidget(self.qty3, 4, 1, 1, 3)
        form.addWidget(QLabel("备注"), 5, 0)
        form.addWidget(self.note, 5, 1, 1, 3)
        layout.addWidget(input_box)
        buttons = QHBoxLayout()
        save = QPushButton("保存")
        clear = QPushButton("清空重填")
        export = QPushButton("导出当天记录")
        apply_button_style(save, "save")
        apply_button_style(clear, "clear")
        apply_button_style(export, "export")
        buttons.addWidget(save)
        buttons.addWidget(clear)
        buttons.addWidget(export)
        buttons.addStretch()
        layout.addLayout(buttons)
        record_box = QGroupBox("当天记录")
        style_panel(record_box, "#f5f5f5")
        record_layout = QVBoxLayout(record_box)
        self.table = QTableWidget(0, 9)
        self.table.setHorizontalHeaderLabels(["生产日期", "生产员工", "产品代码", "产品品名", "生产数量1", "生产数量2", "生产数量3", "总生产数量", "备注"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        style_table(self.table)
        record_layout.addWidget(self.table)
        layout.addWidget(record_box)
        save.clicked.connect(self.save)
        clear.clicked.connect(self.clear)
        export.clicked.connect(lambda: self.export_today())
        self.prod_date.dateChanged.connect(self.load_today)

    def refresh_refs(self):
        self.employee.clear()
        self.product.clear()
        for row in self.db.rows("SELECT id, code, name FROM employees WHERE is_active=1 ORDER BY code"):
            self.employee.addItem(f"{row['code']} - {row['name']}", row["id"])
        for row in self.db.rows("SELECT id, code, name FROM products WHERE is_active=1 ORDER BY code"):
            self.product.addItem(f"{row['code']} - {row['name']}", row["id"])

    def clear(self):
        self.qty1.setValue(0)
        self.qty2.setValue(0)
        self.qty3.setValue(0)
        self.note.clear()

    def save(self):
        if self.employee.currentData() is None or self.product.currentData() is None:
            message(self, "提示", "生产员工和产品不能为空。", QMessageBox.Warning)
            return
        qtys = [self.qty1.value(), self.qty2.value(), self.qty3.value()]
        details = [(i + 1, qty) for i, qty in enumerate(qtys) if qty > 0]
        if not details:
            message(self, "提示", "至少填写一个大于 0 的生产数量。", QMessageBox.Warning)
            return
        prod_date = qdate_to_text(self.prod_date.date())
        emp = self.db.row("SELECT * FROM employees WHERE id=?", (self.employee.currentData(),))
        product = self.db.row("SELECT * FROM products WHERE id=?", (self.product.currentData(),))
        with self.db.connect() as conn:
            record_no = self.db.next_no(conn, "P", "production_records", "record_no", prod_date)
            now = datetime.now().isoformat(timespec="seconds")
            record_id = conn.execute(
                """
                INSERT INTO production_records
                (record_no, production_date, employee_id, employee_code, employee_name, product_id, product_code,
                 product_name, qty1, qty2, qty3, note, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record_no,
                    prod_date,
                    emp["id"],
                    emp["code"],
                    emp["name"],
                    product["id"],
                    product["code"],
                    product["name"],
                    self.qty1.value() or None,
                    self.qty2.value() or None,
                    self.qty3.value() or None,
                    self.note.text().strip(),
                    now,
                ),
            ).lastrowid
            for index, qty in details:
                detail_no = self.db.next_no(conn, "PD", "production_details", "detail_no", prod_date)
                conn.execute(
                    "INSERT INTO production_details (detail_no, production_record_id, detail_index, qty) VALUES (?, ?, ?, ?)",
                    (detail_no, record_id, index, qty),
                )
        self.clear()
        self.load_today()
        message(self, "完成", "生产记录已保存。")

    def load_today(self):
        prod_date = qdate_to_text(self.prod_date.date())
        rows = self.db.rows(
            """
            SELECT production_date, employee_name, product_code, product_name,
                   qty1, qty2, qty3,
                   COALESCE(qty1, 0) + COALESCE(qty2, 0) + COALESCE(qty3, 0) AS total_qty, note
            FROM production_records
            WHERE production_date=?
            ORDER BY id DESC
            """,
            (prod_date,),
        )
        fill_table(self.table, rows, ["production_date", "employee_name", "product_code", "product_name", "qty1", "qty2", "qty3", "total_qty", "note"])

    def export_today(self):
        prod_date = qdate_to_text(self.prod_date.date())
        rows = self.db.rows(
            """
            SELECT record_no, production_date, employee_code, employee_name, product_code, product_name,
                   qty1, qty2, qty3, COALESCE(qty1, 0)+COALESCE(qty2, 0)+COALESCE(qty3, 0) AS total_qty, note
            FROM production_records WHERE production_date=? ORDER BY id
            """,
            (prod_date,),
        )
        export_rows(self, f"生产记录_{prod_date.replace('-', '')}.xlsx", ["编号", "日期", "员工编号", "员工姓名", "产品代码", "产品品名", "数量1", "数量2", "数量3", "总生产数量", "备注"], rows)


