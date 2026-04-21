import sys
import os
import re
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QSplitter, QListWidget, QListWidgetItem, QMessageBox,
    QDialog, QFormLayout, QTextEdit, QComboBox, QDateEdit, QFileDialog,
    QStatusBar, QToolBar, QMenuBar, QMenu, QGroupBox, QFrame,
    QCheckBox, QSpinBox, QTabWidget, QDialogButtonBox, QProgressBar
)
from PyQt6.QtCore import Qt, QDate, QSize, QTimer
from PyQt6.QtGui import QIcon, QAction, QFont, QColor, QPalette

from database import DatabaseManager
from import_export import ImportExportManager


class InputValidator:
    @staticmethod
    def validate_mobile(mobile):
        if not mobile:
            return True, ""
        pattern = r'^1[3-9]\d{9}$'
        if re.match(pattern, mobile):
            return True, ""
        return False, "手机号码格式不正确，请输入11位有效手机号（以1开头）"

    @staticmethod
    def validate_phone(phone):
        if not phone:
            return True, ""
        pattern = r'^0\d{2,3}-?\d{7,8}$'
        if re.match(pattern, phone):
            return True, ""
        return False, "固定电话格式不正确，格式应为：区号-号码（如：010-12345678）"

    @staticmethod
    def validate_email(email):
        if not email:
            return True, ""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if re.match(pattern, email):
            return True, ""
        return False, "邮箱格式不正确，请输入有效的邮箱地址"

    @staticmethod
    def validate_name(name):
        if not name or not name.strip():
            return False, "姓名不能为空"
        if len(name.strip()) > 50:
            return False, "姓名长度不能超过50个字符"
        return True, ""


class ValidatedLineEdit(QLineEdit):
    VALIDATOR_NAME = 'name'
    VALIDATOR_MOBILE = 'mobile'
    VALIDATOR_PHONE = 'phone'
    VALIDATOR_EMAIL = 'email'
    VALIDATOR_NONE = 'none'

    def __init__(self, validator_type=VALIDATOR_NONE, parent=None):
        super().__init__(parent)
        self.validator_type = validator_type
        self._is_valid = True
        self._error_message = ""
        self._normal_style = ""
        self._error_style = """
            QLineEdit {
                border: 2px solid #e74c3c;
                background-color: #fdf2f2;
            }
        """

    def set_validator_type(self, validator_type):
        self.validator_type = validator_type

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self._validate()

    def _validate(self):
        text = self.text().strip()

        if not text:
            if self.validator_type == self.VALIDATOR_NAME:
                self._set_invalid("姓名不能为空")
            else:
                self._set_valid()
            return

        valid = True
        message = ""

        if self.validator_type == self.VALIDATOR_NAME:
            valid, message = InputValidator.validate_name(text)
        elif self.validator_type == self.VALIDATOR_MOBILE:
            valid, message = InputValidator.validate_mobile(text)
        elif self.validator_type == self.VALIDATOR_PHONE:
            valid, message = InputValidator.validate_phone(text)
        elif self.validator_type == self.VALIDATOR_EMAIL:
            valid, message = InputValidator.validate_email(text)

        if valid:
            self._set_valid()
        else:
            self._set_invalid(message)

    def _set_valid(self):
        self._is_valid = True
        self._error_message = ""
        self.setStyleSheet(self._normal_style)
        self.setToolTip("")

    def _set_invalid(self, message):
        self._is_valid = False
        self._error_message = message
        self.setStyleSheet(self._error_style)
        self.setToolTip(f"⚠️ {message}")

    def is_valid(self):
        if self.validator_type == self.VALIDATOR_NONE:
            return True
        self._validate()
        return self._is_valid

    def get_error_message(self):
        return self._error_message


class ContactDialog(QDialog):
    def __init__(self, db_manager, contact_id=None, parent=None):
        super().__init__(parent)
        self.db = db_manager
        self.contact_id = contact_id
        self.setWindowTitle("添加联系人" if contact_id is None else "编辑联系人")
        self.setMinimumSize(450, 550)
        self.setStyleSheet("""
            QDialog {
                background-color: #f5f5f5;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #3498db;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 3px;
                color: #2980b9;
            }
            QLineEdit, QTextEdit, QComboBox, QDateEdit {
                padding: 8px;
                border: 1px solid #bdc3c7;
                border-radius: 4px;
                background-color: white;
            }
            QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QDateEdit:focus {
                border: 2px solid #3498db;
            }
            QPushButton {
                background-color: #3498db;
                color: white;
                padding: 10px 20px;
                border: none;
                border-radius: 4px;
                font-weight: bold;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:pressed {
                background-color: #1a5276;
            }
            QCheckBox {
                spacing: 10px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
            }
        """)
        self._init_ui()
        if contact_id:
            self._load_contact()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        basic_group = QGroupBox("基本信息")
        basic_layout = QFormLayout(basic_group)

        self.name_edit = ValidatedLineEdit(ValidatedLineEdit.VALIDATOR_NAME)
        self.name_edit.setPlaceholderText("请输入姓名（必填）")
        basic_layout.addRow("姓名 *:", self.name_edit)

        phone_layout = QHBoxLayout()
        self.phone_edit = ValidatedLineEdit(ValidatedLineEdit.VALIDATOR_PHONE)
        self.phone_edit.setPlaceholderText("固定电话（如：010-12345678）")
        self.mobile_edit = ValidatedLineEdit(ValidatedLineEdit.VALIDATOR_MOBILE)
        self.mobile_edit.setPlaceholderText("手机号码（11位）")
        phone_layout.addWidget(self.phone_edit)
        phone_layout.addWidget(self.mobile_edit)
        basic_layout.addRow("电话/手机:", phone_layout)

        self.email_edit = ValidatedLineEdit(ValidatedLineEdit.VALIDATOR_EMAIL)
        self.email_edit.setPlaceholderText("example@email.com")
        basic_layout.addRow("邮箱:", self.email_edit)

        self.address_edit = ValidatedLineEdit(ValidatedLineEdit.VALIDATOR_NONE)
        self.address_edit.setPlaceholderText("详细地址")
        basic_layout.addRow("地址:", self.address_edit)

        main_layout.addWidget(basic_group)

        work_group = QGroupBox("工作信息")
        work_layout = QFormLayout(work_group)

        self.company_edit = ValidatedLineEdit(ValidatedLineEdit.VALIDATOR_NONE)
        self.company_edit.setPlaceholderText("公司名称")
        work_layout.addRow("公司:", self.company_edit)

        self.position_edit = ValidatedLineEdit(ValidatedLineEdit.VALIDATOR_NONE)
        self.position_edit.setPlaceholderText("职位")
        work_layout.addRow("职位:", self.position_edit)

        self.birthday_edit = QDateEdit()
        self.birthday_edit.setCalendarPopup(True)
        self.birthday_edit.setDisplayFormat("yyyy-MM-dd")
        self.birthday_edit.setSpecialValueText(" ")
        self.birthday_edit.setDate(QDate.currentDate())
        work_layout.addRow("生日:", self.birthday_edit)

        main_layout.addWidget(work_group)

        group_group = QGroupBox("分组")
        group_layout = QVBoxLayout(group_group)

        self.group_checkboxes = []
        groups = self.db.get_all_groups()
        for group in groups:
            checkbox = QCheckBox(group['name'])
            checkbox.setProperty('group_id', group['id'])
            self.group_checkboxes.append(checkbox)
            group_layout.addWidget(checkbox)

        main_layout.addWidget(group_group)

        note_group = QGroupBox("备注")
        note_layout = QVBoxLayout(note_group)
        self.note_edit = QTextEdit()
        self.note_edit.setPlaceholderText("添加备注信息...")
        self.note_edit.setMaximumHeight(80)
        note_layout.addWidget(self.note_edit)
        main_layout.addWidget(note_group)

        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self._save_contact)
        button_box.rejected.connect(self.reject)
        main_layout.addWidget(button_box)

    def _load_contact(self):
        contact = self.db.get_contact_by_id(self.contact_id)
        if contact:
            self.name_edit.setText(contact.get('name', ''))
            self.phone_edit.setText(contact.get('phone', ''))
            self.mobile_edit.setText(contact.get('mobile', ''))
            self.email_edit.setText(contact.get('email', ''))
            self.address_edit.setText(contact.get('address', ''))
            self.company_edit.setText(contact.get('company', ''))
            self.position_edit.setText(contact.get('position', ''))

            birthday = contact.get('birthday', '')
            if birthday:
                try:
                    date = QDate.fromString(birthday, "yyyy-MM-dd")
                    if date.isValid():
                        self.birthday_edit.setDate(date)
                except:
                    pass

            self.note_edit.setText(contact.get('note', ''))

            groups_str = contact.get('groups', '')
            if groups_str:
                contact_groups = [g.strip() for g in groups_str.split(',')]
                for checkbox in self.group_checkboxes:
                    if checkbox.text() in contact_groups:
                        checkbox.setChecked(True)

    def _save_contact(self):
        if not self.name_edit.is_valid():
            QMessageBox.warning(self, "输入校验失败", self.name_edit.get_error_message() or "姓名不能为空")
            self.name_edit.setFocus()
            return

        if not self.mobile_edit.is_valid():
            QMessageBox.warning(self, "输入校验失败", self.mobile_edit.get_error_message())
            self.mobile_edit.setFocus()
            return

        if not self.phone_edit.is_valid():
            QMessageBox.warning(self, "输入校验失败", self.phone_edit.get_error_message())
            self.phone_edit.setFocus()
            return

        if not self.email_edit.is_valid():
            QMessageBox.warning(self, "输入校验失败", self.email_edit.get_error_message())
            self.email_edit.setFocus()
            return

        name = self.name_edit.text().strip()
        mobile = self.mobile_edit.text().strip()
        phone = self.phone_edit.text().strip()
        email = self.email_edit.text().strip()

        contact_data = {
            'name': name,
            'phone': phone,
            'mobile': mobile,
            'email': email,
            'address': self.address_edit.text().strip(),
            'company': self.company_edit.text().strip(),
            'position': self.position_edit.text().strip(),
            'birthday': self.birthday_edit.date().toString("yyyy-MM-dd") if self.birthday_edit.date().isValid() else '',
            'note': self.note_edit.toPlainText().strip()
        }

        group_ids = []
        for checkbox in self.group_checkboxes:
            if checkbox.isChecked():
                group_ids.append(checkbox.property('group_id'))

        try:
            if self.contact_id:
                self.db.update_contact(self.contact_id, contact_data, group_ids)
                QMessageBox.information(self, "成功", "联系人信息已更新！")
            else:
                self.db.add_contact(contact_data, group_ids)
                QMessageBox.information(self, "成功", "联系人已添加！")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存失败：{str(e)}")


class DeduplicateDialog(QDialog):
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db = db_manager
        self.setWindowTitle("重复联系人检测")
        self.setMinimumSize(600, 500)
        self.duplicates = []
        self._init_ui()
        self._load_duplicates()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        info_label = QLabel("以下是检测到的可能重复的联系人：")
        layout.addWidget(info_label)

        self.duplicate_list = QListWidget()
        self.duplicate_list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        layout.addWidget(self.duplicate_list)

        button_layout = QHBoxLayout()

        self.merge_btn = QPushButton("合并选中")
        self.merge_btn.clicked.connect(self._merge_selected)
        self.merge_btn.setEnabled(False)

        self.ignore_btn = QPushButton("忽略")
        self.ignore_btn.clicked.connect(self._ignore_selected)
        self.ignore_btn.setEnabled(False)

        self.refresh_btn = QPushButton("重新检测")
        self.refresh_btn.clicked.connect(self._load_duplicates)

        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)

        button_layout.addWidget(self.merge_btn)
        button_layout.addWidget(self.ignore_btn)
        button_layout.addWidget(self.refresh_btn)
        button_layout.addStretch()
        button_layout.addWidget(close_btn)

        layout.addLayout(button_layout)

        self.duplicate_list.itemSelectionChanged.connect(self._on_selection_changed)

    def _load_duplicates(self):
        self.duplicate_list.clear()
        self.duplicates = self.db.get_duplicate_contacts()

        if not self.duplicates:
            QMessageBox.information(self, "提示", "未检测到重复联系人！")
            return

        for i, dup in enumerate(self.duplicates):
            contact1 = dup['contact1']
            contact2 = dup['contact2']

            item_text = f"重复组 {i+1}:\n"
            item_text += f"  [1] {contact1['name']} - {contact1.get('phone', '') or contact1.get('mobile', '')}\n"
            item_text += f"  [2] {contact2['name']} - {contact2.get('phone', '') or contact2.get('mobile', '')}"

            item = QListWidgetItem(item_text)
            item.setData(Qt.ItemDataRole.UserRole, i)
            self.duplicate_list.addItem(item)

    def _on_selection_changed(self):
        has_selection = len(self.duplicate_list.selectedItems()) > 0
        self.merge_btn.setEnabled(has_selection)
        self.ignore_btn.setEnabled(has_selection)

    def _merge_selected(self):
        selected_items = self.duplicate_list.selectedItems()
        if not selected_items:
            return

        item = selected_items[0]
        index = item.data(Qt.ItemDataRole.UserRole)
        dup = self.duplicates[index]

        contact1 = dup['contact1']
        contact2 = dup['contact2']

        msg = QMessageBox(self)
        msg.setWindowTitle("合并联系人")
        msg.setText(f"请选择要保留的联系人：\n\n"
                   f"[1] {contact1['name']}\n"
                   f"    电话: {contact1.get('phone', '无')}\n"
                   f"    手机: {contact1.get('mobile', '无')}\n\n"
                   f"[2] {contact2['name']}\n"
                   f"    电话: {contact2.get('phone', '无')}\n"
                   f"    手机: {contact2.get('mobile', '无')}")

        btn1 = msg.addButton("保留 [1]", QMessageBox.ButtonRole.AcceptRole)
        btn2 = msg.addButton("保留 [2]", QMessageBox.ButtonRole.AcceptRole)
        msg.addButton("取消", QMessageBox.ButtonRole.RejectRole)

        msg.exec()

        keep_id = None
        merge_id = None

        if msg.clickedButton() == btn1:
            keep_id = contact1['id']
            merge_id = contact2['id']
        elif msg.clickedButton() == btn2:
            keep_id = contact2['id']
            merge_id = contact1['id']
        else:
            return

        try:
            self.db.merge_contacts(keep_id, [merge_id])
            QMessageBox.information(self, "成功", "联系人合并成功！")
            self._load_duplicates()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"合并失败：{str(e)}")

    def _ignore_selected(self):
        selected_items = self.duplicate_list.selectedItems()
        if not selected_items:
            return

        for item in selected_items:
            self.duplicate_list.takeItem(self.duplicate_list.row(item))


class ImportProgressDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("导入进度")
        self.setFixedSize(400, 150)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        self.status_label = QLabel("正在导入...")
        layout.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)

        self.info_label = QLabel("")
        layout.addWidget(self.info_label)

        button_layout = QHBoxLayout()
        self.ok_btn = QPushButton("确定")
        self.ok_btn.clicked.connect(self.accept)
        self.ok_btn.setEnabled(False)
        button_layout.addStretch()
        button_layout.addWidget(self.ok_btn)
        layout.addLayout(button_layout)

    def set_progress(self, value, status=""):
        self.progress_bar.setValue(value)
        if status:
            self.status_label.setText(status)

    def set_result(self, imported, failed, errors=None):
        self.progress_bar.setValue(100)
        if failed == 0:
            self.status_label.setText(f"导入完成！成功导入 {imported} 条记录")
            self.info_label.setStyleSheet("color: green;")
        else:
            self.status_label.setText(f"导入完成！成功: {imported}, 失败: {failed}")
            self.info_label.setStyleSheet("color: red;")

        if errors:
            self.info_label.setText("\n".join(errors[:5]))

        self.ok_btn.setEnabled(True)


class ContactManagerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.db = DatabaseManager()
        self.import_export = ImportExportManager(self.db)
        self.current_group_id = None
        self.current_contact_id = None
        self._init_ui()
        self._refresh_contacts()
        self._refresh_groups()

    def _init_ui(self):
        self.setWindowTitle("通讯录管理系统")
        self.setMinimumSize(1000, 700)
        self.setStyleSheet("""
            QMainWindow {
                background-color: #ecf0f1;
            }
            QMenuBar {
                background-color: #3498db;
                color: white;
                padding: 5px;
            }
            QMenuBar::item {
                padding: 5px 15px;
                background-color: transparent;
            }
            QMenuBar::item:selected {
                background-color: #2980b9;
            }
            QMenu {
                background-color: white;
                border: 1px solid #bdc3c7;
            }
            QMenu::item {
                padding: 5px 30px;
            }
            QMenu::item:selected {
                background-color: #3498db;
                color: white;
            }
            QToolBar {
                background-color: #f8f9fa;
                border-bottom: 1px solid #dee2e6;
                padding: 5px;
            }
            QPushButton {
                background-color: #3498db;
                color: white;
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
                font-weight: bold;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:pressed {
                background-color: #1a5276;
            }
            QPushButton:disabled {
                background-color: #bdc3c7;
            }
            QLineEdit {
                padding: 8px;
                border: 1px solid #bdc3c7;
                border-radius: 4px;
                background-color: white;
            }
            QLineEdit:focus {
                border: 2px solid #3498db;
            }
            QTableWidget {
                background-color: white;
                border: 2px solid #34495e;
                gridline-color: #95a5a6;
                selection-background-color: #3498db;
            }
            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #dcdcdc;
                border-right: 1px solid #dcdcdc;
            }
            QTableWidget::item:selected {
                background-color: #3498db;
                color: white;
            }
            QHeaderView::section {
                background-color: #000000;
                color: white;
                padding: 10px;
                border: 1px solid #34495e;
                border-right: 1px solid #555555;
                border-bottom: 2px solid #34495e;
                font-weight: bold;
            }
            QListWidget {
                background-color: white;
                border: 1px solid #bdc3c7;
                outline: none;
            }
            QListWidget::item {
                padding: 8px;
                border-bottom: 1px solid #ecf0f1;
            }
            QListWidget::item:selected {
                background-color: #3498db;
                color: white;
            }
            QListWidget::item:hover {
                background-color: #e8f4f8;
            }
            QStatusBar {
                background-color: #f8f9fa;
                border-top: 1px solid #dee2e6;
                color: #495057;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #3498db;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 3px;
                color: #2980b9;
            }
            QSplitter::handle {
                background-color: #bdc3c7;
            }
            QTabWidget::pane {
                border: 1px solid #bdc3c7;
                background-color: white;
            }
            QTabBar::tab {
                background-color: #e8f4f8;
                border: 1px solid #bdc3c7;
                border-bottom: none;
                padding: 8px 15px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: white;
                border-bottom: 1px solid white;
            }
            QTabBar::tab:hover {
                background-color: #d4edf5;
            }
        """)

        self._create_menu_bar()
        self._create_tool_bar()
        self._create_central_widget()
        self._create_status_bar()

    def _create_menu_bar(self):
        menubar = self.menuBar()

        file_menu = menubar.addMenu("文件(&F)")

        import_action = QAction("导入联系人(&I)", self)
        import_action.setShortcut("Ctrl+I")
        import_action.triggered.connect(self._import_contacts)
        file_menu.addAction(import_action)

        export_menu = file_menu.addMenu("导出联系人(&E)")

        export_excel_action = QAction("导出为Excel", self)
        export_excel_action.triggered.connect(lambda: self._export_contacts('excel'))
        export_menu.addAction(export_excel_action)

        export_csv_action = QAction("导出为CSV", self)
        export_csv_action.triggered.connect(lambda: self._export_contacts('csv'))
        export_menu.addAction(export_csv_action)

        export_txt_action = QAction("导出为TXT", self)
        export_txt_action.triggered.connect(lambda: self._export_contacts('txt'))
        export_menu.addAction(export_txt_action)

        file_menu.addSeparator()

        template_menu = file_menu.addMenu("下载导入模板(&T)")

        template_excel_action = QAction("Excel模板", self)
        template_excel_action.triggered.connect(lambda: self._download_template('excel'))
        template_menu.addAction(template_excel_action)

        template_csv_action = QAction("CSV模板", self)
        template_csv_action.triggered.connect(lambda: self._download_template('csv'))
        template_menu.addAction(template_csv_action)

        file_menu.addSeparator()

        exit_action = QAction("退出(&X)", self)
        exit_action.setShortcut("Alt+F4")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        edit_menu = menubar.addMenu("编辑(&E)")

        add_action = QAction("添加联系人(&A)", self)
        add_action.setShortcut("Ctrl+N")
        add_action.triggered.connect(self._add_contact)
        edit_menu.addAction(add_action)

        edit_action = QAction("编辑联系人(&E)", self)
        edit_action.setShortcut("Ctrl+E")
        edit_action.triggered.connect(self._edit_contact)
        edit_menu.addAction(edit_action)

        delete_action = QAction("删除联系人(&D)", self)
        delete_action.setShortcut("Del")
        delete_action.triggered.connect(self._delete_contact)
        edit_menu.addAction(delete_action)

        edit_menu.addSeparator()

        deduplicate_action = QAction("去重工具(&D)", self)
        deduplicate_action.triggered.connect(self._show_deduplicate)
        edit_menu.addAction(deduplicate_action)

        help_menu = menubar.addMenu("帮助(&H)")

        about_action = QAction("关于(&A)", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _create_tool_bar(self):
        toolbar = self.addToolBar("主工具栏")
        toolbar.setMovable(False)

        add_btn = QPushButton("添加")
        add_btn.setToolTip("添加新联系人 (Ctrl+N)")
        add_btn.clicked.connect(self._add_contact)
        toolbar.addWidget(add_btn)

        self.edit_btn = QPushButton("编辑")
        self.edit_btn.setToolTip("编辑选中联系人 (Ctrl+E)")
        self.edit_btn.setEnabled(False)
        self.edit_btn.clicked.connect(self._edit_contact)
        toolbar.addWidget(self.edit_btn)

        self.delete_btn = QPushButton("删除")
        self.delete_btn.setToolTip("删除选中联系人 (Del)")
        self.delete_btn.setEnabled(False)
        self.delete_btn.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
            QPushButton:disabled {
                background-color: #bdc3c7;
            }
        """)
        self.delete_btn.clicked.connect(self._delete_contact)
        toolbar.addWidget(self.delete_btn)

        toolbar.addSeparator()

        search_label = QLabel("搜索:")
        toolbar.addWidget(search_label)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("输入姓名、电话、邮箱等...")
        self.search_edit.setMinimumWidth(250)
        self.search_edit.textChanged.connect(self._search_contacts)
        toolbar.addWidget(self.search_edit)

        clear_search_btn = QPushButton("清除")
        clear_search_btn.setStyleSheet("""
            QPushButton {
                background-color: #95a5a6;
                color: white;
                min-width: 60px;
            }
            QPushButton:hover {
                background-color: #7f8c8d;
            }
        """)
        clear_search_btn.clicked.connect(self._clear_search)
        toolbar.addWidget(clear_search_btn)

        toolbar.addSeparator()

        deduplicate_btn = QPushButton("去重")
        deduplicate_btn.setToolTip("检测并合并重复联系人")
        deduplicate_btn.clicked.connect(self._show_deduplicate)
        toolbar.addWidget(deduplicate_btn)

    def _create_central_widget(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)

        group_group = QGroupBox("分组")
        group_layout = QVBoxLayout(group_group)

        self.group_list = QListWidget()
        self.group_list.setMinimumWidth(150)
        self.group_list.itemClicked.connect(self._on_group_clicked)
        group_layout.addWidget(self.group_list)

        left_layout.addWidget(group_group)
        splitter.addWidget(left_widget)

        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)

        contact_group = QGroupBox("联系人列表")
        contact_layout = QVBoxLayout(contact_group)

        self.contact_table = QTableWidget()
        self.contact_table.setColumnCount(7)
        self.contact_table.setHorizontalHeaderLabels([
            "姓名", "手机", "电话", "邮箱", "公司", "分组", "备注"
        ])
        self.contact_table.horizontalHeader().setStretchLastSection(True)
        self.contact_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.contact_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.contact_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.contact_table.setAlternatingRowColors(True)
        self.contact_table.itemSelectionChanged.connect(self._on_contact_selected)
        self.contact_table.cellDoubleClicked.connect(self._edit_contact)
        contact_layout.addWidget(self.contact_table)

        right_layout.addWidget(contact_group)

        detail_group = QGroupBox("联系人详情")
        detail_layout = QVBoxLayout(detail_group)

        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)
        self.detail_text.setMaximumHeight(150)
        self.detail_text.setStyleSheet("""
            QTextEdit {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                padding: 10px;
                font-size: 14px;
            }
        """)
        detail_layout.addWidget(self.detail_text)

        right_layout.addWidget(detail_group)

        splitter.addWidget(right_widget)
        splitter.setSizes([200, 800])

        main_layout.addWidget(splitter)

    def _create_status_bar(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self._update_status_bar()

    def _update_status_bar(self):
        total_count = self.db.get_contacts_count()
        current_count = len(self.contact_table.findItems("", Qt.MatchFlag.MatchContains)) if self.current_group_id else total_count
        
        if self.current_group_id:
            group = self.db.get_group_by_id(self.current_group_id)
            group_name = group['name'] if group else '未知'
            current_count = self.db.get_contacts_count(self.current_group_id)
            self.status_bar.showMessage(f"总联系人: {total_count} | 当前分组 [{group_name}]: {current_count} 人")
        else:
            self.status_bar.showMessage(f"总联系人: {total_count} 人")

    def _refresh_groups(self):
        self.group_list.clear()

        all_item = QListWidgetItem("全部联系人")
        all_item.setData(Qt.ItemDataRole.UserRole, None)
        self.group_list.addItem(all_item)

        groups = self.db.get_all_groups()
        for group in groups:
            count = self.db.get_contacts_count(group['id'])
            item = QListWidgetItem(f"{group['name']} ({count})")
            item.setData(Qt.ItemDataRole.UserRole, group['id'])
            self.group_list.addItem(item)

        if self.group_list.count() > 0:
            self.group_list.setCurrentRow(0)

    def _refresh_contacts(self):
        keyword = self.search_edit.text().strip()

        if keyword:
            contacts = self.db.search_contacts(keyword, self.current_group_id)
        else:
            contacts = self.db.get_all_contacts(self.current_group_id)

        self.contact_table.setRowCount(len(contacts))

        for row, contact in enumerate(contacts):
            items = [
                QTableWidgetItem(contact.get('name', '')),
                QTableWidgetItem(contact.get('mobile', '')),
                QTableWidgetItem(contact.get('phone', '')),
                QTableWidgetItem(contact.get('email', '')),
                QTableWidgetItem(contact.get('company', '')),
                QTableWidgetItem(contact.get('groups', '')),
                QTableWidgetItem(contact.get('note', '')[:20] + '...' if len(contact.get('note', '')) > 20 else contact.get('note', ''))
            ]

            for col, item in enumerate(items):
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                item.setData(Qt.ItemDataRole.UserRole, contact['id'])
                self.contact_table.setItem(row, col, item)

        self._update_status_bar()
        self._clear_contact_detail()

    def _on_group_clicked(self, item):
        self.current_group_id = item.data(Qt.ItemDataRole.UserRole)
        self._refresh_contacts()
        self._refresh_groups()

    def _on_contact_selected(self):
        selected_rows = self.contact_table.selectedItems()
        has_selection = len(selected_rows) > 0

        self.edit_btn.setEnabled(has_selection)
        self.delete_btn.setEnabled(has_selection)

        if has_selection:
            row = selected_rows[0].row()
            contact_id = self.contact_table.item(row, 0).data(Qt.ItemDataRole.UserRole)
            self.current_contact_id = contact_id
            self._show_contact_detail(contact_id)
        else:
            self.current_contact_id = None
            self._clear_contact_detail()

    def _show_contact_detail(self, contact_id):
        contact = self.db.get_contact_by_id(contact_id)
        if contact:
            detail = """
            <style>
                body { 
                    font-family: "Microsoft YaHei", "微软雅黑", Arial, sans-serif;
                    font-size: 14px;
                    line-height: 2.2;
                    margin: 10px;
                    color: #333333;
                }
                .detail-item { 
                    margin-bottom: 12px;
                    padding: 5px 0;
                    border-bottom: 1px dashed #e0e0e0;
                }
                .detail-label { 
                    font-weight: bold;
                    color: #2c3e50;
                    display: inline-block;
                    min-width: 60px;
                }
                .detail-note {
                    margin-top: 15px;
                    padding-top: 10px;
                    border-top: 2px solid #3498db;
                }
            </style>
            <body>
            """

            detail += f'<div class="detail-item"><span class="detail-label">姓名:</span> {contact.get("name", "")}</div>'

            if contact.get('mobile'):
                detail += f'<div class="detail-item"><span class="detail-label">手机:</span> {contact.get("mobile", "")}</div>'

            if contact.get('phone'):
                detail += f'<div class="detail-item"><span class="detail-label">电话:</span> {contact.get("phone", "")}</div>'

            if contact.get('email'):
                detail += f'<div class="detail-item"><span class="detail-label">邮箱:</span> {contact.get("email", "")}</div>'

            if contact.get('address'):
                detail += f'<div class="detail-item"><span class="detail-label">地址:</span> {contact.get("address", "")}</div>'

            if contact.get('company'):
                company_text = contact.get('company', '')
                if contact.get('position'):
                    company_text += f" ({contact.get('position', '')})"
                detail += f'<div class="detail-item"><span class="detail-label">公司:</span> {company_text}</div>'

            if contact.get('birthday'):
                detail += f'<div class="detail-item"><span class="detail-label">生日:</span> {contact.get("birthday", "")}</div>'

            if contact.get('groups'):
                detail += f'<div class="detail-item"><span class="detail-label">分组:</span> {contact.get("groups", "")}</div>'

            if contact.get('note'):
                detail += f'<div class="detail-note"><span class="detail-label">备注:</span><br>{contact.get("note", "")}</div>'

            detail += "</body>"

            self.detail_text.setHtml(detail)

    def _clear_contact_detail(self):
        self.detail_text.setHtml("")

    def _search_contacts(self):
        self._refresh_contacts()

    def _clear_search(self):
        self.search_edit.clear()
        self._refresh_contacts()

    def _add_contact(self):
        dialog = ContactDialog(self.db, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._refresh_contacts()
            self._refresh_groups()

    def _edit_contact(self):
        if not self.current_contact_id:
            return

        dialog = ContactDialog(self.db, self.current_contact_id, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._refresh_contacts()
            self._refresh_groups()
            self._show_contact_detail(self.current_contact_id)

    def _delete_contact(self):
        if not self.current_contact_id:
            return

        contact = self.db.get_contact_by_id(self.current_contact_id)
        if not contact:
            return

        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除联系人 \"{contact.get('name', '')}\" 吗？\n\n此操作不可恢复！",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.delete_contact(self.current_contact_id)
                QMessageBox.information(self, "成功", "联系人已删除！")
                self.current_contact_id = None
                self._refresh_contacts()
                self._refresh_groups()
            except Exception as e:
                QMessageBox.critical(self, "错误", f"删除失败：{str(e)}")

    def _import_contacts(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择导入文件",
            "",
            "支持的格式 (*.xlsx *.xls *.csv);;Excel文件 (*.xlsx *.xls);;CSV文件 (*.csv)"
        )

        if not file_path:
            return

        progress_dialog = ImportProgressDialog(self)
        progress_dialog.show()
        QApplication.processEvents()

        try:
            progress_dialog.set_progress(30, "正在解析文件...")
            QApplication.processEvents()

            if file_path.lower().endswith('.csv'):
                result = self.import_export.import_from_csv(file_path)
            else:
                result = self.import_export.import_from_excel(file_path)

            progress_dialog.set_progress(100, "导入完成")
            progress_dialog.set_result(
                result.get('imported', 0),
                result.get('failed', 0),
                result.get('errors', [])
            )

            if result.get('success'):
                self._refresh_contacts()
                self._refresh_groups()

            progress_dialog.exec()

        except Exception as e:
            QMessageBox.critical(self, "错误", f"导入失败：{str(e)}")
            progress_dialog.close()

    def _export_contacts(self, format_type):
        if format_type == 'excel':
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "导出为Excel",
                f"通讯录_{QDate.currentDate().toString('yyyyMMdd')}.xlsx",
                "Excel文件 (*.xlsx)"
            )
        elif format_type == 'csv':
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "导出为CSV",
                f"通讯录_{QDate.currentDate().toString('yyyyMMdd')}.csv",
                "CSV文件 (*.csv)"
            )
        elif format_type == 'txt':
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "导出为TXT",
                f"通讯录_{QDate.currentDate().toString('yyyyMMdd')}.txt",
                "文本文件 (*.txt)"
            )
        else:
            return

        if not file_path:
            return

        try:
            contacts = None
            if self.current_group_id:
                contacts = self.db.get_all_contacts(self.current_group_id)

            if format_type == 'excel':
                self.import_export.export_to_excel(file_path, contacts)
            elif format_type == 'csv':
                self.import_export.export_to_csv(file_path, contacts)
            elif format_type == 'txt':
                self.import_export.export_to_txt(file_path, contacts)

            QMessageBox.information(self, "成功", f"导出成功！\n文件已保存至：\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"导出失败：{str(e)}")

    def _download_template(self, format_type):
        if format_type == 'excel':
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "下载Excel模板",
                "通讯录导入模板.xlsx",
                "Excel文件 (*.xlsx)"
            )
        else:
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "下载CSV模板",
                "通讯录导入模板.csv",
                "CSV文件 (*.csv)"
            )

        if not file_path:
            return

        try:
            self.import_export.get_import_template(file_path, format_type)
            QMessageBox.information(self, "成功", f"模板下载成功！\n文件已保存至：\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"下载失败：{str(e)}")

    def _show_deduplicate(self):
        dialog = DeduplicateDialog(self.db, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._refresh_contacts()
            self._refresh_groups()

    def _show_about(self):
        QMessageBox.about(
            self,
            "关于通讯录管理系统",
            "<h2>通讯录管理系统</h2>"
            "<p>版本: 1.0.0</p>"
            "<p>一个功能完整的桌面通讯录管理工具</p>"
            "<h3>功能特性:</h3>"
            "<ul>"
            "<li>联系人增删改查</li>"
            "<li>联系人分组管理</li>"
            "<li>快速搜索、模糊搜索</li>"
            "<li>数据导出为Excel/TXT/CSV</li>"
            "<li>批量导入联系人</li>"
            "<li>重复联系人检测与合并</li>"
            "<li>数据本地持久化存储</li>"
            "</ul>"
            "<p>技术栈: Python + PyQt6 + SQLite</p>"
        )


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')

    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(236, 240, 241))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(51, 51, 51))
    palette.setColor(QPalette.ColorRole.Base, QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(248, 249, 250))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(255, 255, 220))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(0, 0, 0))
    palette.setColor(QPalette.ColorRole.Text, QColor(51, 51, 51))
    palette.setColor(QPalette.ColorRole.Button, QColor(236, 240, 241))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(51, 51, 51))
    palette.setColor(QPalette.ColorRole.BrightText, QColor(255, 0, 0))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(52, 152, 219))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
    app.setPalette(palette)

    window = ContactManagerApp()
    window.show()

    sys.exit(app.exec())


if __name__ == '__main__':
    main()
