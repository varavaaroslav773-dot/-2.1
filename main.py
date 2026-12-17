import os
import csv
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime

import database


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")


def money(value):
    return f"{value:,.2f} ₽".replace(",", " ")


class BikeShopApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Мир велосипедов")
        self.root.geometry("1180x760")
        self.root.minsize(1000, 650)
        self.root.configure(bg="#FFFFFF")
        self.user = None
        self.cart = {}
        self.selected_product = None
        self.photo = None

        icon_path = os.path.join(ASSETS_DIR, "Мир велосипедов.ico")
        if os.path.exists(icon_path):
            try:
                self.root.iconbitmap(icon_path)
            except tk.TclError:
                pass

        self.build_header()
        self.build_tabs()
        self.refresh_catalog()
        self.refresh_orders()

    def build_header(self):
        header = tk.Frame(self.root, bg="#D2F6E7", height=90)
        header.pack(fill="x")
        header.pack_propagate(False)

        logo_path = os.path.join(ASSETS_DIR, "Мир велосипедов.png")
        if os.path.exists(logo_path):
            try:
                self.logo = tk.PhotoImage(file=logo_path).subsample(4, 4)
                logo = tk.Label(header, image=self.logo, bg="#D2F6E7")
                logo.pack(side="left", padx=15, pady=8)
            except tk.TclError:
                pass

        title = tk.Label(header, text="МИР ВЕЛОСИПЕДОВ", font=("Calibri", 22, "bold"),
                         bg="#D2F6E7", fg="#000000")
        title.pack(side="left", padx=10)

        self.user_label = tk.Label(header, text="Гость", font=("Calibri", 11),
                                   bg="#D2F6E7")
        self.user_label.pack(side="right", padx=15)

        self.login_button = tk.Button(header, text="Войти", command=self.login,
                                      bg="#70B2AF", relief="flat", padx=18, pady=7)
        self.login_button.pack(side="right", padx=8)

        self.logout_button = tk.Button(header, text="Выйти", command=self.logout,
                                       bg="#FFFFFF", relief="flat", padx=18, pady=7)
        self.logout_button.pack(side="right", padx=8)
        self.logout_button.pack_forget()

    def build_tabs(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background="#FFFFFF", borderwidth=0)
        style.configure("TNotebook.Tab", padding=(18, 9), font=("Calibri", 11))
        style.configure("Treeview", font=("Calibri", 10), rowheight=27)
        style.configure("Treeview.Heading", font=("Calibri", 10, "bold"))

        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=12)

        self.catalog_tab = tk.Frame(self.tabs, bg="#FFFFFF")
        self.cart_tab = tk.Frame(self.tabs, bg="#FFFFFF")
        self.orders_tab = tk.Frame(self.tabs, bg="#FFFFFF")
        self.analytics_tab = tk.Frame(self.tabs, bg="#FFFFFF")

        self.tabs.add(self.catalog_tab, text="Каталог")
        self.tabs.add(self.cart_tab, text="Корзина")
        self.tabs.add(self.orders_tab, text="Заказы")
        self.tabs.add(self.analytics_tab, text="Аналитика")

        self.build_catalog()
        self.build_cart()
        self.build_orders()
        self.build_analytics()

    def build_catalog(self):
        controls = tk.Frame(self.catalog_tab, bg="#FFFFFF")
        controls.pack(fill="x", pady=8)

        tk.Label(controls, text="Поиск:", bg="#FFFFFF").pack(side="left")
        self.search_var = tk.StringVar()
        search = ttk.Entry(controls, textvariable=self.search_var, width=28)
        search.pack(side="left", padx=6)
        self.search_var.trace_add("write", lambda *_: self.refresh_catalog())

        tk.Label(controls, text="Категория:", bg="#FFFFFF").pack(side="left", padx=(15, 3))
        self.category_var = tk.StringVar(value="Все категории")
        self.category_box = ttk.Combobox(controls, textvariable=self.category_var,
                                         state="readonly", width=25)
        self.category_box.pack(side="left")
        self.category_box.bind("<<ComboboxSelected>>", lambda _: self.refresh_catalog())

        tk.Label(controls, text="Цена:", bg="#FFFFFF").pack(side="left", padx=(15, 3))
        self.sort_var = tk.StringVar(value="По возрастанию")
        sort_box = ttk.Combobox(controls, textvariable=self.sort_var,
                                values=["По возрастанию", "По убыванию"],
                                state="readonly", width=18)
        sort_box.pack(side="left")
        sort_box.bind("<<ComboboxSelected>>", lambda _: self.refresh_catalog())

        body = tk.Frame(self.catalog_tab, bg="#FFFFFF")
        body.pack(fill="both", expand=True)

        left = tk.Frame(body, bg="#FFFFFF")
        left.pack(side="left", fill="both", expand=True)

        columns = ("title", "category", "manufacturer", "price", "stock")
        self.product_tree = ttk.Treeview(left, columns=columns, show="headings", height=18)
        headings = {
            "title": "Наименование", "category": "Категория",
            "manufacturer": "Производство", "price": "Цена от", "stock": "Остаток"
        }
        widths = {"title": 150, "category": 160, "manufacturer": 120, "price": 100, "stock": 80}
        for col in columns:
            self.product_tree.heading(col, text=headings[col])
            self.product_tree.column(col, width=widths[col], anchor="w")
        self.product_tree.pack(fill="both", expand=True)
        self.product_tree.tag_configure("low", background="#ff8080")
        self.product_tree.bind("<<TreeviewSelect>>", self.show_product)

        right = tk.Frame(body, bg="#FFFFFF", width=330, padx=15)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        self.image_label = tk.Label(right, bg="#FFFFFF", text="Изображение товара")
        self.image_label.pack(pady=5)
        self.detail_title = tk.Label(right, text="Выберите товар", font=("Calibri", 15, "bold"),
                                     bg="#FFFFFF", wraplength=290)
        self.detail_title.pack(anchor="w", pady=5)
        self.detail_text = tk.Label(right, text="", bg="#FFFFFF", justify="left",
                                    wraplength=290, anchor="w")
        self.detail_text.pack(fill="x", pady=5)

        tk.Label(right, text="Вариант исполнения:", bg="#FFFFFF").pack(anchor="w", pady=(10, 2))
        self.variant_var = tk.StringVar()
        self.variant_box = ttk.Combobox(right, textvariable=self.variant_var, state="readonly")
        self.variant_box.pack(fill="x")
        self.variant_box.bind("<<ComboboxSelected>>", self.update_variant_info)

        self.variant_info = tk.Label(right, text="", bg="#FFFFFF", justify="left")
        self.variant_info.pack(anchor="w", pady=8)

        tk.Label(right, text="Количество:", bg="#FFFFFF").pack(anchor="w")
        self.quantity_var = tk.StringVar(value="1")
        ttk.Entry(right, textvariable=self.quantity_var).pack(fill="x", pady=3)

        self.add_button = tk.Button(right, text="Добавить в корзину", command=self.add_to_cart,
                                    bg="#70B2AF", relief="flat", pady=9)
        self.add_button.pack(fill="x", pady=10)

    def build_cart(self):
        tk.Label(self.cart_tab, text="Корзина", font=("Calibri", 18, "bold"),
                 bg="#FFFFFF").pack(anchor="w", pady=10)
        columns = ("title", "variant", "quantity", "price", "total")
        self.cart_tree = ttk.Treeview(self.cart_tab, columns=columns, show="headings", height=15)
        titles = ["Товар", "Вариант", "Количество", "Цена", "Сумма"]
        for col, title in zip(columns, titles):
            self.cart_tree.heading(col, text=title)
            self.cart_tree.column(col, width=170)
        self.cart_tree.pack(fill="both", expand=True)
        buttons = tk.Frame(self.cart_tab, bg="#FFFFFF")
        buttons.pack(fill="x", pady=10)
        tk.Button(buttons, text="Удалить выбранное", command=self.remove_cart_item,
                  bg="#FFFFFF").pack(side="left", padx=5)
        tk.Button(buttons, text="Очистить корзину", command=self.clear_cart,
                  bg="#FFFFFF").pack(side="left", padx=5)
        self.cart_total_label = tk.Label(buttons, text="Итого: 0 ₽",
                                         font=("Calibri", 13, "bold"), bg="#FFFFFF")
        self.cart_total_label.pack(side="right", padx=15)
        self.checkout_button = tk.Button(self.cart_tab, text="Оформить заказ",
                                         command=self.checkout, bg="#70B2AF",
                                         relief="flat", padx=25, pady=10)
        self.checkout_button.pack(anchor="e", pady=5)

    def build_orders(self):
        tk.Label(self.orders_tab, text="Список заказов", font=("Calibri", 18, "bold"),
                 bg="#FFFFFF").pack(anchor="w", pady=10)
        columns = ("id", "date", "customer", "total")
        self.order_tree = ttk.Treeview(self.orders_tab, columns=columns, show="headings", height=11)
        for col, title, width in [
            ("id", "Номер", 90), ("date", "Дата", 140),
            ("customer", "Клиент", 300), ("total", "Сумма", 150)
        ]:
            self.order_tree.heading(col, text=title)
            self.order_tree.column(col, width=width)
        self.order_tree.pack(fill="x")
        self.order_tree.bind("<<TreeviewSelect>>", self.show_order_items)

        tk.Label(self.orders_tab, text="Состав выбранного заказа",
                 font=("Calibri", 13, "bold"), bg="#FFFFFF").pack(anchor="w", pady=(15, 5))
        item_columns = ("title", "manufacturer", "variant", "quantity", "price", "total")
        self.order_items_tree = ttk.Treeview(self.orders_tab, columns=item_columns,
                                             show="headings", height=7)
        item_titles = ["Товар", "Производство", "Вариант", "Кол-во", "Цена", "Сумма"]
        for col, title in zip(item_columns, item_titles):
            self.order_items_tree.heading(col, text=title)
            self.order_items_tree.column(col, width=150)
        self.order_items_tree.pack(fill="both", expand=True)

        actions = tk.Frame(self.orders_tab, bg="#FFFFFF")
        actions.pack(fill="x", pady=10)
        self.delete_order_button = tk.Button(actions, text="Удалить заказ",
                                             command=self.remove_order, bg="#FFFFFF")
        self.delete_order_button.pack(side="left", padx=4)
        self.date_button = tk.Button(actions, text="Изменить дату",
                                     command=self.change_order_date, bg="#FFFFFF")
        self.date_button.pack(side="left", padx=4)
        self.delete_line_button = tk.Button(actions, text="Удалить строку состава",
                                            command=self.remove_order_line, bg="#FFFFFF")
        self.delete_line_button.pack(side="left", padx=4)

    def build_analytics(self):
        tk.Label(self.analytics_tab, text="Аналитика сайта", font=("Calibri", 18, "bold"),
                 bg="#FFFFFF").pack(anchor="w", pady=10)
        tk.Label(self.analytics_tab,
                 text="Отчёт построен по отдельным историческим данным за январь–март 2026 года.",
                 bg="#FFFFFF").pack(anchor="w", pady=5)
        self.analytics_text = tk.Text(self.analytics_tab, height=20, font=("Calibri", 12),
                                      wrap="word", relief="flat")
        self.analytics_text.pack(fill="both", expand=True)
        self.load_analytics()

    def load_analytics(self):
        folder = os.path.join(BASE_DIR, "data", "analytics")
        try:
            def read(name):
                with open(os.path.join(folder, name), "r", encoding="utf-8-sig", newline="") as file:
                    return list(csv.DictReader(file))

            sessions = read("Sessions_analytics.csv")
            orders = read("Orders_analytics.csv")
            items = read("Order_items_analytics.csv")
            models = read("Models_analytics.csv")
            completed = [row for row in orders if row["status"] == "completed"]
            users_with_orders = {row["user_id"] for row in completed}
            users_all = {row["user_id"] for row in sessions}
            device_users = {}
            bought_by_device = {}
            session_devices = {row["session_id"]: row["device_type"] for row in sessions}
            for row in sessions:
                device_users.setdefault(row["device_type"], set()).add(row["user_id"])
            for order in completed:
                device = session_devices.get(order["session_id"], "Неизвестно")
                bought_by_device.setdefault(device, set()).add(order["user_id"])

            categories = {row["model_id"]: row["category"] for row in models}
            quantity_by_category = {}
            for item in items:
                order = next((o for o in completed if o["order_id"] == item["order_id"]), None)
                if order:
                    category = categories.get(item["model_id"], "Неизвестно")
                    quantity_by_category[category] = quantity_by_category.get(category, 0) + int(item["quantity"])

            def parse_date(value):
                return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)

            def quantile(values, q):
                values = sorted(values)
                if not values:
                    return 0
                position = (len(values) - 1) * q
                low = int(position)
                high = min(low + 1, len(values) - 1)
                return values[low] + (values[high] - values[low]) * (position - low)

            session_by_user = {}
            for session in sessions:
                session_by_user.setdefault(session["user_id"], []).append(session)
            orders_by_user = {}
            order_by_id = {order["order_id"]: order for order in orders}
            for order in completed:
                orders_by_user.setdefault(order["user_id"], []).append(order)

            first_purchase_hours = []
            for user_id, user_sessions in session_by_user.items():
                first_session = min(parse_date(row["session_start"]).date() for row in user_sessions)
                user_orders = orders_by_user.get(user_id, [])
                if user_orders:
                    first_order = min(parse_date(row["order_date"]).date() for row in user_orders)
                    days = (first_order - first_session).days
                    if 0 <= days <= 7:
                        first_purchase_hours.append(days * 24)

            january_users = {}
            february_users = set()
            for user_id, user_sessions in session_by_user.items():
                first = min(user_sessions, key=lambda row: parse_date(row["session_start"]))
                first_date = parse_date(first["session_start"])
                if first_date.year == 2026 and first_date.month == 1:
                    january_users.setdefault(first["traffic_source"], set()).add(user_id)
                if any(parse_date(row["session_start"]).year == 2026 and
                       parse_date(row["session_start"]).month == 2 for row in user_sessions):
                    february_users.add(user_id)

            order_totals = {}
            for item in items:
                order = order_by_id.get(item["order_id"])
                if order:
                    discount = int(order["discount_percent"])
                    amount = int(item["quantity"]) * float(item["unit_price"]) * (1 - discount / 100)
                    order_totals[order["order_id"]] = order_totals.get(order["order_id"], 0) + amount

            totals = list(order_totals.values())
            q1 = quantile(totals, 0.25)
            q3 = quantile(totals, 0.75)
            iqr = q3 - q1
            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr
            outliers = [value for value in totals if value < lower or value > upper]

            correlation_pairs = []
            for item in items:
                order = order_by_id.get(item["order_id"])
                if order:
                    correlation_pairs.append((int(order["discount_percent"]), int(item["quantity"])))
            correlation = "недостаточно данных"
            if len(correlation_pairs) > 1:
                xs = [pair[0] for pair in correlation_pairs]
                ys = [pair[1] for pair in correlation_pairs]
                mean_x = sum(xs) / len(xs)
                mean_y = sum(ys) / len(ys)
                numerator = sum((x - mean_x) * (y - mean_y) for x, y in correlation_pairs)
                denominator = (sum((x - mean_x) ** 2 for x in xs) *
                               sum((y - mean_y) ** 2 for y in ys)) ** 0.5
                if denominator:
                    correlation = f"{numerator / denominator:.3f}"

            lines = [
                f"Количество сессий: {len(sessions)}",
                f"Всего заказов в аналитике: {len(orders)}",
                f"Завершённых заказов: {len(completed)}",
                f"Отменённых заказов: {len(orders) - len(completed)}",
                f"Уникальных посетителей: {len(users_all)}",
                "",
                "Конверсия по устройствам:"
            ]
            for device, visitors in sorted(device_users.items()):
                buyers = bought_by_device.get(device, set())
                rate = len(buyers) / len(visitors) * 100 if visitors else 0
                lines.append(f"{device}: {len(buyers)} из {len(visitors)} — {rate:.1f}%")
            lines.extend(["", "Количество проданных единиц по категориям:"])
            for category, quantity in sorted(quantity_by_category.items(),
                                             key=lambda pair: pair[1], reverse=True):
                lines.append(f"{category}: {quantity} шт.")
            average_hours = sum(first_purchase_hours) / len(first_purchase_hours) if first_purchase_hours else 0
            lines.extend([
                "",
                "Время до первой покупки:",
                f"Пользователей с покупкой в течение 7 суток: {len(first_purchase_hours)}",
                f"Среднее время: {average_hours:.1f} часов",
                "",
                "Удержание январской когорты в феврале по каналу первой сессии:"
            ])
            for channel, cohort in sorted(january_users.items()):
                returned = len(cohort & february_users)
                retention = returned / len(cohort) * 100 if cohort else 0
                lines.append(f"{channel}: {returned} из {len(cohort)} — {retention:.1f}%")
            lines.extend([
                "",
                "Выбросы стоимости завершённых заказов:",
                f"Q1: {money(q1)}; Q3: {money(q3)}",
                f"Границы: {money(lower)} — {money(upper)}",
                f"Количество выбросов: {len(outliers)}",
                "",
                f"Корреляция скидки и количества в строке заказа: {correlation}"
            ])
            self.analytics_text.insert("1.0", "\n".join(lines))
            self.analytics_text.configure(state="disabled")
        except Exception as error:
            self.analytics_text.insert("1.0", f"Не удалось загрузить аналитику: {error}")

    def refresh_catalog(self):
        if not hasattr(self, "product_tree"):
            return
        categories = ["Все категории"] + database.get_categories()
        self.category_box["values"] = categories
        if self.category_var.get() not in categories:
            self.category_var.set("Все категории")
        rows = database.get_products(self.search_var.get(), self.category_var.get(),
                                     self.sort_var.get())
        self.product_tree.delete(*self.product_tree.get_children())
        for row in rows:
            tag = "low" if row["total_stock"] <= 3 else ""
            self.product_tree.insert("", "end", iid=str(row["id"]), values=(
                row["title"], row["category"], row["manufacturer"],
                money(row["base_price"]), f'{row["total_stock"]} шт.'
            ), tags=(tag,))

    def show_product(self, _=None):
        selected = self.product_tree.selection()
        if not selected:
            return
        product_id = int(selected[0])
        rows = database.get_products()
        product = next((row for row in rows if row["id"] == product_id), None)
        if product is None:
            return
        self.selected_product = product
        self.detail_title.config(text=product["title"])
        self.detail_text.config(text=(
            f'Категория: {product["category"]}\n'
            f'Подкатегория: {product["subcategory"]}\n'
            f'Производство: {product["manufacturer"]}\n'
            f'Описание: {product["description"]}\n'
            f'Состав: {product["composition"]}\n'
            f'Цена от: {money(product["base_price"])}'
        ))
        image_name = product["image"] or "picture.png"
        image_path = os.path.join(ASSETS_DIR, "Images", image_name)
        if not os.path.exists(image_path):
            image_path = os.path.join(ASSETS_DIR, "picture.png")
        try:
            self.photo = tk.PhotoImage(file=image_path).subsample(4, 4)
            self.image_label.config(image=self.photo, text="")
        except tk.TclError:
            self.photo = None
            self.image_label.config(image="", text="Нет изображения")

        variants = database.get_variants(product_id)
        self.current_variants = variants
        self.variant_box["values"] = [row["variant"] for row in variants]
        if variants:
            self.variant_box.current(0)
            self.update_variant_info()
        else:
            self.variant_var.set("")
            self.variant_info.config(text="Нет доступных вариантов")

    def update_variant_info(self, _=None):
        if not hasattr(self, "current_variants"):
            return
        variant = next((row for row in self.current_variants
                        if row["variant"] == self.variant_var.get()), None)
        if variant:
            status = "Недоступно для заказа" if variant["quantity"] <= 0 else f'{variant["quantity"]} шт. доступно'
            self.variant_info.config(text=f'Цена: {money(variant["price"])}\nОстаток: {status}')
            self.selected_variant = variant
        else:
            self.selected_variant = None

    def add_to_cart(self):
        if not self.user:
            messagebox.showwarning("Вход необходим", "Войдите в систему, чтобы добавлять товары в корзину.")
            return
        if not self.selected_product or not getattr(self, "selected_variant", None):
            messagebox.showwarning("Товар не выбран", "Выберите товар и вариант исполнения.")
            return
        try:
            quantity = int(self.quantity_var.get())
        except ValueError:
            messagebox.showerror("Ошибка", "Количество должно быть целым числом.")
            return
        variant = self.selected_variant
        if quantity <= 0:
            messagebox.showerror("Ошибка", "Количество должно быть больше нуля.")
            return
        current = self.cart.get(variant["id"], {}).get("quantity", 0)
        if current + quantity > variant["quantity"]:
            messagebox.showerror("Недостаточно товара", "Нельзя заказать больше доступного остатка.")
            return
        self.cart[variant["id"]] = {
            "stock_id": variant["id"],
            "quantity": current + quantity,
            "title": self.selected_product["title"],
            "variant": variant["variant"],
            "price": variant["price"]
        }
        self.refresh_cart()
        messagebox.showinfo("Корзина", "Товар добавлен в корзину.")

    def refresh_cart(self):
        self.cart_tree.delete(*self.cart_tree.get_children())
        total = 0
        for key, item in self.cart.items():
            line_total = item["quantity"] * item["price"]
            total += line_total
            self.cart_tree.insert("", "end", iid=str(key), values=(
                item["title"], item["variant"], item["quantity"],
                money(item["price"]), money(line_total)
            ))
        self.cart_total_label.config(text=f"Итого: {money(total)}")

    def remove_cart_item(self):
        selected = self.cart_tree.selection()
        if selected:
            self.cart.pop(int(selected[0]), None)
            self.refresh_cart()

    def clear_cart(self):
        self.cart.clear()
        self.refresh_cart()

    def checkout(self):
        if not self.user:
            messagebox.showwarning("Вход необходим", "Сначала войдите в систему.")
            return
        if not self.cart:
            messagebox.showwarning("Корзина пуста", "Добавьте товары перед оформлением заказа.")
            return
        target_user_id = self.user["id"]
        if self.user["role"] in ("Менеджер", "Администратор"):
            client_login = simpledialog.askstring(
                "Клиент заказа",
                "Введите логин клиента (например, client01).\nОставьте поле пустым, чтобы оформить заказ на себя:"
            )
            if client_login:
                client = database.get_user(client_login.strip())
                if not client or client["role"] != "Авторизованный пользователь":
                    messagebox.showerror("Ошибка", "Клиент с таким логином не найден.")
                    return
                target_user_id = client["id"]
        if messagebox.askyesno("Подтверждение", "Оформить заказ?"):
            try:
                order_id = database.create_order(target_user_id, self.cart)
                self.cart.clear()
                self.refresh_cart()
                self.refresh_catalog()
                self.refresh_orders()
                messagebox.showinfo("Заказ оформлен", f"Ваш заказ №{order_id} сохранён.")
            except Exception as error:
                messagebox.showerror("Ошибка оформления", str(error))

    def refresh_orders(self):
        if not hasattr(self, "order_tree"):
            return
        self.order_tree.delete(*self.order_tree.get_children())
        if self.user:
            show_all = self.user["role"] in ("Менеджер", "Администратор")
            orders = database.get_orders(self.user, show_all)
        else:
            orders = []
        for order in orders:
            date = datetime.strptime(order["order_date"], "%Y-%m-%d").strftime("%d.%m.%Y")
            self.order_tree.insert("", "end", iid=str(order["id"]), values=(
                order["id"], date, order["customer"], money(order["total"])
            ))
        self.order_items_tree.delete(*self.order_items_tree.get_children())
        self.update_role_controls()

    def show_order_items(self, _=None):
        selected = self.order_tree.selection()
        self.order_items_tree.delete(*self.order_items_tree.get_children())
        if not selected:
            return
        for item in database.get_order_items(int(selected[0])):
            self.order_items_tree.insert("", "end", iid=str(item["id"]), values=(
                item["title"], item["manufacturer"], item["variant"],
                item["quantity"], money(item["price"]), money(item["total"])
            ))

    def update_role_controls(self):
        role = self.user["role"] if self.user else ""
        manager = role in ("Менеджер", "Администратор")
        admin = role == "Администратор"
        state = "normal" if manager else "disabled"
        self.delete_order_button.config(state=state)
        self.date_button.config(state="normal" if admin else "disabled")
        self.delete_line_button.config(state="normal" if admin else "disabled")

    def remove_order(self):
        selected = self.order_tree.selection()
        if not selected:
            return
        if messagebox.askyesno("Удаление заказа", "Удалить выбранный заказ и вернуть товары на склад?"):
            database.delete_order(int(selected[0]))
            self.refresh_orders()
            self.refresh_catalog()
            messagebox.showinfo("Готово", "Заказ удалён.")

    def change_order_date(self):
        selected = self.order_tree.selection()
        if not selected:
            return
        value = simpledialog.askstring("Изменение даты", "Введите новую дату (ДД.ММ.ГГГГ):")
        if not value:
            return
        try:
            database.update_order_date(int(selected[0]), value)
            self.refresh_orders()
        except ValueError:
            messagebox.showerror("Неверная дата", "Введите дату в формате ДД.ММ.ГГГГ.")

    def remove_order_line(self):
        selected_order = self.order_tree.selection()
        selected_item = self.order_items_tree.selection()
        if not selected_order or not selected_item:
            return
        if messagebox.askyesno("Удаление строки", "Удалить выбранную позицию из заказа?"):
            database.delete_order_item(int(selected_item[0]))
            self.refresh_orders()
            self.refresh_catalog()

    def login(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Вход в систему")
        dialog.geometry("350x190")
        dialog.resizable(False, False)
        dialog.configure(bg="#FFFFFF")
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text="Введите логин", font=("Calibri", 14, "bold"),
                 bg="#FFFFFF").pack(pady=(18, 8))
        login_var = tk.StringVar()
        entry = ttk.Entry(dialog, textvariable=login_var, width=28)
        entry.pack()
        entry.focus_set()

        def submit():
            user = database.get_user(login_var.get().strip())
            if not user:
                messagebox.showerror("Ошибка входа", "Пользователь с таким логином не найден.")
                return
            self.user = user
            full_name = f'{user["surname"]} {user["name"]} {user["patronymic"]}'
            self.user_label.config(text=f'{full_name} — {user["role"]}')
            self.login_button.pack_forget()
            self.logout_button.pack(side="right", padx=8)
            self.refresh_orders()
            dialog.destroy()

        tk.Button(dialog, text="Войти", command=submit, bg="#70B2AF",
                  relief="flat", padx=25, pady=7).pack(pady=15)
        entry.bind("<Return>", lambda _: submit())

    def logout(self):
        self.user = None
        self.user_label.config(text="Гость")
        self.logout_button.pack_forget()
        self.login_button.pack(side="right", padx=8)
        self.cart.clear()
        self.refresh_cart()
        self.refresh_orders()


if __name__ == "__main__":
    database.initialize()
    window = tk.Tk()
    app = BikeShopApp(window)
    window.mainloop()
