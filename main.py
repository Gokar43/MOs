# -*- coding: utf-8 -*-
import sys
import urllib.parse
from PyQt6.QtWidgets import (
    QApplication, QWidget, QPushButton, QLabel, QLineEdit, QTextEdit,
    QVBoxLayout, QHBoxLayout, QMessageBox, QComboBox, QListWidget, QFormLayout,
    QDateEdit, QFileDialog
)
from PyQt6.QtGui import QFont, QColor, QPalette, QBrush, QLinearGradient, QDoubleValidator, QPixmap
from PyQt6.QtCore import Qt, QUrl, QDate, QLocale, QBuffer
from PyQt6.QtGui import QDesktopServices

import json
import os
import shutil
import base64

# ===== التدرج اللوني للخلفية =====
def create_gradient_palette(color_start="#7B68EE", color_end="#4B0082"):
    """إنشاء لوحة ألوان بتدرج لوني."""
    palette = QPalette()
    gradient = QLinearGradient(0, 0, 0, 1)
    gradient.setCoordinateMode(QLinearGradient.CoordinateMode.ObjectBoundingMode)
    gradient.setColorAt(0.0, QColor(color_start))
    gradient.setColorAt(1.0, QColor(color_end))
    palette.setBrush(QPalette.ColorRole.Window, QBrush(gradient))
    return palette

# ===== نافذة الملصق =====
class StickerWindow(QWidget):
    """نافذة لعرض ملصق العميل."""
    def __init__(self, client_name, phone, model, issue):
        super().__init__()
        self.setWindowTitle("ملصق العميل")
        self.setGeometry(500, 300, 300, 200)
        self.setPalette(create_gradient_palette("#4B0082", "#7B68EE"))

        layout = QVBoxLayout()

        label_title = QLabel("ملصق بيانات العميل")
        label_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label_title.setStyleSheet("color: white; font-weight: bold; font-size: 20px;")
        layout.addWidget(label_title)

        info = f"""
الاسم: {client_name}
رقم الهاتف: {phone}
موديل الموبايل: {model}
العطل: {issue}
"""
        label_info = QLabel(info)
        label_info.setStyleSheet("color: white; font-size: 18px;")
        label_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(label_info)

        self.setLayout(layout)

# ===== نافذة إضافة وتعديل العميل =====
class AddClientWindow(QWidget):
    """نافذة لإضافة عميل جديد أو تعديل بيانات عميل موجود."""
    def __init__(self, main_window, center_config, invoice_number=None, client_data=None):
        super().__init__()
        self.main_window = main_window
        self.client_data = client_data
        self.invoice_number = invoice_number
        self.center_config = center_config
        self.setWindowTitle("إضافة عميل جديد" if client_data is None else "تعديل بيانات عميل")
        self.setGeometry(300, 100, 1200, 600)
        self.setPalette(create_gradient_palette())

        self.input_fields = {}
        self.initUI()
        
        if self.client_data:
            self.load_client_data()
        elif self.invoice_number:
            self.input_fields["invoice_number"].setText(str(self.invoice_number))
        
    def initUI(self):
        """تهيئة واجهة المستخدم."""
        main_layout = QHBoxLayout()

        # الحقول على اليمين
        right_layout = QVBoxLayout()
        label_invoice_num = QLabel("رقم الفاتورة")
        label_invoice_num.setStyleSheet("color: white; font-size: 16px;")
        input_invoice_num = QLineEdit()
        input_invoice_num.setStyleSheet("background-color: white; font-size: 16px; font-weight: bold;")
        input_invoice_num.setReadOnly(True) 
        right_layout.addWidget(label_invoice_num)
        right_layout.addWidget(input_invoice_num)
        self.input_fields["invoice_number"] = input_invoice_num
        
        right_labels = {
            "client_name": "اسم العميل", "phone_number": "رقم التواصل", "address": "العنوان",
            "phone_type": "نوع الموبايل", "phone_model": "موديل الموبايل", "issue": "العطل",
            "phone_color": "لون الموبايل", "phone_password": "باسورد الموبايل", "phone_accessories": "ملحقات الموبايل"
        }
        for key, label_text in right_labels.items():
            label = QLabel(label_text)
            label.setStyleSheet("color: white; font-size: 16px;")
            input_field = QLineEdit()
            input_field.setStyleSheet("background-color: white; font-size: 16px;")
            right_layout.addWidget(label)
            right_layout.addWidget(input_field)
            self.input_fields[key] = input_field

        # الحقول في الوسط
        middle_layout = QVBoxLayout()
        middle_labels = {
            "inspection_details": "تفاصيل الكشف", "repair_details": "تفاصيل الصيانة",
            "delivery_details": "تفاصيل التسليم", "delivery_date": "تاريخ التسليم",
            "warranty_parts": "القطع التي عليها ضمان", "warranty_period": "مدة الضمان"
        }
        for key, label_text in middle_labels.items():
            label = QLabel(label_text)
            label.setStyleSheet("color: white; font-size: 16px;")
            if key == "delivery_details":
                input_field = QComboBox()
                input_field.addItems(["تم التسليم", "جاهز للتسليم"])
                input_field.setStyleSheet("background-color: white; font-size: 16px;")
            elif "details" in key:
                input_field = QTextEdit()
                input_field.setStyleSheet("background-color: white; font-size: 16px;")
            elif key == "delivery_date":
                input_field = QDateEdit(QDate.currentDate())
                input_field.setCalendarPopup(True)
                input_field.setDisplayFormat("dd/MM/yyyy")
                input_field.setStyleSheet("background-color: white; font-size: 16px;")
            else:
                input_field = QLineEdit()
                input_field.setStyleSheet("background-color: white; font-size: 16px;")
            middle_layout.addWidget(label)
            middle_layout.addWidget(input_field)
            self.input_fields[key] = input_field

        # الحقول على اليسار
        left_layout = QVBoxLayout()
        left_labels = {
            "receive_date": "تاريخ الاستلام", "total_cost": "إجمالي التكلفة",
            "paid_amount": "المبلغ المدفوع", "remaining_amount": "المبلغ المتبقي",
            "repair_engineer": "مهندس الصيانة", "repair_notes": "ملاحظات الصيانة"
        }
        
        double_validator = QDoubleValidator(0.0, 999999999.0, 2)
        double_validator.setNotation(QDoubleValidator.Notation.StandardNotation)
        
        for key, label_text in left_labels.items():
            label = QLabel(label_text)
            label.setStyleSheet("color: white; font-size: 16px;")

            if key == "receive_date":
                input_field = QDateEdit(QDate.currentDate())
                input_field.setCalendarPopup(True)
                input_field.setDisplayFormat("dd/MM/yyyy")
                input_field.setStyleSheet("background-color: white; font-size: 16px;")
            elif key == "repair_engineer":
                # حقل مهندس الصيانة كقائمة منسدلة
                input_field = QComboBox()
                engineers_data = self.main_window.load_engineers()
                engineers = sorted(list(engineers_data.keys()))
                input_field.addItems(engineers)
                input_field.setStyleSheet("background-color: white; font-size: 16px;")
            else:
                input_field = QLineEdit()
                if key in ["total_cost", "paid_amount", "remaining_amount"]:
                    input_field.setValidator(double_validator)
                input_field.setStyleSheet("background-color: white; font-size: 16px;")

            left_layout.addWidget(label)
            left_layout.addWidget(input_field)
            self.input_fields[key] = input_field

        # ربط الإشارة بعد أن تم إنشاء جميع الحقول
        self.input_fields["total_cost"].textChanged.connect(self.update_remaining_amount)
        self.input_fields["paid_amount"].textChanged.connect(self.update_remaining_amount)

        left_layout.addStretch()
        
        # تنبيه ثابت
        static_label = QLabel("مركز الصيانة غير مسؤول عن الموبايل بعد مرور شهر من تاريخ الفاتورة")
        static_label.setWordWrap(True)
        static_label.setStyleSheet("color: red; background-color: white; padding: 4px; font-size: 14px;")
        left_layout.addWidget(QLabel("تنبيه ثابت"))
        left_layout.addWidget(static_label)


        # الأزرار
        btn_layout = QVBoxLayout()
        save_btn = QPushButton("حفظ")
        save_btn.setStyleSheet("background-color: green; color: white; padding: 10px; font-weight: bold; font-size: 16px;")
        save_btn.clicked.connect(self.save_client_data)
        btn_layout.addWidget(save_btn)
        
        print_receive_btn = QPushButton("طباعة إيصال استلام")
        print_receive_btn.setStyleSheet("background-color: #1E90FF; color: white; padding: 10px; font-weight: bold; font-size: 16px;")
        print_receive_btn.clicked.connect(self.print_receive_receipt)
        btn_layout.addWidget(print_receive_btn)
        
        print_delivery_btn = QPushButton("طباعة إيصال تسليم")
        print_delivery_btn.setStyleSheet("background-color: #FF8C00; color: white; padding: 10px; font-weight: bold; font-size: 16px;")
        print_delivery_btn.clicked.connect(self.print_delivery_receipt)
        btn_layout.addWidget(print_delivery_btn)
        
        send_receive_whatsapp_btn = QPushButton("إرسال إيصال استلام عبر واتساب")
        send_receive_whatsapp_btn.setStyleSheet("background-color: #25D366; color: white; padding: 10px; font-weight: bold; font-size: 16px;")
        send_receive_whatsapp_btn.clicked.connect(self.send_receive_whatsapp)
        btn_layout.addWidget(send_receive_whatsapp_btn)

        send_delivery_whatsapp_btn = QPushButton("إرسال إيصال تسليم عبر واتساب")
        send_delivery_whatsapp_btn.setStyleSheet("background-color: #25D366; color: white; padding: 10px; font-weight: bold; font-size: 16px;")
        send_delivery_whatsapp_btn.clicked.connect(self.send_delivery_whatsapp)
        btn_layout.addWidget(send_delivery_whatsapp_btn)

        print_sticker_btn = QPushButton("طباعة ملصق")
        print_sticker_btn.setStyleSheet("background-color: #6A5ACD; color: white; padding: 10px; font-weight: bold; font-size: 16px;")
        print_sticker_btn.clicked.connect(self.print_sticker)
        btn_layout.addWidget(print_sticker_btn)
        
        total_sales_btn = QPushButton("إجمالي المبيعات")
        total_sales_btn.setStyleSheet("background-color: #8A2BE2; color: white; padding: 10px; font-weight: bold; font-size: 16px;")
        total_sales_btn.clicked.connect(self.show_total_sales)
        btn_layout.addWidget(total_sales_btn)
        
        btn_layout.addStretch()

        main_layout.addLayout(btn_layout)
        main_layout.addSpacing(20)
        main_layout.addLayout(left_layout)
        main_layout.addSpacing(30)
        main_layout.addLayout(middle_layout)
        main_layout.addSpacing(30)
        main_layout.addLayout(right_layout)

        self.setLayout(main_layout)

    def load_client_data(self):
        """تحميل بيانات العميل في حقول الإدخال عند التعديل."""
        if not self.client_data:
            return
        
        arabic_to_english = {
            "رقم الفاتورة": "invoice_number", "اسم العميل": "client_name", "رقم التواصل": "phone_number", "العنوان": "address",
            "نوع الموبايل": "phone_type", "موديل الموبايل": "phone_model", "العطل": "issue",
            "لون الموبايل": "phone_color", "باسورد الموبايل": "phone_password", "ملحقات الموبايل": "phone_accessories",
            "تفاصيل الكشف": "inspection_details", "تفاصيل الصيانة": "repair_details",
            "تفاصيل التسليم": "delivery_details", "تاريخ التسليم": "delivery_date",
            "القطع التي عليها ضمان": "warranty_parts", "مدة الضمان": "warranty_period",
            "تاريخ الاستلام": "receive_date", "إجمالي التكلفة": "total_cost",
            "المبلغ المدفوع": "paid_amount", "المبلغ المتبقي": "remaining_amount",
            "مهندس الصيانة": "repair_engineer", "ملاحظات الصيانة": "repair_notes"
        }

        for arabic_key, english_key in arabic_to_english.items():
            value = self.client_data.get(english_key)
            if value is not None:
                field = self.input_fields.get(english_key)
                if field:
                    if isinstance(field, QLineEdit):
                        field.setText(str(value))
                    elif isinstance(field, QTextEdit):
                        field.setText(str(value))
                    elif isinstance(field, QComboBox):
                        index = field.findText(str(value))
                        if index >= 0:
                            field.setCurrentIndex(index)
                    elif isinstance(field, QDateEdit):
                        date = QDate.fromString(str(value), "yyyy-MM-dd")
                        if date.isValid():
                            field.setDate(date)
    
    def validate_basic_info(self):
        name = self.input_fields["client_name"].text().strip()
        phone = self.input_fields["phone_number"].text().strip()
        if not name or not phone:
            QMessageBox.warning(self, "خطأ", "يرجى إدخال اسم العميل ورقم الهاتف.")
            return False
        return True

    def save_client_data(self):
        """حفظ بيانات العميل أو تعديلها."""
        if not self.validate_basic_info():
            return
            
        data = {}
        for key, field in self.input_fields.items():
            if isinstance(field, QLineEdit):
                data[key] = field.text()
            elif isinstance(field, QTextEdit):
                data[key] = field.toPlainText()
            elif isinstance(field, QComboBox):
                data[key] = field.currentText()
            elif isinstance(field, QDateEdit):
                data[key] = field.date().toString("yyyy-MM-dd")
        
        data["invoice_number"] = self.input_fields["invoice_number"].text()
        
        self.main_window.save_client(data["client_name"], data)
        self.close()

    def update_remaining_amount(self):
        """حساب المبلغ المتبقي تلقائيًا."""
        total_cost_text = self.input_fields["total_cost"].text()
        paid_amount_text = self.input_fields["paid_amount"].text()
        
        try:
            total_cost = float(total_cost_text) if total_cost_text else 0
            paid_amount = float(paid_amount_text) if paid_amount_text else 0
            remaining_amount = total_cost - paid_amount
            self.input_fields["remaining_amount"].setText(str(remaining_amount))
        except ValueError:
            pass

    def get_receipt_header(self):
        """إنشاء رأس الإيصال مع بيانات المركز."""
        header = ""
        center_name = self.center_config.get("name")
        center_phone = self.center_config.get("phone")
        center_address = self.center_config.get("address")
        
        if center_name:
            header += f"**مركز {center_name}**\n"
        if center_phone:
            header += f"📞: {center_phone}\n"
        if center_address:
            header += f"📍: {center_address}\n"
        
        return header

    def print_receive_receipt(self):
        if not self.validate_basic_info():
            return

        header = self.get_receipt_header()
        invoice_num = self.input_fields["invoice_number"].text()
        name = self.input_fields["client_name"].text()
        phone = self.input_fields["phone_number"].text()
        model = self.input_fields["phone_model"].text()
        issue = self.input_fields["issue"].text()
        date = self.input_fields["receive_date"].date().toString("dd/MM/yyyy")

        receipt = f"""
{header}
--- إيصال استلام ---
رقم الفاتورة: {invoice_num}
الاسم: {name}
رقم الهاتف: {phone}
موديل الموبايل: {model}
العطل: {issue}
تاريخ الاستلام: {date}
----------------------
"""
        QMessageBox.information(self, "إيصال استلام", receipt)

    def print_delivery_receipt(self):
        if not self.validate_basic_info():
            return
        
        header = self.get_receipt_header()
        invoice_num = self.input_fields["invoice_number"].text()
        name = self.input_fields["client_name"].text()
        phone = self.input_fields["phone_number"].text()
        model = self.input_fields["phone_model"].text()
        cost = self.input_fields["total_cost"].text()

        receipt = f"""
{header}
--- إيصال تسليم ---
رقم الفاتورة: {invoice_num}
الاسم: {name}
رقم الهاتف: {phone}
موديل الموبايل: {model}
إجمالي التكلفة: {cost}
----------------------
"""
        QMessageBox.information(self, "إيصال تسليم", receipt)
        
    def print_receipt(self):
        """يجمع جميع البيانات ويعرضها في رسالة قابلة للطباعة."""
        if not self.validate_basic_info():
            return

        header = self.get_receipt_header()
        data = {}
        for key, field in self.input_fields.items():
            if isinstance(field, QLineEdit):
                data[key] = field.text()
            elif isinstance(field, QTextEdit):
                data[key] = field.toPlainText()
            elif isinstance(field, QComboBox):
                data[key] = field.currentText()
            elif isinstance(field, QDateEdit):
                data[key] = field.date().toString("dd/MM/yyyy")

        english_to_arabic = {
            "invoice_number": "رقم الفاتورة", "client_name": "اسم العميل", "phone_number": "رقم التواصل", "address": "العنوان",
            "phone_type": "نوع الموبايل", "phone_model": "موديل الموبايل", "issue": "العطل",
            "phone_color": "لون الموبايل", "phone_password": "باسورد الموبايل", "phone_accessories": "ملحقات الموبايل",
            "inspection_details": "تفاصيل الكشف", "repair_details": "تفاصيل الصيانة",
            "delivery_details": "تفاصيل التسليم", "delivery_date": "تاريخ التسليم",
            "warranty_parts": "القطع التي عليها ضمان", "warranty_period": "مدة الضمان",
            "receive_date": "تاريخ الاستلام", "total_cost": "إجمالي التكلفة",
            "paid_amount": "المبلغ المدفوع", "remaining_amount": "المبلغ المتبقي",
            "repair_engineer": "مهندس الصيانة", "repair_notes": "ملاحظات الصيانة"
        }

        receipt_text = f"{header}\n--- فاتورة صيانة ---\n"
        for key, value in data.items():
            if value:
                arabic_key = english_to_arabic.get(key, key)
                receipt_text += f"{arabic_key}: {value}\n"
        
        QMessageBox.information(self, "طباعة الفاتورة", receipt_text)

    def send_receive_whatsapp(self):
        if not self.validate_basic_info():
            return
        invoice_num = self.input_fields["invoice_number"].text()
        name = self.input_fields["client_name"].text()
        phone = self.input_fields["phone_number"].text()
        model = self.input_fields["phone_model"].text()
        issue = self.input_fields["issue"].text()
        date = self.input_fields["receive_date"].date().toString("dd/MM/yyyy")

        center_name = self.center_config.get("name")
        center_phone = self.center_config.get("phone")
        
        message = f"""
🌟 *تم استلام جهازكم بنجاح!* 🌟
من مركز: {center_name}
للتواصل: {center_phone}
*--- إيصال استلام للصيانة ---*
 🧾 *رقم الفاتورة:* {invoice_num}
 👨‍💼 *اسم العميل:* {name}
 📞 *رقم الهاتف:* {phone}
 📱 *موديل الجهاز:* {model}
 🛠️ *العطل المبلغ عنه:* {issue}
 🗓️ *تاريخ الاستلام:* {date}
-----------------------------
*ملاحظات:* يُرجى الاحتفاظ بهذا الإيصال. سيتم إرسال إشعار عند الانتهاء من الصيانة.
*شكراً لاختياركم مركز الصيانة*
        """
        self.open_whatsapp(phone, message)

    def send_delivery_whatsapp(self):
        if not self.validate_basic_info():
            return
        invoice_num = self.input_fields["invoice_number"].text()
        name = self.input_fields["client_name"].text()
        phone = self.input_fields["phone_number"].text()
        model = self.input_fields["phone_model"].text()
        cost = self.input_fields["total_cost"].text()
        
        center_name = self.center_config.get("name")
        center_phone = self.center_config.get("phone")

        message = f"""
🎉 *جهازكم جاهز للاستلام!* 🎉
من مركز: {center_name}
للتواصل: {center_phone}

*--- فاتورة الصيانة النهائية ---*
 🧾 *رقم الفاتورة:* {invoice_num}
 👨‍💼 *اسم العميل:* {name}
 📱 *موديل الجهاز:* {model}
 💰 *إجمالي التكلفة:* {cost} جنيه مصري
✅ *الحالة:* جاهز للاستلام
-----------------------------
نتمنى أن تكون الخدمة قد نالت رضاكم.
*شكراً لاختياركم مركز الصيانة*
        """
        self.open_whatsapp(phone, message)

    def open_whatsapp(self, phone, message):
        phone = phone.strip()
        if phone.startswith("0"):
            phone = "20" + phone[1:]
        encoded_msg = urllib.parse.quote(message)
        url = f"https://wa.me/{phone}?text={encoded_msg}"
        QDesktopServices.openUrl(QUrl(url))

    def print_sticker(self):
        if not self.validate_basic_info():
            return
        name = self.input_fields["client_name"].text()
        phone = self.input_fields["phone_number"].text()
        model = self.input_fields["phone_model"].text()
        issue = self.input_fields["issue"].text()

        self.sticker_window = StickerWindow(name, phone, model, issue)
        self.sticker_window.show()

    def show_total_sales(self):
        """عرض إجمالي المبيعات وتفاصيل كل فاتورة."""
        total_sales = 0.0
        details_text = "تفاصيل المبيعات:\n\n"
        
        clients_data = self.main_window.all_clients_data.values()
        
        if not clients_data:
            QMessageBox.information(self, "إجمالي المبيعات", "لا توجد فواتير مسجلة بعد.")
            return

        for client in clients_data:
            invoice_num = client.get("invoice_number", "غير متوفر")
            name = client.get("client_name", "غير متوفر")
            try:
                cost = float(client.get("total_cost", "0.0"))
                total_sales += cost
            except (ValueError, TypeError):
                cost = "قيمة غير صالحة"
            
            details_text += f"رقم الفاتورة: {invoice_num}\n"
            details_text += f"اسم العميل: {name}\n"
            details_text += f"إجمالي التكلفة: {cost}\n"
            details_text += "-" * 20 + "\n"
            
        details_text += f"**المجموع الكلي للمبيعات: {total_sales} جنيه مصري**"
        
        QMessageBox.information(self, "إجمالي المبيعات", details_text)

# ===== نافذة البيانات المحفوظة =====
class SavedDataWindow(QWidget):
    """نافذة لعرض وإدارة بيانات العملاء المحفوظة."""
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.setWindowTitle("البيانات المحفوظة")
        self.setGeometry(400, 150, 600, 400)
        self.setPalette(create_gradient_palette("#4B0082", "#7B68EE"))
        self.initUI()
        self.update_client_list()

    def initUI(self):
        """تهيئة واجهة المستخدم."""
        main_layout = QVBoxLayout()
        
        self.client_name_combo = QComboBox()
        self.client_name_combo.setStyleSheet("background-color: white; font-size: 16px;")
        self.client_name_combo.currentIndexChanged.connect(self.show_client_details)
        main_layout.addWidget(QLabel("اختر اسم العميل:"))
        main_layout.addWidget(self.client_name_combo)

        self.details_label = QLabel("اختر اسماً من القائمة لعرض التفاصيل.")
        self.details_label.setStyleSheet("background-color: white; padding: 10px; border-radius: 5px; font-size: 16px;")
        self.details_label.setWordWrap(True)
        main_layout.addWidget(self.details_label)

        buttons_layout = QHBoxLayout()
        edit_btn = QPushButton("تعديل")
        edit_btn.setStyleSheet("background-color: #1E90FF; color: white; padding: 10px; font-weight: bold; font-size: 16px;")
        edit_btn.clicked.connect(self.edit_client)
        
        delete_btn = QPushButton("حذف")
        delete_btn.setStyleSheet("background-color: #DC143C; color: white; padding: 10px; font-weight: bold; font-size: 16px;")
        delete_btn.clicked.connect(self.delete_client)
        
        buttons_layout.addWidget(edit_btn)
        buttons_layout.addWidget(delete_btn)
        
        main_layout.addLayout(buttons_layout)
        self.setLayout(main_layout)

    def update_client_list(self):
        """تحديث قائمة الأسماء في القائمة المنسدلة."""
        self.client_name_combo.clear()
        self.client_name_combo.addItems(self.main_window.all_clients_data.keys())
        self.show_client_details()

    def show_client_details(self):
        """عرض تفاصيل العميل المحدد."""
        name = self.client_name_combo.currentText()
        if name and name in self.main_window.all_clients_data:
            details = self.main_window.all_clients_data[name]
            english_to_arabic = {
                "invoice_number": "رقم الفاتورة", "client_name": "اسم العميل", "phone_number": "رقم التواصل", "address": "العنوان",
                "phone_type": "نوع الموبايل", "phone_model": "موديل الموبايل", "issue": "العطل",
                "phone_color": "لون الموبايل", "phone_password": "باسورد الموبايل", "phone_accessories": "ملحقات الموبايل",
                "inspection_details": "تفاصيل الكشف", "repair_details": "تفاصيل الصيانة",
                "delivery_details": "تفاصيل التسليم", "delivery_date": "تاريخ التسليم",
                "warranty_parts": "القطع التي عليها ضمان", "warranty_period": "مدة الضمان",
                "receive_date": "تاريخ الاستلام", "total_cost": "إجمالي التكلفة",
                "paid_amount": "المبلغ المدفوع", "remaining_amount": "المبلغ المتبقي",
                "repair_engineer": "مهندس الصيانة", "repair_notes": "ملاحظات الصيانة"
            }
            formatted_details = "\n".join([f"{english_to_arabic.get(key, key)}: {value}" for key, value in details.items()])
            self.details_label.setText(formatted_details)
        else:
            self.details_label.setText("اختر اسماً من القائمة لعرض التفاصيل.")
            
    def edit_client(self):
        """فتح نافذة التعديل للعميل المحدد."""
        name_to_edit = self.client_name_combo.currentText()
        if name_to_edit and name_to_edit in self.main_window.all_clients_data:
            client_data = self.main_window.all_clients_data[name_to_edit]
            self.main_window.open_add_client_window(client_data=client_data)
            self.close()
        else:
            QMessageBox.warning(self, "خطأ", "الرجاء اختيار عميل للتعديل.")

    def delete_client(self):
        """حذف العميل المحدد."""
        name_to_delete = self.client_name_combo.currentText()
        if name_to_delete and name_to_delete in self.main_window.all_clients_data:
            self.main_window.delete_client_data(name_to_delete)
            self.update_client_list()
            QMessageBox.information(self, "تم الحذف", f"تم حذف بيانات العميل {name_to_delete} بنجاح.")
        else:
            QMessageBox.warning(self, "خطأ", "الرجاء اختيار عميل للحذف.")

# ===== نافذة البحث العامة =====
class SearchWindowBase(QWidget):
    """نافذة بحث عامة."""
    def __init__(self, title, placeholder_text, data_dict, format_result_func):
        super().__init__()
        self.setWindowTitle(title)
        self.setGeometry(500, 200, 350, 200)
        self.data_dict = data_dict
        self.format_result_func = format_result_func
        self.initUI(placeholder_text)

    def initUI(self, placeholder_text):
        """تهيئة واجهة المستخدم."""
        layout = QVBoxLayout()
        label = QLabel(f"ادخل {placeholder_text}:")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("font-size: 16px; color: white;")
        input_field = QLineEdit()
        input_field.setStyleSheet("background-color: white; font-size: 16px;")
        result_label = QLabel("")
        result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        result_label.setStyleSheet("font-size: 16px; color: white;")
        result_label.setWordWrap(True)
        search_btn = QPushButton("بحث")
        search_btn.setStyleSheet("font-size: 16px;")
        search_btn.clicked.connect(lambda: self.perform_search(input_field, result_label))

        layout.addWidget(label)
        layout.addWidget(input_field)
        layout.addWidget(search_btn)
        layout.addWidget(result_label)
        self.setLayout(layout)
        self.setPalette(create_gradient_palette())

    def perform_search(self, input_field, result_label):
        """تنفيذ عملية البحث."""
        key = input_field.text().strip()
        result = self.data_dict.get(key)
        if result:
            result_label.setText(self.format_result_func(result, key))
        else:
            result_label.setText("لا توجد بيانات.")

# ===== نافذة إدارة المهندسين المحدثة =====
class ManageEngineersWindow(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.setWindowTitle("إدارة المهندسين")
        self.setGeometry(600, 300, 600, 400)
        self.setPalette(create_gradient_palette("#4682B4", "#191970"))
        
        self.engineers_file = "engineers.json"
        self.engineers_data = self.load_engineers()

        self.initUI()
        self.update_engineer_list()

    def initUI(self):
        main_layout = QHBoxLayout()

        # الجزء الأيمن: حقول الإدخال
        input_layout = QVBoxLayout()
        input_label = QLabel("بيانات المهندس:")
        input_label.setStyleSheet("color: white; font-size: 16px; font-weight: bold;")
        
        form_layout = QFormLayout()
        
        self.name_input = QLineEdit()
        self.name_input.setStyleSheet("background-color: white; font-size: 14px;")
        form_layout.addRow("الاسم:", self.name_input)
        
        self.phone_input = QLineEdit()
        self.phone_input.setStyleSheet("background-color: white; font-size: 14px;")
        form_layout.addRow("رقم الموبايل:", self.phone_input)
        
        self.address_input = QLineEdit()
        self.address_input.setStyleSheet("background-color: white; font-size: 14px;")
        form_layout.addRow("العنوان:", self.address_input)

        input_layout.addWidget(input_label)
        input_layout.addLayout(form_layout)
        
        buttons_layout = QHBoxLayout()
        self.save_btn = QPushButton("حفظ")
        self.save_btn.setStyleSheet("background-color: #28a745; color: white; padding: 8px; font-weight: bold;")
        self.save_btn.clicked.connect(self.save_engineer)

        self.edit_btn = QPushButton("تعديل")
        self.edit_btn.setStyleSheet("background-color: #007bff; color: white; padding: 8px; font-weight: bold;")
        self.edit_btn.clicked.connect(self.edit_engineer)

        self.delete_btn = QPushButton("حذف")
        self.delete_btn.setStyleSheet("background-color: #dc3545; color: white; padding: 8px; font-weight: bold;")
        self.delete_btn.clicked.connect(self.delete_engineer)
        
        buttons_layout.addWidget(self.save_btn)
        buttons_layout.addWidget(self.edit_btn)
        buttons_layout.addWidget(self.delete_btn)
        
        input_layout.addLayout(buttons_layout)
        
        list_layout = QVBoxLayout()
        list_label = QLabel("المهندسون الحاليون:")
        list_label.setStyleSheet("color: white; font-size: 16px; font-weight: bold;")
        self.engineer_list_widget = QListWidget()
        self.engineer_list_widget.setStyleSheet("background-color: white; font-size: 14px;")
        
        self.engineer_list_widget.itemClicked.connect(self.display_engineer_details)

        list_layout.addWidget(list_label)
        list_layout.addWidget(self.engineer_list_widget)

        main_layout.addLayout(input_layout)
        main_layout.addLayout(list_layout)

        self.setLayout(main_layout)

    def load_engineers(self):
        """تحميل بيانات المهندسين من ملف JSON."""
        if os.path.exists(self.engineers_file):
            with open(self.engineers_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}

    def save_engineers(self):
        """حفظ بيانات المهندسين في ملف JSON."""
        with open(self.engineers_file, 'w', encoding='utf-8') as f:
            json.dump(self.engineers_data, f, ensure_ascii=False, indent=4)
        self.main_window.refresh_engineers_list()

    def update_engineer_list(self):
        """تحديث قائمة المهندسين في الواجهة."""
        self.engineer_list_widget.clear()
        for name in self.engineers_data.keys():
            self.engineer_list_widget.addItem(name)
        self.name_input.clear()
        self.phone_input.clear()
        self.address_input.clear()

    def display_engineer_details(self, item):
        """عرض تفاصيل المهندس المحدد في حقول الإدخال."""
        name = item.text()
        details = self.engineers_data.get(name)
        if details:
            self.name_input.setText(name)
            self.phone_input.setText(details.get("phone", ""))
            self.address_input.setText(details.get("address", ""))

    def save_engineer(self):
        """حفظ مهندس جديد أو تعديل بيانات مهندس موجود."""
        name = self.name_input.text().strip()
        phone = self.phone_input.text().strip()
        address = self.address_input.text().strip()
        
        if not name:
            QMessageBox.warning(self, "خطأ", "يجب إدخال اسم المهندس.")
            return

        self.engineers_data[name] = {
            "phone": phone,
            "address": address
        }
        self.save_engineers()
        self.update_engineer_list()
        QMessageBox.information(self, "نجاح", f"تم حفظ المهندس '{name}' بنجاح.")

    def edit_engineer(self):
        """تعديل بيانات المهندس المحدد."""
        current_item = self.engineer_list_widget.currentItem()
        if not current_item:
            QMessageBox.warning(self, "خطأ", "يجب اختيار مهندس للتعديل.")
            return
            
        current_name = current_item.text()
        new_name = self.name_input.text().strip()
        
        if not new_name:
            QMessageBox.warning(self, "خطأ", "يجب إدخال اسم جديد للمهندس.")
            return

        if current_name != new_name:
            if new_name in self.engineers_data:
                QMessageBox.warning(self, "خطأ", "الاسم الجديد موجود بالفعل.")
                return
            del self.engineers_data[current_name]
        
        self.engineers_data[new_name] = {
            "phone": self.phone_input.text().strip(),
            "address": self.address_input.text().strip()
        }
        self.save_engineers()
        self.update_engineer_list()
        QMessageBox.information(self, "نجاح", f"تم تعديل بيانات المهندس '{new_name}' بنجاح.")

    def delete_engineer(self):
        """حذف المهندس المحدد."""
        name_to_delete = self.engineer_list_widget.currentItem().text() if self.engineer_list_widget.currentItem() else None
        
        if not name_to_delete:
            QMessageBox.warning(self, "خطأ", "يجب اختيار مهندس للحذف.")
            return
            
        del self.engineers_data[name_to_delete]
        self.save_engineers()
        self.update_engineer_list()
        QMessageBox.information(self, "نجاح", f"تم حذف المهندس '{name_to_delete}' بنجاح.")

# ===== نافذة إدارة مركز الصيانة المحدثة =====
class ManageServiceCenterWindow(QWidget):
    """نافذة لإدارة مركز الصيانة."""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("إدارة مركز الصيانة")
        self.setGeometry(600, 300, 600, 400)
        self.setPalette(create_gradient_palette("#4682B4", "#191970"))
        self.config_file = "config.json"
        self.initUI()
        self.load_config()

    def initUI(self):
        main_layout = QHBoxLayout()
        
        # الجزء الأيمن: حقول الإدخال والأزرار
        input_layout = QVBoxLayout()
        
        form_layout = QFormLayout()
        
        self.name_input = QLineEdit()
        self.name_input.setStyleSheet("background-color: white; font-size: 14px;")
        form_layout.addRow("اسم مركز الصيانة:", self.name_input)
        
        self.phone_input = QLineEdit()
        self.phone_input.setStyleSheet("background-color: white; font-size: 14px;")
        form_layout.addRow("رقم التواصل:", self.phone_input)
        
        self.address_input = QLineEdit()
        self.address_input.setStyleSheet("background-color: white; font-size: 14px;")
        form_layout.addRow("العنوان:", self.address_input)
        
        input_layout.addLayout(form_layout)
        
        # أزرار اللوجو
        logo_buttons_layout = QHBoxLayout()
        
        btn_add_logo = QPushButton("إضافة لوجو")
        btn_add_logo.setStyleSheet("background-color: #28a745; color: white; padding: 8px; font-weight: bold;")
        btn_add_logo.clicked.connect(self.add_logo)
        
        btn_delete_logo = QPushButton("حذف اللوجو")
        btn_delete_logo.setStyleSheet("background-color: #dc3545; color: white; padding: 8px; font-weight: bold;")
        btn_delete_logo.clicked.connect(self.delete_logo)
        
        logo_buttons_layout.addWidget(btn_add_logo)
        logo_buttons_layout.addWidget(btn_delete_logo)
        
        input_layout.addLayout(logo_buttons_layout)
        
        # زر الحفظ
        btn_save = QPushButton("حفظ البيانات")
        btn_save.setStyleSheet("background-color: #007bff; color: white; padding: 10px; font-weight: bold;")
        btn_save.clicked.connect(self.save_config)
        input_layout.addWidget(btn_save)

        # الجزء الأيسر: عرض اللوجو
        logo_display_layout = QVBoxLayout()
        logo_label = QLabel("شعار المركز:")
        logo_label.setStyleSheet("color: white; font-size: 16px; font-weight: bold;")
        
        self.logo_image_label = QLabel()
        self.logo_image_label.setFixedSize(200, 200)
        self.logo_image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.logo_image_label.setStyleSheet("border: 2px dashed #FFF; background-color: rgba(255, 255, 255, 0.2);")
        
        logo_display_layout.addWidget(logo_label, alignment=Qt.AlignmentFlag.AlignCenter)
        logo_display_layout.addWidget(self.logo_image_label, alignment=Qt.AlignmentFlag.AlignCenter)
        logo_display_layout.addStretch()
        
        main_layout.addLayout(input_layout)
        main_layout.addLayout(logo_display_layout)
        
        self.setLayout(main_layout)

    def load_config(self):
        """تحميل بيانات المركز والشعار من ملف الإعدادات."""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
                    self.name_input.setText(config_data.get("name", ""))
                    self.phone_input.setText(config_data.get("phone", ""))
                    self.address_input.setText(config_data.get("address", ""))
            except json.JSONDecodeError:
                # إذا كان الملف فارغًا أو تالفًا
                config_data = {}
        else:
            config_data = {}
        
        # تحميل الشعار إذا كان موجودًا
        if config_data.get("logo"):
            logo_data = base64.b64decode(config_data["logo"])
            pixmap = QPixmap()
            pixmap.loadFromData(logo_data)
            self.display_logo(pixmap)
        else:
            self.display_logo(None)

    def save_config(self):
        """حفظ بيانات المركز في ملف الإعدادات."""
        config_data = {
            "name": self.name_input.text().strip(),
            "phone": self.phone_input.text().strip(),
            "address": self.address_input.text().strip(),
            "logo": ""
        }
        
        # حفظ الشعار كـ Base64
        if self.logo_image_label.pixmap():
            pixmap = self.logo_image_label.pixmap()
            buffer = QBuffer()
            buffer.open(QBuffer.OpenModeFlag.WriteOnly)
            pixmap.save(buffer, "PNG")
            config_data["logo"] = base64.b64encode(buffer.data()).decode('utf-8')
        
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, ensure_ascii=False, indent=4)
        
        QMessageBox.information(self, "نجاح", "تم حفظ بيانات المركز بنجاح.")

    def add_logo(self):
        """اختيار وحفظ لوجو جديد."""
        file_dialog = QFileDialog(self)
        file_dialog.setNameFilter("Image files (*.jpg *.jpeg *.png)")
        file_dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
        
        if file_dialog.exec():
            selected_file = file_dialog.selectedFiles()[0]
            pixmap = QPixmap(selected_file)
            if not pixmap.isNull():
                self.display_logo(pixmap)
                QMessageBox.information(self, "نجاح", "تم إضافة الشعار بنجاح. اضغط على حفظ لتأكيد التغيير.")
            else:
                QMessageBox.warning(self, "خطأ", "الملف المختار ليس صورة صالحة.")

    def delete_logo(self):
        """حذف اللوجو الحالي."""
        self.display_logo(None)
        QMessageBox.information(self, "نجاح", "تم حذف الشعار. اضغط على حفظ لتأكيد التغيير.")
    
    def display_logo(self, pixmap):
        """عرض اللوجو في الواجهة إذا كان موجودًا."""
        if pixmap and not pixmap.isNull():
            scaled_pixmap = pixmap.scaled(
                self.logo_image_label.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.logo_image_label.setPixmap(scaled_pixmap)
            self.logo_image_label.setText("") # إزالة النص
        else:
            self.logo_image_label.clear()
            self.logo_image_label.setText("لا يوجد شعار")

class SettingsWindow(QWidget):
    """نافذة الإعدادات الرئيسية."""
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.setWindowTitle("الإعدادات")
        self.setGeometry(600, 200, 400, 300)
        self.setPalette(create_gradient_palette("#D2691E", "#8B4513"))

        layout = QVBoxLayout()
        label = QLabel("اختر الإعدادات التي تود تعديلها:")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("color: white; font-weight: bold; font-size: 20px;")
        layout.addWidget(label)

        btn_manage_engineers = QPushButton("إدارة المهندسين")
        btn_manage_engineers.setStyleSheet("background-color: #2F4F4F; color: white; padding: 10px; font-weight: bold; font-size: 16px;")
        btn_manage_engineers.clicked.connect(self.open_manage_engineers)
        layout.addWidget(btn_manage_engineers)

        btn_manage_service_center = QPushButton("إدارة مركز الصيانة")
        btn_manage_service_center.setStyleSheet("background-color: #2F4F4F; color: white; padding: 10px; font-weight: bold; font-size: 16px;")
        btn_manage_service_center.clicked.connect(self.open_manage_service_center)
        layout.addWidget(btn_manage_service_center)
        
        self.setLayout(layout)
        
    def open_manage_engineers(self):
        self.manage_engineers_window = ManageEngineersWindow(self.main_window)
        self.manage_engineers_window.show()

    def open_manage_service_center(self):
        self.manage_service_center_window = ManageServiceCenterWindow()
        self.manage_service_center_window.show()

# ===== النافذة الرئيسية =====
class MainWindow(QWidget):
    """النافذة الرئيسية للتطبيق."""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("برنامج صيانة الموبايل")
        self.setGeometry(200, 100, 1000, 600)
        self.setPalette(create_gradient_palette())
        
        self.clients_file = "clients.json"
        self.center_config_file = "config.json"
        self.all_clients_data = self.load_clients()
        self.center_config = self.load_center_config()
        self.next_invoice_number = self.get_next_invoice_number()

        self.initUI()
        
    def initUI(self):
        """تهيئة واجهة المستخدم."""
        main_layout = QVBoxLayout()
        title = QLabel("برنامج صيانة الموبايل")
        title.setFont(QFont("Arial", 28, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: white;")
        main_layout.addWidget(title)

        add_client_layout = QVBoxLayout()
        btn_add_client = QPushButton("إضافة عميل جديد")
        btn_add_client.setStyleSheet("background-color: #6A5ACD; color: white; padding: 15px; font-weight: bold; font-size: 18px;")
        btn_add_client.clicked.connect(lambda: self.open_add_client_window())
        add_client_layout.addWidget(btn_add_client)
        add_client_layout.addSpacing(20)
        main_layout.addLayout(add_client_layout)

        center_text_layout = QVBoxLayout()
        
        line1 = QLabel("حين تتلاقى الفكرة مع التنفيذ، يولد الإبداع... وهذا البرنامج هو انعكاس حيّ لجهد، ورؤية، وحب للتطوير.")
        line1.setAlignment(Qt.AlignmentFlag.AlignCenter)
        line1.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        line1.setStyleSheet("color: #FFD700; background-color: rgba(0, 0, 0, 0.4); padding: 10px; border-radius: 10px;")
        center_text_layout.addWidget(line1)

        line2 = QLabel("مع تحياتي م/ مصطفي الجبالي")
        line2.setAlignment(Qt.AlignmentFlag.AlignCenter)
        line2.setFont(QFont("Arial", 24, QFont.Weight.Bold))
        line2.setStyleSheet("color: #FFD700; background-color: rgba(0, 0, 0, 0.4); padding: 10px; border-radius: 10px;")
        center_text_layout.addWidget(line2)

        main_layout.addStretch(1)
        main_layout.addLayout(center_text_layout)
        main_layout.addStretch(1)

        buttons_layout = QHBoxLayout()

        btn_search_client_num = QPushButton("بحث برقم الموبايل ")
        btn_search_client_num.setStyleSheet("background-color: #1E90FF; color: white; padding: 15px; font-weight: bold; font-size: 18px;")
        btn_search_client_num.clicked.connect(self.open_search_client_num_window)
        buttons_layout.addWidget(btn_search_client_num)

        btn_search_invoice = QPushButton("بحث عن الفاتورة")
        btn_search_invoice.setStyleSheet("background-color: #FF8C00; color: white; padding: 15px; font-weight: bold; font-size: 18px;")
        btn_search_invoice.clicked.connect(self.open_search_invoice_window)
        buttons_layout.addWidget(btn_search_invoice)

        btn_search_client_name = QPushButton("بحث عن العميل بالاسم")
        btn_search_client_name.setStyleSheet("background-color: #32CD32; color: white; padding: 15px; font-weight: bold; font-size: 18px;")
        btn_search_client_name.clicked.connect(self.open_search_client_name_window)
        buttons_layout.addWidget(btn_search_client_name)

        btn_show_saved_data = QPushButton("البيانات المحفوظة")
        btn_show_saved_data.setStyleSheet("background-color: #808080; color: white; padding: 15px; font-weight: bold; font-size: 18px;")
        btn_show_saved_data.clicked.connect(self.open_saved_data_window)
        buttons_layout.addWidget(btn_show_saved_data)

        btn_settings = QPushButton("إعدادات")
        btn_settings.setStyleSheet("background-color: #8A2BE2; color: white; padding: 15px; font-weight: bold; font-size: 18px;")
        btn_settings.clicked.connect(self.open_settings_window)
        buttons_layout.addWidget(btn_settings)

        main_layout.addLayout(buttons_layout)
        self.setLayout(main_layout)
        
    def load_center_config(self):
        """تحميل بيانات مركز الصيانة من ملف الإعدادات."""
        if os.path.exists(self.center_config_file):
            try:
                with open(self.center_config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return {}
        return {}
        
    def load_clients(self):
        """تحميل بيانات العملاء من ملف JSON."""
        if os.path.exists(self.clients_file):
            with open(self.clients_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}

    def save_clients(self):
        """حفظ بيانات العملاء في ملف JSON."""
        with open(self.clients_file, 'w', encoding='utf-8') as f:
            json.dump(self.all_clients_data, f, ensure_ascii=False, indent=4)

    def get_next_invoice_number(self):
        """يحدد رقم الفاتورة التالي."""
        if self.all_clients_data:
            invoice_numbers = [int(data.get("invoice_number", 0)) for data in self.all_clients_data.values()]
            return max(invoice_numbers) + 1 if invoice_numbers else 1
        return 1

    def save_client(self, name, data):
        """حفظ أو تحديث بيانات عميل."""
        self.all_clients_data[name] = data
        self.save_clients()

    def delete_client_data(self, name):
        """حذف بيانات عميل."""
        if name in self.all_clients_data:
            del self.all_clients_data[name]
            self.save_clients()

    def open_add_client_window(self, client_data=None):
        """فتح نافذة إضافة/تعديل عميل."""
        # تحديث بيانات المركز قبل فتح النافذة
        self.center_config = self.load_center_config()
        if client_data:
            self.add_client_window = AddClientWindow(self, self.center_config, client_data=client_data)
        else:
            self.add_client_window = AddClientWindow(self, self.center_config, invoice_number=self.next_invoice_number)
            self.next_invoice_number += 1
        self.add_client_window.show()

    def open_saved_data_window(self):
        """فتح نافذة البيانات المحفوظة."""
        self.saved_data_window = SavedDataWindow(self)
        self.saved_data_window.show()

    def open_search_client_num_window(self):
        """فتح نافذة البحث برقم العميل."""
        client_by_phone = {data["phone_number"]: data for data in self.all_clients_data.values() if "phone_number" in data}
        self.search_window = SearchWindowBase(
            "بحث برقم العميل",
            "رقم العميل",
            client_by_phone,
            self.format_search_result
        )
        self.search_window.show()

    def open_search_invoice_window(self):
        """فتح نافذة البحث برقم الفاتورة."""
        client_by_invoice = {data["invoice_number"]: data for data in self.all_clients_data.values() if "invoice_number" in data}
        self.search_window = SearchWindowBase(
            "بحث برقم الفاتورة",
            "رقم الفاتورة",
            client_by_invoice,
            self.format_search_result
        )
        self.search_window.show()

    def open_search_client_name_window(self):
        """فتح نافذة البحث بالاسم."""
        self.search_window = SearchWindowBase(
            "بحث بالاسم",
            "اسم العميل",
            self.all_clients_data,
            self.format_search_result
        )
        self.search_window.show()

    def format_search_result(self, data, key):
        """تنسيق نتيجة البحث للعرض."""
        english_to_arabic = {
            "invoice_number": "رقم الفاتورة", "client_name": "اسم العميل", "phone_number": "رقم التواصل", "address": "العنوان",
            "phone_type": "نوع الموبايل", "phone_model": "موديل الموبايل", "issue": "العطل",
            "phone_color": "لون الموبايل", "phone_password": "باسورد الموبايل", "phone_accessories": "ملحقات الموبايل",
            "inspection_details": "تفاصيل الكشف", "repair_details": "تفاصيل الصيانة",
            "delivery_details": "تفاصيل التسليم", "delivery_date": "تاريخ التسليم",
            "warranty_parts": "القطع التي عليها ضمان", "warranty_period": "مدة الضمان",
            "receive_date": "تاريخ الاستلام", "total_cost": "إجمالي التكلفة",
            "paid_amount": "المبلغ المدفوع", "remaining_amount": "المبلغ المتبقي",
            "repair_engineer": "مهندس الصيانة", "repair_notes": "ملاحظات الصيانة"
        }
        formatted_details = "\n".join([f"{english_to_arabic.get(k, k)}: {v}" for k, v in data.items()])
        return formatted_details

    def open_settings_window(self):
        self.settings_window = SettingsWindow(self)
        self.settings_window.show()

    def load_engineers(self):
        """تحميل بيانات المهندسين من ملف JSON."""
        engineers_file = "engineers.json"
        if os.path.exists(engineers_file):
            with open(engineers_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}

    def refresh_engineers_list(self):
        """تحديث قائمة المهندسين في نافذة إضافة عميل."""
        if hasattr(self, 'add_client_window') and self.add_client_window.isVisible():
            engineers_data = self.load_engineers()
            engineers = sorted(list(engineers_data.keys()))
            engineer_combo_box = self.add_client_window.input_fields.get("repair_engineer")
            if engineer_combo_box:
                engineer_combo_box.clear()
                engineer_combo_box.addItems(engineers)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    locale = QLocale(QLocale.Language.Arabic, QLocale.Country.Egypt)
    QLocale.setDefault(locale)
    
    main_window = MainWindow()
    main_window.show()
    sys.exit(app.exec())

