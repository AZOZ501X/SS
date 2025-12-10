import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime, timedelta
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageTemplate, Frame
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm, inch
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
import arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image as PILImage, ImageDraw, ImageFont
import barcode
from barcode.writer import ImageWriter
import io
import os
import json
import sqlite3
import hashlib
from decimal import Decimal
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import pandas as pd
from datetime import date
import qrcode
import threading

class ProfessionalAccountingSystem:
    def __init__(self, root):
        self.root = root
        self.root.title("النظام المحاسبي المتكامل - شركة الريم الشرقي للتجارة")
        self.root.geometry("1600x900")
        
        # إعداد قاعدة البيانات
        self.setup_database()
        
        # تحميل إعدادات النظام
        self.load_settings()
        
        # إعداد الخطوط العربية
        self.setup_arabic_fonts()
        
        # تحميل الشعار
        self.load_logo()
        
        # إنشاء واجهة المستخدم
        self.setup_ui()
        
        # تحميل البيانات الأولية
        self.load_initial_data()
        
    def setup_database(self):
        """إنشاء وإعداد قاعدة البيانات"""
        self.conn = sqlite3.connect('accounting_system.db', check_same_thread=False)
        self.cursor = self.conn.cursor()
        
        # إنشاء الجداول
        self.create_tables()
        
    def create_tables(self):
        """إنشاء جداول قاعدة البيانات"""
        tables = [
            """CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE,
                name_ar TEXT NOT NULL,
                name_en TEXT,
                category TEXT,
                unit TEXT,
                purchase_price DECIMAL(10,2),
                sale_price DECIMAL(10,2),
                min_stock INTEGER,
                current_stock INTEGER DEFAULT 0,
                created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                notes TEXT
            )""",
            
            """CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE,
                name_ar TEXT NOT NULL,
                name_en TEXT,
                type TEXT DEFAULT 'عميل',
                phone TEXT,
                mobile TEXT,
                email TEXT,
                address TEXT,
                balance DECIMAL(10,2) DEFAULT 0,
                tax_number TEXT,
                notes TEXT,
                created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""",
            
            """CREATE TABLE IF NOT EXISTS suppliers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE,
                name_ar TEXT NOT NULL,
                name_en TEXT,
                phone TEXT,
                mobile TEXT,
                email TEXT,
                address TEXT,
                balance DECIMAL(10,2) DEFAULT 0,
                tax_number TEXT,
                notes TEXT,
                created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""",
            
            """CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_number TEXT UNIQUE,
                invoice_type TEXT, -- 'بيع' أو 'شراء'
                customer_id INTEGER,
                supplier_id INTEGER,
                date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                subtotal DECIMAL(10,2),
                discount DECIMAL(10,2),
                tax DECIMAL(10,2),
                total DECIMAL(10,2),
                paid_amount DECIMAL(10,2),
                remaining_amount DECIMAL(10,2),
                status TEXT DEFAULT 'معلقة',
                payment_method TEXT,
                notes TEXT,
                FOREIGN KEY (customer_id) REFERENCES customers(id),
                FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
            )""",
            
            """CREATE TABLE IF NOT EXISTS invoice_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_id INTEGER,
                item_id INTEGER,
                quantity INTEGER,
                unit_price DECIMAL(10,2),
                discount DECIMAL(10,2),
                total DECIMAL(10,2),
                FOREIGN KEY (invoice_id) REFERENCES invoices(id),
                FOREIGN KEY (item_id) REFERENCES items(id)
            )""",
            
            """CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT, -- 'دخل' أو 'مصروف' أو 'تحويل'
                amount DECIMAL(10,2),
                category TEXT,
                date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                description TEXT,
                reference TEXT,
                created_by TEXT
            )""",
            
            """CREATE TABLE IF NOT EXISTS stock_movements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER,
                movement_type TEXT, -- 'دخول' أو 'خروج' أو 'تالف'
                quantity INTEGER,
                unit_price DECIMAL(10,2),
                total DECIMAL(10,2),
                date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                reference TEXT,
                notes TEXT,
                FOREIGN KEY (item_id) REFERENCES items(id)
            )""",
            
            """CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE,
                password TEXT,
                full_name TEXT,
                role TEXT,
                permissions TEXT,
                is_active INTEGER DEFAULT 1
            )"""
        ]
        
        for table_sql in tables:
            try:
                self.cursor.execute(table_sql)
            except Exception as e:
                print(f"Error creating table: {e}")
        
        self.conn.commit()
        
        # إنشاء المستخدم الافتراضي إذا لم يكن موجوداً
        self.cursor.execute("SELECT COUNT(*) FROM users")
        if self.cursor.fetchone()[0] == 0:
            default_password = hashlib.sha256("admin123".encode()).hexdigest()
            self.cursor.execute(
                "INSERT INTO users (username, password, full_name, role) VALUES (?, ?, ?, ?)",
                ("admin", default_password, "مدير النظام", "مدير")
            )
            self.conn.commit()
    
    def setup_arabic_fonts(self):
        """إعداد الخطوط العربية"""
        try:
            # محاولة تسجيل خطوط عربية
            arabic_fonts = ['arial.ttf', 'tahoma.ttf', 'seguiui.ttf']
            for font in arabic_fonts:
                try:
                    pdfmetrics.registerFont(TTFont('Arabic', font))
                    break
                except:
                    continue
        except:
            pass
        
        # خطوط للواجهة
        self.font_arabic = ('Arial', 12)
        self.font_arabic_bold = ('Arial', 12, 'bold')
        self.font_arabic_large = ('Arial', 14, 'bold')
    
    def load_logo(self):
        """تحميل شعار الشركة"""
        try:
            # محاولة تحميل الشعار من الملف
            self.logo_image = None
            logo_paths = ['logo.jpeg', 'logo.jpg', 'logo.png', '20b6a958-5819-4379-bf01-8d473c1cc3ea.jpeg']
            
            for path in logo_paths:
                if os.path.exists(path):
                    self.logo_image = PILImage.open(path)
                    # تحويل إلى حجم مناسب
                    self.logo_image.thumbnail((200, 100), PILImage.Resampling.LANCZOS)
                    break
        except Exception as e:
            print(f"Error loading logo: {e}")
            self.logo_image = None
    
    def setup_ui(self):
        """إنشاء واجهة المستخدم الرئيسية"""
        # شريط العنوان
        title_frame = tk.Frame(self.root, bg='#1a237e', height=100)
        title_frame.pack(fill='x')
        
        # الشعار والنص
        logo_frame = tk.Frame(title_frame, bg='#1a237e')
        logo_frame.pack(side='right', padx=20, pady=10)
        
        if self.logo_image:
            # عرض الشعار في الواجهة
            from PIL import ImageTk
            self.logo_tk = ImageTk.PhotoImage(self.logo_image)
            logo_label = tk.Label(logo_frame, image=self.logo_tk, bg='#1a237e')
            logo_label.pack()
        
        # نص الشركة
        company_text = "شركة الريم الشرقي للتجارة\nAL RIM AL SHARQI TRADING CO.\nنظام محاسبي متكامل - ألمنيوم | حدادة | نجارة | مطابخ"
        company_label = tk.Label(title_frame, 
                                text=company_text,
                                font=('Arial', 16, 'bold'),
                                fg='#ffd700',  # لون ذهبي
                                bg='#1a237e',
                                justify='right')
        company_label.pack(side='right', padx=20, pady=10)
        
        # قائمة التبويبات الرئيسية
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=5)
        
        # إنشاء التبويبات
        self.create_dashboard_tab()
        self.create_inventory_tab()
        self.create_sales_tab()
        self.create_purchases_tab()
        self.create_customers_tab()
        self.create_suppliers_tab()
        self.create_accounting_tab()
        self.create_reports_tab()
        
        # شريط الحالة
        self.status_bar = tk.Label(self.root, 
                                  text="جاهز | تم تحميل النظام المحاسبي المتكامل",
                                  bd=1, 
                                  relief=tk.SUNKEN, 
                                  anchor=tk.W,
                                  font=('Arial', 10))
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # تحديث الساعة
        self.update_clock()
    
    def update_clock(self):
        """تحديث الساعة في شريط الحالة"""
        now = datetime.now().strftime("%Y/%m/%d %I:%M:%S %p")
        self.status_bar.config(text=f"جاهز | {now} | نظام الريم الشرقي للتجارة")
        self.root.after(1000, self.update_clock)
    
    def create_dashboard_tab(self):
        """إنشاء تبويب لوحة التحكم"""
        dashboard_frame = tk.Frame(self.notebook, bg='#f5f5f5')
        self.notebook.add(dashboard_frame, text="لوحة التحكم")
        
        # إحصائيات سريعة
        stats_frame = tk.Frame(dashboard_frame, bg='white', relief=tk.RAISED, bd=2)
        stats_frame.pack(fill='x', padx=10, pady=10)
        
        stats = [
            ("💰 المبيعات اليوم", "#4CAF50", self.get_daily_sales),
            ("📦 المخزون", "#2196F3", self.get_inventory_value),
            ("👥 العملاء", "#9C27B0", self.get_customers_count),
            ("🏭 الموردين", "#FF9800", self.get_suppliers_count),
            ("📈 الأرباح", "#00BCD4", self.get_profits),
            ("📉 المصروفات", "#F44336", self.get_expenses)
        ]
        
        for i, (title, color, func) in enumerate(stats):
            stat_frame = tk.Frame(stats_frame, bg=color, width=200, height=100)
            stat_frame.grid(row=i//3, column=i%3, padx=10, pady=10, sticky='nsew')
            stat_frame.pack_propagate(False)
            
            value = func()
            tk.Label(stat_frame, 
                    text=title,
                    font=('Arial', 12, 'bold'),
                    bg=color,
                    fg='white').pack(pady=(10, 5))
            
            tk.Label(stat_frame,
                    text=str(value),
                    font=('Arial', 24, 'bold'),
                    bg=color,
                    fg='white').pack()
            
            # جعل الأعمدة متساوية
            stats_frame.grid_columnconfigure(i%3, weight=1)
        
        # مخططات
        charts_frame = tk.Frame(dashboard_frame, bg='white')
        charts_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # مخطط المبيعات
        sales_chart_frame = tk.LabelFrame(charts_frame, text="مخطط المبيعات الشهري", font=('Arial', 12, 'bold'))
        sales_chart_frame.pack(side='left', fill='both', expand=True, padx=5, pady=5)
        
        # هنا يمكن إضافة مخطط بياني حقيقي
        tk.Label(sales_chart_frame, 
                text="مخطط المبيعات سيعرض هنا",
                font=('Arial', 10),
                pady=50).pack()
        
        # مخطط المخزون
        inventory_chart_frame = tk.LabelFrame(charts_frame, text="أعلى 10 أصناف بالمخزون", font=('Arial', 12, 'bold'))
        inventory_chart_frame.pack(side='right', fill='both', expand=True, padx=5, pady=5)
        
        tk.Label(inventory_chart_frame,
                text="مخطط المخزون سيعرض هنا",
                font=('Arial', 10),
                pady=50).pack()
    
    def create_inventory_tab(self):
        """إنشاء تبويب المخزون"""
        inventory_frame = tk.Frame(self.notebook)
        self.notebook.add(inventory_frame, text="المخزون")
        
        # شريط الأدوات
        toolbar = tk.Frame(inventory_frame, bg='#e3f2fd')
        toolbar.pack(fill='x', padx=5, pady=5)
        
        buttons = [
            ("➕ إضافة صنف", self.add_item_dialog),
            ("✏️ تعديل", self.edit_item),
            ("🗑️ حذف", self.delete_item),
            ("📦 حركة المخزون", self.show_stock_movements),
            ("📊 تقرير المخزون", self.generate_inventory_report),
            ("🖨️ طباعة الباركود", self.print_barcodes)
        ]
        
        for text, command in buttons:
            tk.Button(toolbar,
                     text=text,
                     command=command,
                     bg='#2196F3',
                     fg='white',
                     font=('Arial', 10, 'bold'),
                     padx=10,
                     pady=5).pack(side='left', padx=2)
        
        # مربع البحث
        search_frame = tk.Frame(toolbar, bg='#e3f2fd')
        search_frame.pack(side='right', padx=10)
        
        tk.Label(search_frame, text="بحث:", bg='#e3f2fd').pack(side='left')
        self.search_entry = tk.Entry(search_frame, width=30)
        self.search_entry.pack(side='left', padx=5)
        self.search_entry.bind('<KeyRelease>', self.search_items)
        
        tk.Button(search_frame,
                 text="بحث",
                 command=self.search_items,
                 bg='#4CAF50',
                 fg='white').pack(side='left')
        
        # شجرة عرض الأصناف
        tree_frame = tk.Frame(inventory_frame)
        tree_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        columns = ('id', 'code', 'name_ar', 'category', 'unit', 'purchase_price', 
                  'sale_price', 'current_stock', 'min_stock', 'value')
        
        self.items_tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=20)
        
        # تعيين العناوين العربية
        arabic_headers = ['ID', 'الكود', 'اسم الصنف', 'التصنيف', 'الوحدة', 'سعر الشراء', 
                         'سعر البيع', 'المخزون', 'الحد الأدنى', 'القيمة']
        
        for col, header in zip(columns, arabic_headers):
            self.items_tree.heading(col, text=header)
            self.items_tree.column(col, width=100)
        
        # شريط التمرير
        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=self.items_tree.yview)
        self.items_tree.configure(yscrollcommand=scrollbar.set)
        
        self.items_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # ربط حدث الاختيار
        self.items_tree.bind('<<TreeviewSelect>>', self.on_item_select)
        
        # تحميل البيانات
        self.load_items()
    
    def create_sales_tab(self):
        """إنشاء تبويب المبيعات"""
        sales_frame = tk.Frame(self.notebook)
        self.notebook.add(sales_frame, text="المبيعات")
        
        # الإطار العلوي - معلومات الفاتورة
        top_frame = tk.Frame(sales_frame)
        top_frame.pack(fill='x', padx=10, pady=10)
        
        # معلومات العميل
        customer_frame = tk.LabelFrame(top_frame, text="معلومات العميل", font=('Arial', 12, 'bold'))
        customer_frame.pack(side='left', fill='both', expand=True, padx=5)
        
        tk.Label(customer_frame, text="اسم العميل:").grid(row=0, column=0, sticky='e', pady=5)
        self.customer_combo = ttk.Combobox(customer_frame, width=30)
        self.customer_combo.grid(row=0, column=1, padx=5, pady=5)
        
        tk.Label(customer_frame, text="الهاتف:").grid(row=1, column=0, sticky='e', pady=5)
        self.customer_phone = tk.Entry(customer_frame, width=30)
        self.customer_phone.grid(row=1, column=1, padx=5, pady=5)
        
        # معلومات الفاتورة
        invoice_frame = tk.LabelFrame(top_frame, text="معلومات الفاتورة", font=('Arial', 12, 'bold'))
        invoice_frame.pack(side='right', fill='both', expand=True, padx=5)
        
        tk.Label(invoice_frame, text="رقم الفاتورة:").grid(row=0, column=0, sticky='e', pady=5)
        self.invoice_number = tk.Label(invoice_frame, text="SA-001", font=('Arial', 12, 'bold'))
        self.invoice_number.grid(row=0, column=1, padx=5, pady=5)
        
        tk.Label(invoice_frame, text="التاريخ:").grid(row=1, column=0, sticky='e', pady=5)
        self.invoice_date = tk.Label(invoice_frame, text=datetime.now().strftime("%Y/%m/%d"))
        self.invoice_date.grid(row=1, column=1, padx=5, pady=5)
        
        # إضافة الأصناف
        middle_frame = tk.Frame(sales_frame)
        middle_frame.pack(fill='x', padx=10, pady=10)
        
        tk.Label(middle_frame, text="إضافة أصناف:", font=('Arial', 12, 'bold')).pack(anchor='w')
        
        add_frame = tk.Frame(middle_frame)
        add_frame.pack(fill='x', pady=5)
        
        tk.Label(add_frame, text="الصنف:").pack(side='left')
        self.sale_item_combo = ttk.Combobox(add_frame, width=40)
        self.sale_item_combo.pack(side='left', padx=5)
        self.load_items_for_sales()
        
        tk.Label(add_frame, text="الكمية:").pack(side='left', padx=(20,5))
        self.sale_quantity = tk.Spinbox(add_frame, from_=1, to=1000, width=10)
        self.sale_quantity.pack(side='left', padx=5)
        
        tk.Label(add_frame, text="السعر:").pack(side='left', padx=(20,5))
        self.sale_price = tk.Entry(add_frame, width=15)
        self.sale_price.pack(side='left', padx=5)
        
        tk.Button(add_frame,
                 text="إضافة",
                 command=self.add_to_sale_invoice,
                 bg='#4CAF50',
                 fg='white').pack(side='left', padx=20)
        
        # قائمة أصناف الفاتورة
        list_frame = tk.Frame(sales_frame)
        list_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        columns = ('id', 'item', 'quantity', 'price', 'discount', 'total')
        self.sale_items_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=10)
        
        headers = ['ID', 'الصنف', 'الكمية', 'السعر', 'الخصم', 'المجموع']
        for col, header in zip(columns, headers):
            self.sale_items_tree.heading(col, text=header)
            self.sale_items_tree.column(col, width=120)
        
        scrollbar = ttk.Scrollbar(list_frame, orient='vertical', command=self.sale_items_tree.yview)
        self.sale_items_tree.configure(yscrollcommand=scrollbar.set)
        
        self.sale_items_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # الإجماليات والأزرار
        bottom_frame = tk.Frame(sales_frame)
        bottom_frame.pack(fill='x', padx=10, pady=10)
        
        # الإجماليات
        totals_frame = tk.Frame(bottom_frame)
        totals_frame.pack(side='left', fill='y', padx=20)
        
        tk.Label(totals_frame, text="الإجمالي:", font=('Arial', 12)).grid(row=0, column=0, sticky='e', pady=5)
        self.subtotal_label = tk.Label(totals_frame, text="0.00", font=('Arial', 12, 'bold'))
        self.subtotal_label.grid(row=0, column=1, padx=10, pady=5)
        
        tk.Label(totals_frame, text="الخصم:", font=('Arial', 12)).grid(row=1, column=0, sticky='e', pady=5)
        self.discount_entry = tk.Entry(totals_frame, width=15)
        self.discount_entry.grid(row=1, column=1, padx=10, pady=5)
        self.discount_entry.insert(0, "0")
        
        tk.Label(totals_frame, text="الضريبة (15%):", font=('Arial', 12)).grid(row=2, column=0, sticky='e', pady=5)
        self.tax_label = tk.Label(totals_frame, text="0.00", font=('Arial', 12, 'bold'))
        self.tax_label.grid(row=2, column=1, padx=10, pady=5)
        
        tk.Label(totals_frame, text="المجموع النهائي:", font=('Arial', 14, 'bold')).grid(row=3, column=0, sticky='e', pady=10)
        self.total_label = tk.Label(totals_frame, text="0.00", font=('Arial', 14, 'bold'), fg='red')
        self.total_label.grid(row=3, column=1, padx=10, pady=10)
        
        # أزرار التحكم
        buttons_frame = tk.Frame(bottom_frame)
        buttons_frame.pack(side='right', padx=20)
        
        sale_buttons = [
            ("💾 حفظ الفاتورة", self.save_sale_invoice),
            ("🧾 طباعة الفاتورة", self.print_sale_invoice),
            ("🔄 فاتورة جديدة", self.new_sale_invoice),
            ("💰 سداد", self.process_payment),
            ("📧 إرسال بالبريد", self.email_invoice)
        ]
        
        for i, (text, command) in enumerate(sale_buttons):
            btn = tk.Button(buttons_frame,
                          text=text,
                          command=command,
                          bg='#2196F3',
                          fg='white',
                          font=('Arial', 11, 'bold'),
                          width=15,
                          height=2)
            btn.grid(row=i//2, column=i%2, padx=5, pady=5)
    
    def create_purchases_tab(self):
        """إنشاء تبويب المشتريات"""
        purchases_frame = tk.Frame(self.notebook)
        self.notebook.add(purchases_frame, text="المشتريات")
        
        # تصميم مشابه لتبويب المبيعات ولكن للمشتريات
        tk.Label(purchases_frame, 
                text="واجهة المشتريات - مشابهة لواجهة المبيعات",
                font=('Arial', 14, 'bold'),
                pady=50).pack()
        
        # سيتم تنفيذها بشكل مشابه لتبويب المبيعات
    
    def create_customers_tab(self):
        """إنشاء تبويب العملاء"""
        customers_frame = tk.Frame(self.notebook)
        self.notebook.add(customers_frame, text="العملاء")
        
        # شريط الأدوات
        toolbar = tk.Frame(customers_frame, bg='#e8f5e9')
        toolbar.pack(fill='x', padx=5, pady=5)
        
        customer_buttons = [
            ("➕ عميل جديد", self.add_customer_dialog),
            ("✏️ تعديل", self.edit_customer),
            ("🗑️ حذف", self.delete_customer),
            ("💰 كشف حساب", self.customer_statement),
            ("📊 تقرير العملاء", self.customers_report)
        ]
        
        for text, command in customer_buttons:
            tk.Button(toolbar,
                     text=text,
                     command=command,
                     bg='#4CAF50',
                     fg='white',
                     font=('Arial', 10, 'bold'),
                     padx=10,
                     pady=5).pack(side='left', padx=2)
        
        # شجرة العملاء
        tree_frame = tk.Frame(customers_frame)
        tree_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        columns = ('id', 'code', 'name_ar', 'type', 'phone', 'mobile', 'balance', 'created_date')
        self.customers_tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=20)
        
        arabic_headers = ['ID', 'الكود', 'اسم العميل', 'النوع', 'الهاتف', 'الجوال', 'الرصيد', 'تاريخ التسجيل']
        for col, header in zip(columns, arabic_headers):
            self.customers_tree.heading(col, text=header)
            self.customers_tree.column(col, width=120)
        
        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=self.customers_tree.yview)
        self.customers_tree.configure(yscrollcommand=scrollbar.set)
        
        self.customers_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        self.load_customers()
    
    def create_suppliers_tab(self):
        """إنشاء تبويب الموردين"""
        suppliers_frame = tk.Frame(self.notebook)
        self.notebook.add(suppliers_frame, text="الموردين")
        
        # مشابه لتبويب العملاء
        tk.Label(suppliers_frame,
                text="واجهة إدارة الموردين - مشابهة لواجهة العملاء",
                font=('Arial', 14, 'bold'),
                pady=50).pack()
        
        # سيتم تنفيذها بشكل مشابه
    
    def create_accounting_tab(self):
        """إنشاء تبويب الحسابات"""
        accounting_frame = tk.Frame(self.notebook)
        self.notebook.add(accounting_frame, text="الحسابات")
        
        notebook = ttk.Notebook(accounting_frame)
        notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # تبويب اليومية
        journal_frame = tk.Frame(notebook)
        notebook.add(journal_frame, text="اليومية العامة")
        
        # تبويب الميزانية
        balance_frame = tk.Frame(notebook)
        notebook.add(balance_frame, text="الميزانية")
        
        # تبويب قائمة الدخل
        income_frame = tk.Frame(notebook)
        notebook.add(income_frame, text="قائمة الدخل")
        
        # تبويب التدفقات النقدية
        cashflow_frame = tk.Frame(notebook)
        notebook.add(cashflow_frame, text="التدفقات النقدية")
        
        # إضافة محتوى لكل تبويب
        self.setup_journal_tab(journal_frame)
        self.setup_balance_sheet_tab(balance_frame)
        self.setup_income_statement_tab(income_frame)
        self.setup_cashflow_tab(cashflow_frame)
    
    def create_reports_tab(self):
        """إنشاء تبويب التقارير"""
        reports_frame = tk.Frame(self.notebook)
        self.notebook.add(reports_frame, text="التقارير")
        
        # قائمة التقارير
        reports_listbox = tk.Listbox(reports_frame, font=('Arial', 12), height=20)
        reports_listbox.pack(side='left', fill='both', padx=10, pady=10)
        
        reports = [
            "📊 تقرير المبيعات اليومي",
            "📈 تقرير المبيعات الشهري",
            "📉 تقرير المشتريات",
            "💰 تقرير الأرباح والخسائر",
            "📦 تقرير المخزون",
            "👥 تقرير العملاء",
            "🏭 تقرير الموردين",
            "💸 تقرير المصروفات",
            "🏦 تقرير الخزنة",
            "📋 تقرير الفواتير"
        ]
        
        for report in reports:
            reports_listbox.insert(tk.END, report)
        
        # زر عرض التقرير
        tk.Button(reports_frame,
                 text="عرض التقرير المحدد",
                 command=lambda: self.show_report(reports_listbox.get(tk.ACTIVE)),
                 bg='#2196F3',
                 fg='white',
                 font=('Arial', 12, 'bold'),
                 width=20,
                 height=2).pack(side='right', padx=50, pady=10)
    
    def setup_journal_tab(self, parent):
        """إعداد تبويب اليومية"""
        tk.Label(parent,
                text="اليومية العامة - جميع الحركات المالية",
                font=('Arial', 14, 'bold')).pack(pady=10)
        
        # شجرة عرض اليومية
        columns = ('id', 'date', 'type', 'description', 'debit', 'credit', 'balance')
        tree = ttk.Treeview(parent, columns=columns, show='headings', height=15)
        
        headers = ['رقم', 'التاريخ', 'النوع', 'الوصف', 'مدين', 'دائن', 'الرصيد']
        for col, header in zip(columns, headers):
            tree.heading(col, text=header)
            tree.column(col, width=100)
        
        scrollbar = ttk.Scrollbar(parent, orient='vertical', command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        tree.pack(side='left', fill='both', expand=True, padx=10, pady=10)
        scrollbar.pack(side='right', fill='y')
    
    def setup_balance_sheet_tab(self, parent):
        """إعداد تبويب الميزانية"""
        tk.Label(parent,
                text="الميزانية العمومية",
                font=('Arial', 16, 'bold')).pack(pady=20)
        
        # جدول الميزانية
        balance_data = [
            ["الأصول", ""],
            ["النقدية", "0.00"],
            ["الذمم المدينة", "0.00"],
            ["المخزون", "0.00"],
            ["مجموع الأصول", "0.00"],
            ["", ""],
            ["الخصوم وحقوق الملكية", ""],
            ["الذمم الدائنة", "0.00"],
            ["رأس المال", "0.00"],
            ["الأرباح المحتجزة", "0.00"],
            ["مجموع الخصوم وحقوق الملكية", "0.00"]
        ]
        
        for i, (account, amount) in enumerate(balance_data):
            frame = tk.Frame(parent)
            frame.pack(fill='x', padx=50, pady=2)
            
            tk.Label(frame, text=account, font=('Arial', 12, 'bold' if i in [0, 6] else 'normal')).pack(side='left')
            tk.Label(frame, text=amount, font=('Arial', 12, 'bold' if i in [4, 10] else 'normal')).pack(side='right')
    
    def setup_income_statement_tab(self, parent):
        """إعداد تبويب قائمة الدخل"""
        tk.Label(parent,
                text="قائمة الدخل (الأرباح والخسائر)",
                font=('Arial', 16, 'bold')).pack(pady=20)
        
        # حساب الإيرادات
        revenue_frame = tk.LabelFrame(parent, text="الإيرادات", font=('Arial', 12, 'bold'))
        revenue_frame.pack(fill='x', padx=50, pady=10)
        
        tk.Label(revenue_frame, text="المبيعات:").pack(side='left', padx=20)
        tk.Label(revenue_frame, text="0.00", font=('Arial', 12, 'bold')).pack(side='right', padx=20)
        
        # حساب المصروفات
        expenses_frame = tk.LabelFrame(parent, text="المصروفات", font=('Arial', 12, 'bold'))
        expenses_frame.pack(fill='x', padx=50, pady=10)
        
        expenses = [("رواتب", "0.00"), ("إيجار", "0.00"), ("كهرباء", "0.00"), ("إعلانات", "0.00")]
        
        for expense, amount in expenses:
            frame = tk.Frame(expenses_frame)
            frame.pack(fill='x', padx=20, pady=2)
            tk.Label(frame, text=expense).pack(side='left')
            tk.Label(frame, text=amount).pack(side='right')
        
        # صافي الربح
        profit_frame = tk.Frame(parent, bg='#e8f5e9')
        profit_frame.pack(fill='x', padx=50, pady=20)
        
        tk.Label(profit_frame, 
                text="صافي الربح:",
                font=('Arial', 14, 'bold'),
                bg='#e8f5e9').pack(side='left', padx=20)
        
        tk.Label(profit_frame,
                text="0.00",
                font=('Arial', 16, 'bold'),
                fg='green',
                bg='#e8f5e9').pack(side='right', padx=20)
    
    def setup_cashflow_tab(self, parent):
        """إعداد تبويب التدفقات النقدية"""
        tk.Label(parent,
                text="قائمة التدفقات النقدية",
                font=('Arial', 16, 'bold')).pack(pady=20)
        
        # تدفقات تشغيلية
        operational_frame = tk.LabelFrame(parent, text="الأنشطة التشغيلية", font=('Arial', 12, 'bold'))
        operational_frame.pack(fill='x', padx=50, pady=10)
        
        tk.Label(operational_frame, text="صافي الدخل:").pack(side='left', padx=20)
        tk.Label(operational_frame, text="0.00").pack(side='right', padx=20)
    
    def load_initial_data(self):
        """تحميل البيانات الأولية"""
        # توليد رقم فاتورة جديد
        self.generate_new_invoice_number()
        
        # تحميل العملاء
        self.load_customers_combo()
    
    def generate_new_invoice_number(self):
        """توليد رقم فاتورة جديد"""
        try:
            self.cursor.execute("SELECT MAX(CAST(SUBSTR(invoice_number, 4) AS INTEGER)) FROM invoices WHERE invoice_number LIKE 'SA-%'")
            result = self.cursor.fetchone()
            last_number = result[0] if result[0] else 0
            new_number = f"SA-{last_number + 1:03d}"
            self.invoice_number.config(text=new_number)
        except:
            self.invoice_number.config(text="SA-001")
    
    def load_customers_combo(self):
        """تحميل قائمة العملاء في Combobox"""
        try:
            self.cursor.execute("SELECT id, name_ar FROM customers ORDER BY name_ar")
            customers = self.cursor.fetchall()
            customer_dict = {}
            for cust_id, name in customers:
                customer_dict[name] = cust_id
            
            self.customer_combo['values'] = list(customer_dict.keys())
            if customers:
                self.customer_combo.set(customers[0][1])
        except:
            pass
    
    def load_items_for_sales(self):
        """تحميل الأصناف للبيع"""
        try:
            self.cursor.execute("SELECT id, name_ar, sale_price FROM items WHERE current_stock > 0 ORDER BY name_ar")
            items = self.cursor.fetchall()
            item_list = []
            self.item_prices = {}
            
            for item_id, name, price in items:
                item_list.append(f"{name} - {price:.2f}")
                self.item_prices[name] = (item_id, price)
            
            self.sale_item_combo['values'] = item_list
            if items:
                self.sale_item_combo.set(item_list[0])
        except:
            pass
    
    def add_to_sale_invoice(self):
        """إضافة صنف إلى فاتورة البيع"""
        selected_item = self.sale_item_combo.get()
        if not selected_item:
            messagebox.showwarning("تحذير", "يرجى اختيار صنف")
            return
        
        try:
            item_name = selected_item.split(' - ')[0]
            item_id, default_price = self.item_prices[item_name]
            
            quantity = int(self.sale_quantity.get())
            price = float(self.sale_price.get() or default_price)
            
            total = quantity * price
            
            # إضافة إلى الشجرة
            self.sale_items_tree.insert('', 'end', values=(
                item_id,
                item_name,
                quantity,
                f"{price:.2f}",
                "0.00",
                f"{total:.2f}"
            ))
            
            # تحديث الإجماليات
            self.update_invoice_totals()
            
            # مسح الحقول
            self.sale_quantity.delete(0, 'end')
            self.sale_quantity.insert(0, '1')
            self.sale_price.delete(0, 'end')
            
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")
    
    def update_invoice_totals(self):
        """تحديث إجماليات الفاتورة"""
        subtotal = 0
        for item in self.sale_items_tree.get_children():
            values = self.sale_items_tree.item(item)['values']
            total = float(values[5])
            subtotal += total
        
        discount = float(self.discount_entry.get() or 0)
        tax = subtotal * 0.15
        final_total = subtotal - discount + tax
        
        self.subtotal_label.config(text=f"{subtotal:.2f}")
        self.tax_label.config(text=f"{tax:.2f}")
        self.total_label.config(text=f"{final_total:.2f}")
    
    def print_sale_invoice(self):
        """طباعة فاتورة البيع"""
        if len(self.sale_items_tree.get_children()) == 0:
            messagebox.showwarning("تحذير", "لا توجد أصناف في الفاتورة")
            return
        
        # إنشاء ملف PDF
        filename = f"فاتورة_{self.invoice_number.cget('text')}.pdf"
        doc = SimpleDocTemplate(filename, pagesize=A4, rightMargin=20, leftMargin=20, topMargin=50, bottomMargin=20)
        
        story = []
        styles = getSampleStyleSheet()
        
        # إعداد النص العربي
        arabic_style = ParagraphStyle(
            'ArabicStyle',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            alignment=2  # محاذاة لليمين
        )
        
        # العنوان
        title_style = ParagraphStyle(
            'TitleStyle',
            parent=styles['Heading1'],
            fontSize=20,
            spaceAfter=20,
            alignment=1
        )
        
        # إضافة الشعار إذا موجود
        if hasattr(self, 'logo_image'):
            try:
                # حفظ الشعار مؤقتاً
                logo_path = "temp_logo.jpg"
                self.logo_image.save(logo_path)
                
                # إضافة الشعار
                logo = Image(logo_path, width=100, height=50)
                story.append(logo)
                story.append(Spacer(1, 10))
            except:
                pass
        
        # معلومات الشركة
        company_info = [
            "شركة الريم الشرقي للتجارة",
            "AL RIM AL SHARQI TRADING CO.",
            "تخصص: ألمنيوم | حدادة | نجارة | مطابخ",
            f"الهاتف: {self.company_phone}",
            f"العنوان: {self.company_address}"
        ]
        
        for info in company_info:
            story.append(Paragraph(info, title_style if info.startswith("شركة") else arabic_style))
        
        story.append(Spacer(1, 20))
        
        # معلومات الفاتورة
        invoice_info = [
            f"فاتورة بيع رقم: {self.invoice_number.cget('text')}",
            f"التاريخ: {datetime.now().strftime('%Y/%m/%d')}",
            f"الوقت: {datetime.now().strftime('%I:%M:%S %p')}"
        ]
        
        for info in invoice_info:
            story.append(Paragraph(info, arabic_style))
        
        story.append(Spacer(1, 10))
        
        # معلومات العميل
        customer_name = self.customer_combo.get()
        if customer_name:
            story.append(Paragraph(f"اسم العميل: {customer_name}", arabic_style))
            story.append(Paragraph(f"الهاتف: {self.customer_phone.get()}", arabic_style))
        
        story.append(Spacer(1, 20))
        
        # جدول الأصناف
        data = [["م", "الصنف", "الكمية", "السعر", "المجموع"]]
        
        for i, item in enumerate(self.sale_items_tree.get_children(), 1):
            values = self.sale_items_tree.item(item)['values']
            data.append([
                str(i),
                values[1],
                values[2],
                values[3],
                values[5]
            ])
        
        table = Table(data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1a237e")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor("#ffd700")),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        
        story.append(table)
        story.append(Spacer(1, 20))
        
        # الإجماليات
        subtotal = float(self.subtotal_label.cget('text'))
        discount = float(self.discount_entry.get() or 0)
        tax = float(self.tax_label.cget('text'))
        total = float(self.total_label.cget('text'))
        
        totals = [
            ["الإجمالي:", f"{subtotal:.2f} ر.س"],
            ["الخصم:", f"{discount:.2f} ر.س"],
            ["الضريبة (15%):", f"{tax:.2f} ر.س"],
            ["المجموع النهائي:", f"{total:.2f} ر.س"]
        ]
        
        for label, value in totals:
            story.append(Paragraph(f"{label} {value}", arabic_style))
        
        story.append(Spacer(1, 30))
        
        # إنشاء باركود
        barcode_value = self.invoice_number.cget('text')
        try:
            # إنشاء باركود
            barcode_img = self.create_barcode(barcode_value)
            if barcode_img:
                story.append(Image(barcode_img, width=200, height=50))
                story.append(Spacer(1, 10))
        except:
            pass
        
        # تذييل الفاتورة
        footer = [
            "شكراً لتعاملكم مع شركة الريم الشرقي للتجارة",
            "هذا المستند صادر من النظام المحاسبي الآلي",
            "للاستفسار: ٠٥٥٥٥٥٥٥٥",
            "جميع الحقوق محفوظة © 2024"
        ]
        
        for line in footer:
            story.append(Paragraph(line, arabic_style))
            story.append(Spacer(1, 5))
        
        # إنشاء PDF
        doc.build(story)
        
        # إنشاء QR Code
        self.create_qrcode(barcode_value)
        
        messagebox.showinfo("نجاح", f"تم طباعة الفاتورة بنجاح\nتم حفظها في: {filename}")
        
        # فتح الملف تلقائياً
        try:
            os.startfile(filename)
        except:
            pass
    
    def create_barcode(self, value):
        """إنشاء باركود"""
        try:
            # استخدام مكتبة barcode
            from barcode import Code128
            from barcode.writer import ImageWriter
            
            # إنشاء الباركود
            barcode = Code128(value, writer=ImageWriter())
            
            # حفظ الصورة مؤقتاً
            filename = f"barcode_{value}"
            barcode.save(filename)
            
            return f"{filename}.png"
        except Exception as e:
            print(f"Error creating barcode: {e}")
            return None
    
    def create_qrcode(self, value):
        """إنشاء QR Code"""
        try:
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            
            qr.add_data(value)
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            img.save(f"qrcode_{value}.png")
        except:
            pass
    
    def save_sale_invoice(self):
        """حفظ فاتورة البيع في قاعدة البيانات"""
        if len(self.sale_items_tree.get_children()) == 0:
            messagebox.showwarning("تحذير", "لا توجد أصناف في الفاتورة")
            return
        
        try:
            # جمع بيانات الفاتورة
            invoice_data = {
                'invoice_number': self.invoice_number.cget('text'),
                'date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'customer_name': self.customer_combo.get(),
                'subtotal': float(self.subtotal_label.cget('text')),
                'discount': float(self.discount_entry.get() or 0),
                'tax': float(self.tax_label.cget('text')),
                'total': float(self.total_label.cget('text')),
                'items': []
            }
            
            # حفظ في قاعدة البيانات
            self.cursor.execute("""
                INSERT INTO invoices (invoice_number, invoice_type, date, subtotal, discount, tax, total, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                invoice_data['invoice_number'],
                'بيع',
                invoice_data['date'],
                invoice_data['subtotal'],
                invoice_data['discount'],
                invoice_data['tax'],
                invoice_data['total'],
                'مكتملة'
            ))
            
            invoice_id = self.cursor.lastrowid
            
            # حفظ الأصناف
            for item in self.sale_items_tree.get_children():
                values = self.sale_items_tree.item(item)['values']
                item_id = values[0]
                quantity = int(values[2])
                price = float(values[3])
                total = float(values[5])
                
                self.cursor.execute("""
                    INSERT INTO invoice_items (invoice_id, item_id, quantity, unit_price, total)
                    VALUES (?, ?, ?, ?, ?)
                """, (invoice_id, item_id, quantity, price, total))
                
                # تحديث المخزون
                self.cursor.execute("""
                    UPDATE items SET current_stock = current_stock - ? WHERE id = ?
                """, (quantity, item_id))
            
            self.conn.commit()
            
            # تسجيل الحركة المالية
            self.cursor.execute("""
                INSERT INTO transactions (type, amount, category, description, reference)
                VALUES (?, ?, ?, ?, ?)
            """, (
                'دخل',
                invoice_data['total'],
                'مبيعات',
                f"فاتورة بيع رقم {invoice_data['invoice_number']}",
                invoice_data['invoice_number']
            ))
            
            self.conn.commit()
            
            messagebox.showinfo("نجاح", "تم حفظ الفاتورة بنجاح")
            self.new_sale_invoice()
            
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ في الحفظ: {str(e)}")
    
    def new_sale_invoice(self):
        """إنشاء فاتورة جديدة"""
        # مسح الحقول
        for item in self.sale_items_tree.get_children():
            self.sale_items_tree.delete(item)
        
        self.subtotal_label.config(text="0.00")
        self.tax_label.config(text="0.00")
        self.total_label.config(text="0.00")
        self.discount_entry.delete(0, 'end')
        self.discount_entry.insert(0, '0')
        
        # توليد رقم فاتورة جديد
        self.generate_new_invoice_number()
    
    def process_payment(self):
        """معالجة السداد"""
        total = float(self.total_label.cget('text'))
        
        payment_window = tk.Toplevel(self.root)
        payment_window.title("سداد الفاتورة")
        payment_window.geometry("400x300")
        
        tk.Label(payment_window, 
                text=f"المبلغ المستحق: {total:.2f} ر.س",
                font=('Arial', 14, 'bold')).pack(pady=20)
        
        tk.Label(payment_window, text="المبلغ المدفوع:").pack(pady=10)
        paid_entry = tk.Entry(payment_window, font=('Arial', 12))
        paid_entry.pack(pady=5)
        paid_entry.insert(0, str(total))
        
        tk.Label(payment_window, text="طريقة الدفع:").pack(pady=10)
        payment_method = ttk.Combobox(payment_window, values=['نقداً', 'شيك', 'تحويل بنكي', 'بطاقة ائتمان'])
        payment_method.pack(pady=5)
        payment_method.set('نقداً')
        
        def process():
            try:
                paid = float(paid_entry.get())
                change = paid - total
                
                if change >= 0:
                    messagebox.showinfo("نجاح", f"تم السداد بنجاح\nالإرجاع: {change:.2f} ر.س")
                    payment_window.destroy()
                else:
                    messagebox.showwarning("تحذير", "المبلغ غير كافي")
            except:
                messagebox.showerror("خطأ", "المبلغ غير صحيح")
        
        tk.Button(payment_window,
                 text="تأكيد السداد",
                 command=process,
                 bg='#4CAF50',
                 fg='white',
                 font=('Arial', 12, 'bold'),
                 width=15).pack(pady=20)
    
    def email_invoice(self):
        """إرسال الفاتورة بالبريد"""
        messagebox.showinfo("معلومة", "هذه الميزة تحتاج إعداد خادم بريد")
    
    def add_customer_dialog(self):
        """نافذة إضافة عميل جديد"""
        dialog = tk.Toplevel(self.root)
        dialog.title("إضافة عميل جديد")
        dialog.geometry("500x600")
        
        # حقول البيانات
        fields = [
            ("الكود", "code"),
            ("الاسم العربي", "name_ar"),
            ("الاسم الإنجليزي", "name_en"),
            ("النوع", "type"),
            ("الهاتف", "phone"),
            ("الجوال", "mobile"),
            ("البريد الإلكتروني", "email"),
            ("العنوان", "address"),
            ("رقم الضريبي", "tax_number"),
            ("ملاحظات", "notes")
        ]
        
        entries = {}
        
        for i, (label, key) in enumerate(fields):
            tk.Label(dialog, text=label + ":").grid(row=i, column=0, sticky='e', padx=10, pady=5)
            
            if key == 'type':
                entry = ttk.Combobox(dialog, values=['عميل', 'موزع', 'وكيل'])
                entry.set('عميل')
            elif key == 'notes':
                entry = tk.Text(dialog, width=30, height=4)
            else:
                entry = tk.Entry(dialog, width=30)
            
            entry.grid(row=i, column=1, padx=10, pady=5)
            entries[key] = entry
        
        def save_customer():
            # جمع البيانات
            customer_data = {}
            for key, entry in entries.items():
                if key == 'notes':
                    customer_data[key] = entry.get("1.0", tk.END).strip()
                else:
                    customer_data[key] = entry.get().strip()
            
            # التحقق من البيانات
            if not customer_data['name_ar']:
                messagebox.showwarning("تحذير", "الاسم العربي مطلوب")
                return
            
            try:
                # حفظ في قاعدة البيانات
                self.cursor.execute("""
                    INSERT INTO customers (code, name_ar, name_en, type, phone, mobile, email, address, tax_number, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    customer_data['code'],
                    customer_data['name_ar'],
                    customer_data['name_en'],
                    customer_data['type'],
                    customer_data['phone'],
                    customer_data['mobile'],
                    customer_data['email'],
                    customer_data['address'],
                    customer_data['tax_number'],
                    customer_data['notes']
                ))
                
                self.conn.commit()
                messagebox.showinfo("نجاح", "تم حفظ العميل بنجاح")
                dialog.destroy()
                self.load_customers()
                self.load_customers_combo()
                
            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")
        
        tk.Button(dialog,
                 text="حفظ",
                 command=save_customer,
                 bg='#4CAF50',
                 fg='white',
                 font=('Arial', 12, 'bold'),
                 width=15).grid(row=len(fields), column=0, columnspan=2, pady=20)
    
    def load_customers(self):
        """تحميل قائمة العملاء"""
        try:
            # مسح البيانات الحالية
            for item in self.customers_tree.get_children():
                self.customers_tree.delete(item)
            
            # تحميل البيانات الجديدة
            self.cursor.execute("""
                SELECT id, code, name_ar, type, phone, mobile, balance, 
                       strftime('%Y-%m-%d', created_date) as date
                FROM customers 
                ORDER BY name_ar
            """)
            
            customers = self.cursor.fetchall()
            for customer in customers:
                self.customers_tree.insert('', 'end', values=customer)
                
        except Exception as e:
            print(f"Error loading customers: {e}")
    
    def load_items(self):
        """تحميل قائمة الأصناف"""
        try:
            # مسح البيانات الحالية
            for item in self.items_tree.get_children():
                self.items_tree.delete(item)
            
            # تحميل البيانات الجديدة
            self.cursor.execute("""
                SELECT id, code, name_ar, category, unit, 
                       purchase_price, sale_price, current_stock, min_stock,
                       (purchase_price * current_stock) as value
                FROM items 
                ORDER BY name_ar
            """)
            
            items = self.cursor.fetchall()
            for item in items:
                formatted_item = list(item)
                # تنسيق الأسعار
                formatted_item[5] = f"{formatted_item[5]:.2f}"
                formatted_item[6] = f"{formatted_item[6]:.2f}"
                formatted_item[9] = f"{formatted_item[9]:.2f}"
                self.items_tree.insert('', 'end', values=formatted_item)
                
        except Exception as e:
            print(f"Error loading items: {e}")
    
    def add_item_dialog(self):
        """نافذة إضافة صنف جديد"""
        dialog = tk.Toplevel(self.root)
        dialog.title("إضافة صنف جديد")
        dialog.geometry("500x700")
        
        # حقول البيانات
        fields = [
            ("الكود", "code"),
            ("الاسم العربي", "name_ar"),
            ("الاسم الإنجليزي", "name_en"),
            ("التصنيف", "category"),
            ("الوحدة", "unit"),
            ("سعر الشراء", "purchase_price"),
            ("سعر البيع", "sale_price"),
            ("الحد الأدنى للمخزون", "min_stock"),
            ("المخزون الحالي", "current_stock"),
            ("ملاحظات", "notes")
        ]
        
        entries = {}
        
        for i, (label, key) in enumerate(fields):
            tk.Label(dialog, text=label + ":").grid(row=i, column=0, sticky='e', padx=10, pady=5)
            
            if key == 'category':
                entry = ttk.Combobox(dialog, values=['ألمنيوم', 'حدادة', 'نجارة', 'مطابخ', 'اكسسوارات', 'مواد خام', 'خدمات'])
                entry.set('ألمنيوم')
            elif key == 'unit':
                entry = ttk.Combobox(dialog, values=['قطعة', 'متر', 'متر مربع', 'كيلو', 'لتر', 'مجموعة', 'ساعة'])
                entry.set('قطعة')
            elif key == 'notes':
                entry = tk.Text(dialog, width=30, height=4)
            else:
                entry = tk.Entry(dialog, width=30)
                if key in ['purchase_price', 'sale_price']:
                    entry.insert(0, '0.00')
                elif key in ['min_stock', 'current_stock']:
                    entry.insert(0, '0')
            
            entry.grid(row=i, column=1, padx=10, pady=5)
            entries[key] = entry
        
        def save_item():
            # جمع البيانات
            item_data = {}
            for key, entry in entries.items():
                if key == 'notes':
                    item_data[key] = entry.get("1.0", tk.END).strip()
                else:
                    item_data[key] = entry.get().strip()
            
            # التحقق من البيانات
            if not item_data['name_ar']:
                messagebox.showwarning("تحذير", "الاسم العربي مطلوب")
                return
            
            try:
                # تحويل الأنواع الرقمية
                item_data['purchase_price'] = float(item_data['purchase_price'] or 0)
                item_data['sale_price'] = float(item_data['sale_price'] or 0)
                item_data['min_stock'] = int(item_data['min_stock'] or 0)
                item_data['current_stock'] = int(item_data['current_stock'] or 0)
                
                # حفظ في قاعدة البيانات
                self.cursor.execute("""
                    INSERT INTO items (code, name_ar, name_en, category, unit, 
                                      purchase_price, sale_price, min_stock, current_stock, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    item_data['code'],
                    item_data['name_ar'],
                    item_data['name_en'],
                    item_data['category'],
                    item_data['unit'],
                    item_data['purchase_price'],
                    item_data['sale_price'],
                    item_data['min_stock'],
                    item_data['current_stock'],
                    item_data['notes']
                ))
                
                self.conn.commit()
                messagebox.showinfo("نجاح", "تم حفظ الصنف بنجاح")
                dialog.destroy()
                self.load_items()
                self.load_items_for_sales()
                
            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")
        
        tk.Button(dialog,
                 text="حفظ",
                 command=save_item,
                 bg='#4CAF50',
                 fg='white',
                 font=('Arial', 12, 'bold'),
                 width=15).grid(row=len(fields), column=0, columnspan=2, pady=20)
    
    def edit_item(self):
        """تعديل الصنف المحدد"""
        selection = self.items_tree.selection()
        if not selection:
            messagebox.showwarning("تحذير", "يرجى اختيار صنف للتعديل")
            return
        
        # سيتم تنفيذ نافذة التعديل المشابهة للإضافة
        messagebox.showinfo("معلومة", "ميزة التعديل قيد التطوير")
    
    def delete_item(self):
        """حذف الصنف المحدد"""
        selection = self.items_tree.selection()
        if not selection:
            messagebox.showwarning("تحذير", "يرجى اختيار صنف للحذف")
            return
        
        if messagebox.askyesno("تأكيد", "هل أنت متأكد من حذف هذا الصنف؟"):
            item_id = self.items_tree.item(selection[0])['values'][0]
            
            try:
                self.cursor.execute("DELETE FROM items WHERE id = ?", (item_id,))
                self.conn.commit()
                messagebox.showinfo("نجاح", "تم حذف الصنف بنجاح")
                self.load_items()
                self.load_items_for_sales()
            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")
    
    def show_stock_movements(self):
        """عرض حركة المخزون"""
        movements_window = tk.Toplevel(self.root)
        movements_window.title("حركة المخزون")
        movements_window.geometry("1000x600")
        
        # فلتر حسب التاريخ
        filter_frame = tk.Frame(movements_window)
        filter_frame.pack(fill='x', padx=10, pady=10)
        
        tk.Label(filter_frame, text="من تاريخ:").pack(side='left', padx=5)
        from_date = tk.Entry(filter_frame, width=12)
        from_date.pack(side='left', padx=5)
        from_date.insert(0, date.today().strftime("%Y-%m-01"))
        
        tk.Label(filter_frame, text="إلى تاريخ:").pack(side='left', padx=5)
        to_date = tk.Entry(filter_frame, width=12)
        to_date.pack(side='left', padx=5)
        to_date.insert(0, date.today().strftime("%Y-%m-%d"))
        
        tk.Button(filter_frame,
                 text="عرض",
                 command=lambda: self.load_stock_movements(movements_window, from_date.get(), to_date.get()),
                 bg='#2196F3',
                 fg='white').pack(side='left', padx=20)
    
    def load_stock_movements(self, window, from_date, to_date):
        """تحميل حركة المخزون"""
        try:
            # شجرة العرض
            tree_frame = tk.Frame(window)
            tree_frame.pack(fill='both', expand=True, padx=10, pady=10)
            
            columns = ('id', 'date', 'item_name', 'movement_type', 'quantity', 'unit_price', 'total', 'reference')
            tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=20)
            
            headers = ['ID', 'التاريخ', 'الصنف', 'نوع الحركة', 'الكمية', 'سعر الوحدة', 'الإجمالي', 'المرجع']
            for col, header in zip(columns, headers):
                tree.heading(col, text=header)
                tree.column(col, width=120)
            
            scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=tree.yview)
            tree.configure(yscrollcommand=scrollbar.set)
            
            tree.pack(side='left', fill='both', expand=True)
            scrollbar.pack(side='right', fill='y')
            
            # تحميل البيانات
            self.cursor.execute("""
                SELECT sm.id, sm.date, i.name_ar, sm.movement_type, sm.quantity, 
                       sm.unit_price, sm.total, sm.reference
                FROM stock_movements sm
                JOIN items i ON sm.item_id = i.id
                WHERE DATE(sm.date) BETWEEN ? AND ?
                ORDER BY sm.date DESC
            """, (from_date, to_date))
            
            movements = self.cursor.fetchall()
            for movement in movements:
                tree.insert('', 'end', values=movement)
                
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")
    
    def generate_inventory_report(self):
        """توليد تقرير المخزون"""
        try:
            self.cursor.execute("""
                SELECT category, 
                       COUNT(*) as items_count,
                       SUM(current_stock) as total_stock,
                       SUM(purchase_price * current_stock) as total_value
                FROM items
                GROUP BY category
                ORDER BY total_value DESC
            """)
            
            categories = self.cursor.fetchall()
            
            # عرض التقرير
            report_window = tk.Toplevel(self.root)
            report_window.title("تقرير المخزون حسب التصنيف")
            report_window.geometry("800x500")
            
            tk.Label(report_window, 
                    text="تقرير المخزون حسب التصنيف",
                    font=('Arial', 16, 'bold')).pack(pady=20)
            
            # جدول التقرير
            tree_frame = tk.Frame(report_window)
            tree_frame.pack(fill='both', expand=True, padx=20, pady=10)
            
            columns = ('category', 'items_count', 'total_stock', 'total_value')
            tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=15)
            
            headers = ['التصنيف', 'عدد الأصناف', 'إجمالي الكمية', 'القيمة الإجمالية']
            for col, header in zip(columns, headers):
                tree.heading(col, text=header)
                tree.column(col, width=150)
            
            scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=tree.yview)
            tree.configure(yscrollcommand=scrollbar.set)
            
            tree.pack(side='left', fill='both', expand=True)
            scrollbar.pack(side='right', fill='y')
            
            # إضافة البيانات
            for category in categories:
                formatted_category = list(category)
                formatted_category[3] = f"{formatted_category[3]:.2f}"
                tree.insert('', 'end', values=formatted_category)
            
            # إجمالي القيمة
            total_value = sum(category[3] for category in categories)
            tk.Label(report_window,
                    text=f"القيمة الإجمالية للمخزون: {total_value:.2f} ر.س",
                    font=('Arial', 14, 'bold'),
                    fg='green').pack(pady=10)
            
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")
    
    def print_barcodes(self):
        """طباعة الباركود للأصناف"""
        selection = self.items_tree.selection()
        if not selection:
            messagebox.showwarning("تحذير", "يرجى اختيار أصناف لطباعة الباركود")
            return
        
        # إنشاء PDF للباركود
        filename = "barcodes.pdf"
        doc = SimpleDocTemplate(filename, pagesize=(100*mm, 150*mm))
        story = []
        
        for item in selection:
            values = self.items_tree.item(item)['values']
            item_code = values[1]  # كود الصنف
            item_name = values[2]  # اسم الصنف
            
            try:
                # إنشاء باركود
                barcode_img = self.create_barcode(item_code)
                if barcode_img:
                    # إضافة الباركود
                    story.append(Image(barcode_img, width=150, height=50))
                    
                    # إضافة اسم الصنف
                    arabic_style = ParagraphStyle(
                        'ArabicStyle',
                        fontName='Helvetica',
                        fontSize=10,
                        alignment=1
                    )
                    story.append(Paragraph(item_name, arabic_style))
                    story.append(Spacer(1, 10))
                    
                    # إضافة سعر البيع
                    sale_price = values[6]  # سعر البيع
                    story.append(Paragraph(f"السعر: {sale_price} ر.س", arabic_style))
                    story.append(Spacer(1, 20))
            except:
                pass
        
        if story:
            doc.build(story)
            messagebox.showinfo("نجاح", f"تم إنشاء ملف الباركود: {filename}")
            
            # فتح الملف
            try:
                os.startfile(filename)
            except:
                pass
    
    def customer_statement(self):
        """عرض كشف حساب العميل"""
        selection = self.customers_tree.selection()
        if not selection:
            messagebox.showwarning("تحذير", "يرجى اختيار عميل")
            return
        
        customer_id = self.customers_tree.item(selection[0])['values'][0]
        
        statement_window = tk.Toplevel(self.root)
        statement_window.title("كشف حساب العميل")
        statement_window.geometry("1200x700")
        
        # تحميل بيانات العميل
        self.cursor.execute("SELECT name_ar, balance FROM customers WHERE id = ?", (customer_id,))
        customer = self.cursor.fetchone()
        
        if customer:
            customer_name, balance = customer
            
            # عنوان الكشف
            title = f"كشف حساب العميل: {customer_name}"
            tk.Label(statement_window,
                    text=title,
                    font=('Arial', 16, 'bold')).pack(pady=20)
            
            tk.Label(statement_window,
                    text=f"الرصيد الحالي: {balance:.2f} ر.س",
                    font=('Arial', 14),
                    fg='green' if balance >= 0 else 'red').pack(pady=10)
            
            # تحميل الحركات
            self.cursor.execute("""
                SELECT date, description, reference, 
                       CASE WHEN type = 'دخل' THEN amount ELSE 0 END as debit,
                       CASE WHEN type = 'مصروف' THEN amount ELSE 0 END as credit
                FROM transactions 
                WHERE reference LIKE ? OR description LIKE ?
                ORDER BY date DESC
            """, (f"%{customer_name}%", f"%{customer_name}%"))
            
            transactions = self.cursor.fetchall()
            
            if transactions:
                # جدول الحركات
                tree_frame = tk.Frame(statement_window)
                tree_frame.pack(fill='both', expand=True, padx=20, pady=10)
                
                columns = ('date', 'description', 'reference', 'debit', 'credit', 'balance')
                tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=15)
                
                headers = ['التاريخ', 'الوصف', 'المرجع', 'مدين', 'دائن', 'الرصيد']
                for col, header in zip(columns, headers):
                    tree.heading(col, text=header)
                    tree.column(col, width=150)
                
                scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=tree.yview)
                tree.configure(yscrollcommand=scrollbar.set)
                
                tree.pack(side='left', fill='both', expand=True)
                scrollbar.pack(side='right', fill='y')
                
                # حساب الرصيد الجاري
                running_balance = balance
                for trans in transactions:
                    date, desc, ref, debit, credit = trans
                    running_balance = running_balance - debit + credit
                    tree.insert('', 'end', values=(date, desc, ref, f"{debit:.2f}", f"{credit:.2f}", f"{running_balance:.2f}"))
            else:
                tk.Label(statement_window,
                        text="لا توجد حركات لهذا العميل",
                        font=('Arial', 12),
                        fg='gray').pack(pady=50)
    
    def customers_report(self):
        """تقرير العملاء"""
        try:
            self.cursor.execute("""
                SELECT name_ar, phone, balance, 
                       (SELECT COUNT(*) FROM invoices WHERE customer_id = customers.id AND status = 'مكتملة') as invoices_count,
                       (SELECT SUM(total) FROM invoices WHERE customer_id = customers.id AND status = 'مكتملة') as total_sales
                FROM customers
                ORDER BY balance DESC
            """)
            
            customers = self.cursor.fetchall()
            
            # عرض التقرير
            report_window = tk.Toplevel(self.root)
            report_window.title("تقرير العملاء")
            report_window.geometry("1200x600")
            
            tk.Label(report_window,
                    text="تقرير العملاء",
                    font=('Arial', 16, 'bold')).pack(pady=20)
            
            # جدول التقرير
            tree_frame = tk.Frame(report_window)
            tree_frame.pack(fill='both', expand=True, padx=20, pady=10)
            
            columns = ('name', 'phone', 'balance', 'invoices_count', 'total_sales')
            tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=20)
            
            headers = ['اسم العميل', 'الهاتف', 'الرصيد', 'عدد الفواتير', 'إجمالي المشتريات']
            for col, header in zip(columns, headers):
                tree.heading(col, text=header)
                tree.column(col, width=150)
            
            scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=tree.yview)
            tree.configure(yscrollcommand=scrollbar.set)
            
            tree.pack(side='left', fill='both', expand=True)
            scrollbar.pack(side='right', fill='y')
            
            # إضافة البيانات
            total_balance = 0
            for customer in customers:
                formatted_customer = list(customer)
                formatted_customer[2] = f"{formatted_customer[2]:.2f}"
                formatted_customer[4] = f"{formatted_customer[4]:.2f}" if formatted_customer[4] else "0.00"
                total_balance += customer[2]
                tree.insert('', 'end', values=formatted_customer)
            
            # الإجماليات
            total_frame = tk.Frame(report_window)
            total_frame.pack(fill='x', padx=20, pady=10)
            
            tk.Label(total_frame,
                    text=f"إجمالي أرصدة العملاء: {total_balance:.2f} ر.س",
                    font=('Arial', 14, 'bold'),
                    fg='green' if total_balance >= 0 else 'red').pack()
            
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")
    
    def show_report(self, report_name):
        """عرض التقرير المحدد"""
        messagebox.showinfo("التقرير", f"سيتم عرض تقرير: {report_name}")
        # يمكن تطوير كل تقرير على حدة هنا
    
    # دوال الإحصائيات للوحة التحكم
    def get_daily_sales(self):
        """الحصول على المبيعات اليومية"""
        try:
            today = date.today().strftime("%Y-%m-%d")
            self.cursor.execute("""
                SELECT SUM(total) FROM invoices 
                WHERE DATE(date) = ? AND invoice_type = 'بيع' AND status = 'مكتملة'
            """, (today,))
            result = self.cursor.fetchone()
            return f"{result[0]:.2f}" if result[0] else "0.00"
        except:
            return "0.00"
    
    def get_inventory_value(self):
        """الحصول على قيمة المخزون"""
        try:
            self.cursor.execute("SELECT SUM(purchase_price * current_stock) FROM items")
            result = self.cursor.fetchone()
            return f"{result[0]:.2f}" if result[0] else "0.00"
        except:
            return "0.00"
    
    def get_customers_count(self):
        """الحصول على عدد العملاء"""
        try:
            self.cursor.execute("SELECT COUNT(*) FROM customers")
            return self.cursor.fetchone()[0]
        except:
            return 0
    
    def get_suppliers_count(self):
        """الحصول على عدد الموردين"""
        try:
            self.cursor.execute("SELECT COUNT(*) FROM suppliers")
            return self.cursor.fetchone()[0]
        except:
            return 0
    
    def get_profits(self):
        """الحصول على الأرباح"""
        try:
            # حساب صافي الربح (مبيعات - مشتريات)
            self.cursor.execute("""
                SELECT 
                    (SELECT COALESCE(SUM(total), 0) FROM invoices WHERE invoice_type = 'بيع' AND status = 'مكتملة') -
                    (SELECT COALESCE(SUM(total), 0) FROM invoices WHERE invoice_type = 'شراء' AND status = 'مكتملة')
            """)
            result = self.cursor.fetchone()
            return f"{result[0]:.2f}" if result[0] else "0.00"
        except:
            return "0.00"
    
    def get_expenses(self):
        """الحصول على المصروفات"""
        try:
            self.cursor.execute("SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE type = 'مصروف'")
            return f"{self.cursor.fetchone()[0]:.2f}"
        except:
            return "0.00"
    
    def search_items(self, event=None):
        """بحث في الأصناف"""
        search_text = self.search_entry.get().strip()
        if not search_text:
            self.load_items()
            return
        
        try:
            # مسح البيانات الحالية
            for item in self.items_tree.get_children():
                self.items_tree.delete(item)
            
            # البحث في قاعدة البيانات
            self.cursor.execute("""
                SELECT id, code, name_ar, category, unit, 
                       purchase_price, sale_price, current_stock, min_stock,
                       (purchase_price * current_stock) as value
                FROM items 
                WHERE name_ar LIKE ? OR code LIKE ? OR category LIKE ?
                ORDER BY name_ar
            """, (f"%{search_text}%", f"%{search_text}%", f"%{search_text}%"))
            
            items = self.cursor.fetchall()
            for item in items:
                formatted_item = list(item)
                formatted_item[5] = f"{formatted_item[5]:.2f}"
                formatted_item[6] = f"{formatted_item[6]:.2f}"
                formatted_item[9] = f"{formatted_item[9]:.2f}"
                self.items_tree.insert('', 'end', values=formatted_item)
                
        except Exception as e:
            print(f"Error searching items: {e}")
    
    def on_item_select(self, event):
        """عند اختيار صنف"""
        selection = self.items_tree.selection()
        if not selection:
            return
        
        # يمكن إضافة تفاصيل الصنف هنا
        pass
    
    def load_settings(self):
        """تحميل إعدادات النظام"""
        self.company_name = "شركة الريم الشرقي للتجارة"
        self.company_address = "المملكة العربية السعودية - الرياض"
        self.company_phone = "٠٥٥٥٥٥٥٥٥"
        self.company_email = "info@alreem-al-sharqi.com"
        self.tax_rate = 0.15  # ضريبة 15%
    
    def __del__(self):
        """إغلاق قاعدة البيانات عند الخروج"""
        if hasattr(self, 'conn'):
            self.conn.close()

def main():
    root = tk.Tk()
    app = ProfessionalAccountingSystem(root)
    
    # إضافة قائمة ملف
    menu_bar = tk.Menu(root)
    root.config(menu=menu_bar)
    
    # قائمة ملف
    file_menu = tk.Menu(menu_bar, tearoff=0)
    menu_bar.add_cascade(label="ملف", menu=file_menu)
    file_menu.add_command(label="تسجيل خروج")
    file_menu.add_separator()
    file_menu.add_command(label="خروج", command=root.quit)
    
    # قائمة تقارير
    reports_menu = tk.Menu(menu_bar, tearoff=0)
    menu_bar.add_cascade(label="تقارير", menu=reports_menu)
    reports_menu.add_command(label="تقرير اليوم")
    reports_menu.add_command(label="تقرير الشهر")
    reports_menu.add_command(label="تقرير السنة")
    
    # قائمة مساعدة
    help_menu = tk.Menu(menu_bar, tearoff=0)
    menu_bar.add_cascade(label="مساعدة", menu=help_menu)
    help_menu.add_command(label="دليل المستخدم")
    help_menu.add_command(label="حول النظام")
    
    root.mainloop()

if __name__ == "__main__":
    main()