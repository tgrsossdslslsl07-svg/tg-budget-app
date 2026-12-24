import flet as ft
import uuid
import json
import os
from datetime import datetime

# Словарь курсов валют относительно BYN
RATES_TO_BYN = {
    "BYN": 1.0,
    "USD": 3.2,
    "EUR": 3.5,
    "RUB": 0.035,
}
CURRENCIES = ["BYN", "USD", "EUR", "RUB"]

STORAGE_KEY_BUDGETS = "tg_budget_planner_categories_v1"
STORAGE_KEY_EXPENSES = "tg_budget_planner_expenses_v1"

def convert_currency(amount: float, from_curr: str, to_curr: str) -> float:
    if from_curr == to_curr:
        return amount
    amount_in_byn = amount * RATES_TO_BYN.get(from_curr, 1.0)
    return amount_in_byn / RATES_TO_BYN.get(to_curr, 1.0)

async def main(page: ft.Page):
    # Настройка адаптации под мобильный экран Telegram Mini App
    page.title = "Планировщик бюджета"
    page.theme_mode = ft.ThemeMode.SYSTEM
    page.padding = 0
    page.spacing = 0

    budgets = []
    expenses = []

    # Безопасная загрузка данных из локального хранилища клиента
    async def load_data():
        nonlocal budgets, expenses
        try:
            if hasattr(page, "shared_preferences") and page.shared_preferences:
                raw_b = await page.shared_preferences.get(STORAGE_KEY_BUDGETS)
                raw_e = await page.shared_preferences.get(STORAGE_KEY_EXPENSES)
                budgets = json.loads(raw_b) if isinstance(raw_b, str) else (raw_b or [])
                expenses = json.loads(raw_e) if isinstance(raw_e, str) else (raw_e or [])
            elif hasattr(page, "client_storage") and page.client_storage:
                raw_b = page.client_storage.get(STORAGE_KEY_BUDGETS)
                raw_e = page.client_storage.get(STORAGE_KEY_EXPENSES)
                budgets = raw_b if isinstance(raw_b, list) else []
                expenses = raw_e if isinstance(raw_e, list) else []
        except Exception:
            budgets = []
            expenses = []

    async def save_budgets():
        try:
            if hasattr(page, "shared_preferences") and page.shared_preferences:
                await page.shared_preferences.set(STORAGE_KEY_BUDGETS, json.dumps(budgets))
            elif hasattr(page, "client_storage") and page.client_storage:
                page.client_storage.set(STORAGE_KEY_BUDGETS, budgets)
        except Exception:
            pass

    async def save_expenses():
        try:
            if hasattr(page, "shared_preferences") and page.shared_preferences:
                await page.shared_preferences.set(STORAGE_KEY_EXPENSES, json.dumps(expenses))
            elif hasattr(page, "client_storage") and page.client_storage:
                page.client_storage.set(STORAGE_KEY_EXPENSES, expenses)
        except Exception:
            pass

    def show_snack(message: str, is_error: bool = False):
        snack = ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE, weight=ft.FontWeight.W_500),
            bgcolor=ft.Colors.RED_700 if is_error else ft.Colors.GREEN_700,
            duration=2500,
        )
        page.overlay.append(snack)
        snack.open = True
        page.update()

    await load_data()

    # =========================================================================
    # ВКЛАДКА 1: ЗАТРАТЫ (Быстрый ввод)
    # =========================================================================
    expense_category_dd = ft.Dropdown(
        label="Категория бюджета",
        border_radius=12,
        expand=True,
    )

    expense_amount_tf = ft.TextField(
        label="Сумма",
        hint_text="0.00",
        keyboard_type=ft.KeyboardType.NUMBER,
        border_radius=12,
        expand=2,
    )

    expense_currency_dd = ft.Dropdown(
        label="Валюта",
        options=[ft.dropdown.Option(c) for c in CURRENCIES],
        value="BYN",
        border_radius=12,
        expand=1,
    )

    expense_comment_tf = ft.TextField(
        label="Куда ушли деньги",
        hint_text="Например: Евроопт, кофе, такси...",
        border_radius=12,
    )

    no_categories_banner = ft.Container(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.INFO_OUTLINE, color=ft.Colors.AMBER_700),
                ft.Text(
                    "Категорий пока нет. Перейдите во вкладку «Бюджеты» и создайте первую категорию.",
                    expand=True,
                    size=13,
                    color=ft.Colors.BLACK,
                ),
            ],
            spacing=10,
        ),
        padding=12,
        border_radius=12,
        bgcolor=ft.Colors.AMBER_100,
        visible=False,
    )

    def on_expense_category_change(e):
        selected_id = expense_category_dd.value
        for b in budgets:
            if b["id"] == selected_id:
                expense_currency_dd.value = b["currency"]
                page.update()
                break

    expense_category_dd.on_change = on_expense_category_change

    async def add_expense_click(e):
        if not budgets:
            show_snack("Сначала создайте категорию во вкладке «Бюджеты»", is_error=True)
            return

        cat_id = expense_category_dd.value
        if not cat_id:
            show_snack("Выберите категорию", is_error=True)
            return

        raw_amount = (expense_amount_tf.value or "").replace(",", ".").strip()
        try:
            amount = float(raw_amount)
            if amount <= 0:
                raise ValueError
        except ValueError:
            show_snack("Введите корректную сумму больше нуля", is_error=True)
            return

        currency = expense_currency_dd.value or "BYN"
        comment = (expense_comment_tf.value or "").strip() or "Без комментария"

        new_expense = {
            "id": str(uuid.uuid4()),
            "category_id": cat_id,
            "amount": round(amount, 2),
            "currency": currency,
            "comment": comment,
            "timestamp": datetime.now().strftime("%d.%m.%Y %H:%M"),
        }

        expenses.insert(0, new_expense)
        await save_expenses()

        expense_amount_tf.value = ""
        expense_comment_tf.value = ""
        show_snack(f"Списано {amount:.2f} {currency}")
        page.update()

    add_expense_btn = ft.Button(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.REMOVE_CIRCLE_OUTLINE),
                ft.Text("Списать", size=16, weight=ft.FontWeight.W_600),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=12),
            padding=ft.Padding.symmetric(vertical=16),
        ),
        width=float("inf"),
        on_click=add_expense_click,
    )

    def build_expenses_tab():
        if not budgets:
            no_categories_banner.visible = True
            expense_category_dd.options = []
            expense_category_dd.value = None
            expense_category_dd.disabled = True
            expense_amount_tf.disabled = True
            expense_currency_dd.disabled = True
            expense_comment_tf.disabled = True
            add_expense_btn.disabled = True
        else:
            no_categories_banner.visible = False
            expense_category_dd.disabled = False
            expense_amount_tf.disabled = False
            expense_currency_dd.disabled = False
            expense_comment_tf.disabled = False
            add_expense_btn.disabled = False

            expense_category_dd.options = [
                ft.dropdown.Option(key=b["id"], text=f"{b['name']} ({b['currency']})")
                for b in budgets
            ]
            valid_ids = {b["id"] for b in budgets}
            if expense_category_dd.value not in valid_ids:
                expense_category_dd.value = budgets[0]["id"]
                expense_currency_dd.value = budgets[0]["currency"]

        return ft.Container(
            padding=16,
            expand=True,
            content=ft.Column(
                [
                    ft.Text("Новая трата", size=22, weight=ft.FontWeight.BOLD),
                    no_categories_banner,
                    expense_category_dd,
                    ft.Row([expense_amount_tf, expense_currency_dd], spacing=10),
                    expense_comment_tf,
                    ft.Container(height=6),
                    add_expense_btn,
                ],
                spacing=14,
                scroll=ft.ScrollMode.AUTO,
            ),
        )

    # =========================================================================
    # ВКЛАДКА 2: БЮДЖЕТЫ (Категории и прогресс)
    # =========================================================================
    new_cat_name_tf = ft.TextField(
        label="Название категории",
        hint_text="Например: Еда, Транспорт",
        border_radius=12,
    )
    new_cat_limit_tf = ft.TextField(
        label="Лимит",
        hint_text="1500",
        keyboard_type=ft.KeyboardType.NUMBER,
        border_radius=12,
        expand=2,
    )
    new_cat_curr_dd = ft.Dropdown(
        label="Валюта",
        options=[ft.dropdown.Option(c) for c in CURRENCIES],
        value="BYN",
        border_radius=12,
        expand=1,
    )

    budgets_list_col = ft.Column(spacing=12)

    async def create_budget_click(e):
        name = (new_cat_name_tf.value or "").strip()
        if not name:
            show_snack("Введите название категории", is_error=True)
            return

        raw_limit = (new_cat_limit_tf.value or "").replace(",", ".").strip()
        try:
            limit_val = float(raw_limit)
            if limit_val <= 0:
                raise ValueError
        except ValueError:
            show_snack("Введите корректный лимит больше нуля", is_error=True)
            return

        curr = new_cat_curr_dd.value or "BYN"

        budgets.append(
            {
                "id": str(uuid.uuid4()),
                "name": name,
                "limit": round(limit_val, 2),
                "currency": curr,
            }
        )
        await save_budgets()

        new_cat_name_tf.value = ""
        new_cat_limit_tf.value = ""
        show_snack(f"Категория «{name}» создана")
        refresh_budgets_list()
        page.update()

    async def delete_budget(cat_id: str):
        nonlocal budgets, expenses
        budgets = [b for b in budgets if b["id"] != cat_id]
        expenses = [ex for ex in expenses if ex["category_id"] != cat_id]
        await save_budgets()
        await save_expenses()
        show_snack("Категория удалена")
        refresh_budgets_list()
        page.update()

    def refresh_budgets_list():
        budgets_list_col.controls.clear()
        if not budgets:
            budgets_list_col.controls.append(
                ft.Text(
                    "У вас пока нет созданных бюджетов.",
                    color=ft.Colors.GREY_500,
                    italic=True,
                )
            )
            return

        for b in budgets:
            cat_id = b["id"]
            cat_curr = b["currency"]
            limit_val = float(b["limit"])

            spent_val = 0.0
            for ex in expenses:
                if ex["category_id"] == cat_id:
                    spent_val += convert_currency(
                        float(ex["amount"]), ex["currency"], cat_curr
                    )

            remaining = limit_val - spent_val
            ratio = spent_val / limit_val if limit_val > 0 else 1.0
            progress_val = min(max(ratio, 0.0), 1.0)
            is_over = remaining < 0

            async def on_del(e, cid=cat_id):
                await delete_budget(cid)

            card = ft.Card(
                elevation=2,
                content=ft.Container(
                    padding=14,
                    content=ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.Text(
                                        b["name"],
                                        size=17,
                                        weight=ft.FontWeight.BOLD,
                                        expand=True,
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.DELETE_OUTLINE,
                                        icon_color=ft.Colors.RED_400,
                                        tooltip="Удалить категорию",
                                        on_click=on_del,
                                    ),
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            ),
                            ft.Row(
                                [
                                    ft.Text(
                                        f"Лимит: {limit_val:.2f} {cat_curr}",
                                        size=13,
                                    ),
                                    ft.Text(
                                        f"Потрачено: {spent_val:.2f} {cat_curr}",
                                        size=13,
                                    ),
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            ),
                            ft.ProgressBar(
                                value=progress_val,
                                color=ft.Colors.RED_600 if is_over else ft.Colors.BLUE_600,
                                bgcolor=ft.Colors.GREY_300,
                                height=8,
                                border_radius=4,
                            ),
                            ft.Text(
                                f"Остаток: {remaining:.2f} {cat_curr}",
                                size=14,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.RED_600 if is_over else ft.Colors.GREEN_600,
                            ),
                        ],
                        spacing=8,
                    ),
                ),
            )
            budgets_list_col.controls.append(card)

    def build_budgets_tab():
        refresh_budgets_list()
        return ft.Container(
            padding=16,
            expand=True,
            content=ft.Column(
                [
                    ft.Text("Создать бюджет", size=20, weight=ft.FontWeight.BOLD),
                    new_cat_name_tf,
                    ft.Row([new_cat_limit_tf, new_cat_curr_dd], spacing=10),
                    ft.Button(
                        content=ft.Row(
                            [
                                ft.Icon(ft.Icons.ADD),
                                ft.Text("Создать", size=16, weight=ft.FontWeight.W_600),
                            ],
                            alignment=ft.MainAxisAlignment.CENTER,
                        ),
                        style=ft.ButtonStyle(
                            shape=ft.RoundedRectangleBorder(radius=12),
                            padding=ft.Padding.symmetric(vertical=14),
                        ),
                        width=float("inf"),
                        on_click=create_budget_click,
                    ),
                    ft.Divider(height=20),
                    ft.Text("Мои категории", size=20, weight=ft.FontWeight.BOLD),
                    budgets_list_col,
                ],
                spacing=12,
                scroll=ft.ScrollMode.AUTO,
            ),
        )

    # =========================================================================
    # ВКЛАДКА 3: ИСТОРИЯ ОПЕРАЦИЙ
    # =========================================================================
    history_filter_dd = ft.Dropdown(
        label="Фильтр по категории",
        border_radius=12,
        value="ALL",
    )
    history_list_col = ft.Column(spacing=10)

    async def delete_expense(exp_id: str):
        nonlocal expenses
        expenses = [ex for ex in expenses if ex["id"] != exp_id]
        await save_expenses()
        show_snack("Запись удалена")
        refresh_history_list()
        page.update()

    def refresh_history_list():
        history_list_col.controls.clear()
        cat_map = {b["id"]: b["name"] for b in budgets}

        selected_filter = history_filter_dd.value or "ALL"
        filtered = [
            ex
            for ex in expenses
            if selected_filter == "ALL" or ex["category_id"] == selected_filter
        ]

        if not filtered:
            history_list_col.controls.append(
                ft.Text(
                    "Операций пока нет.",
                    color=ft.Colors.GREY_500,
                    italic=True,
                )
            )
            return

        for ex in filtered:
            exp_id = ex["id"]
            cat_name = cat_map.get(ex["category_id"], "Удаленная категория")
            amount_str = f"-{float(ex['amount']):.2f} {ex['currency']}"

            async def on_del_exp(e, eid=exp_id):
                await delete_expense(eid)

            item = ft.Card(
                elevation=1,
                content=ft.Container(
                    padding=12,
                    content=ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text(
                                        cat_name,
                                        size=15,
                                        weight=ft.FontWeight.BOLD,
                                    ),
                                    ft.Text(
                                        ex["comment"],
                                        size=13,
                                    ),
                                    ft.Text(
                                        ex["timestamp"],
                                        size=11,
                                        color=ft.Colors.GREY_500,
                                    ),
                                ],
                                spacing=2,
                                expand=True,
                            ),
                            ft.Text(
                                amount_str,
                                size=15,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.RED_500,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE,
                                icon_color=ft.Colors.GREY_500,
                                tooltip="Удалить запись",
                                on_click=on_del_exp,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                ),
            )
            history_list_col.controls.append(item)

    def on_history_filter_change(e):
        refresh_history_list()
        page.update()

    history_filter_dd.on_change = on_history_filter_change

    def build_history_tab():
        options = [ft.dropdown.Option(key="ALL", text="Все категории")]
        for b in budgets:
            options.append(ft.dropdown.Option(key=b["id"], text=b["name"]))
        history_filter_dd.options = options

        valid_keys = {opt.key for opt in options}
        if history_filter_dd.value not in valid_keys:
            history_filter_dd.value = "ALL"

        refresh_history_list()
        return ft.Container(
            padding=16,
            expand=True,
            content=ft.Column(
                [
                    ft.Text("История трат", size=22, weight=ft.FontWeight.BOLD),
                    history_filter_dd,
                    history_list_col,
                ],
                spacing=12,
                scroll=ft.ScrollMode.AUTO,
            ),
        )

    # =========================================================================
    # НИЖНЯЯ ПАНЕЛЬ НАВИГАЦИИ
    # =========================================================================
    body_container = ft.Container(expand=True)

    def update_view(index: int):
        if index == 0:
            body_container.content = build_expenses_tab()
        elif index == 1:
            body_container.content = build_budgets_tab()
        elif index == 2:
            body_container.content = build_history_tab()
        page.update()

    def on_nav_change(e):
        update_view(e.control.selected_index)

    page.navigation_bar = ft.NavigationBar(
        selected_index=0,
        on_change=on_nav_change,
        destinations=[
            ft.NavigationBarDestination(
                icon=ft.Icons.PAYMENTS_OUTLINED,
                selected_icon=ft.Icons.PAYMENTS,
                label="Затраты",
            ),
            ft.NavigationBarDestination(
                icon=ft.Icons.ACCOUNT_BALANCE_WALLET_OUTLINED,
                selected_icon=ft.Icons.ACCOUNT_BALANCE_WALLET,
                label="Бюджеты",
            ),
            ft.NavigationBarDestination(
                icon=ft.Icons.HISTORY_OUTLINED,
                selected_icon=ft.Icons.HISTORY,
                label="История",
            ),
        ],
    )

    page.add(body_container)
    update_view(0)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8550))
    ft.run(main, view=None, host="0.0.0.0", port=port)
