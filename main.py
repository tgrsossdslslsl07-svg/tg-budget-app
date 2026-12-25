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
STORAGE_KEY_SAVINGS = "tg_budget_planner_savings_v1"


def convert_currency(amount: float, from_curr: str, to_curr: str) -> float:
    if from_curr == to_curr:
        return amount
    amount_in_byn = amount * RATES_TO_BYN.get(from_curr, 1.0)
    return amount_in_byn / RATES_TO_BYN.get(to_curr, 1.0)


async def main(page: ft.Page):
    page.title = "Планировщик бюджета"
    page.theme_mode = ft.ThemeMode.SYSTEM
    page.theme = ft.Theme(
        color_scheme_seed=ft.Colors.DEEP_PURPLE,
        use_material3=True,
    )
    page.padding = 0
    page.spacing = 0

    budgets = []
    expenses = []
    savings = []

    async def load_data():
        nonlocal budgets, expenses, savings
        try:
            if hasattr(page, "shared_preferences") and page.shared_preferences:
                raw_b = await page.shared_preferences.get(STORAGE_KEY_BUDGETS)
                raw_e = await page.shared_preferences.get(STORAGE_KEY_EXPENSES)
                raw_s = await page.shared_preferences.get(STORAGE_KEY_SAVINGS)
                budgets = json.loads(raw_b) if isinstance(raw_b, str) else (raw_b or [])
                expenses = json.loads(raw_e) if isinstance(raw_e, str) else (raw_e or [])
                savings = json.loads(raw_s) if isinstance(raw_s, str) else (raw_s or [])
            elif hasattr(page, "client_storage") and page.client_storage:
                raw_b = page.client_storage.get(STORAGE_KEY_BUDGETS)
                raw_e = page.client_storage.get(STORAGE_KEY_EXPENSES)
                raw_s = page.client_storage.get(STORAGE_KEY_SAVINGS)
                budgets = raw_b if isinstance(raw_b, list) else []
                expenses = raw_e if isinstance(raw_e, list) else []
                savings = raw_s if isinstance(raw_s, list) else []
        except Exception:
            budgets, expenses, savings = [], [], []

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

    async def save_savings():
        try:
            if hasattr(page, "shared_preferences") and page.shared_preferences:
                await page.shared_preferences.set(STORAGE_KEY_SAVINGS, json.dumps(savings))
            elif hasattr(page, "client_storage") and page.client_storage:
                page.client_storage.set(STORAGE_KEY_SAVINGS, savings)
        except Exception:
            pass

    def show_snack(message: str, is_error: bool = False):
        snack = ft.SnackBar(
            content=ft.Row(
                [
                    ft.Icon(
                        ft.Icons.ERROR_OUTLINE if is_error else ft.Icons.CHECK_CIRCLE,
                        color=ft.Colors.WHITE,
                        size=20,
                    ),
                    ft.Text(message, color=ft.Colors.WHITE, weight=ft.FontWeight.W_600, expand=True),
                ],
                spacing=10,
            ),
            bgcolor=ft.Colors.PINK_700 if is_error else ft.Colors.EMERALD_600 if hasattr(ft.Colors, "EMERALD_600") else ft.Colors.TEAL_600,
            behavior=ft.SnackBarBehavior.FLOATING,
            shape=ft.RoundedRectangleBorder(radius=14),
            duration=2400,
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
        leading_icon=ft.Icons.CATEGORY_ROUNDED,
        border_radius=14,
        expand=True,
    )

    expense_amount_tf = ft.TextField(
        label="Сумма",
        hint_text="0.00",
        prefix_icon=ft.Icons.PAYMENTS_ROUNDED,
        keyboard_type=ft.KeyboardType.NUMBER,
        border_radius=14,
        expand=2,
    )

    expense_currency_dd = ft.Dropdown(
        label="Валюта",
        options=[ft.dropdown.Option(c) for c in CURRENCIES],
        value="BYN",
        border_radius=14,
        expand=1,
    )

    expense_comment_tf = ft.TextField(
        label="Куда ушли деньги",
        hint_text="Например: Евроопт, кофе, такси...",
        prefix_icon=ft.Icons.EDIT_NOTE_ROUNDED,
        border_radius=14,
    )

    no_categories_banner = ft.Container(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.LIGHTBULB_OUTLINE, color=ft.Colors.AMBER_900),
                ft.Text(
                    "Категорий пока нет. Перейдите во вкладку «Бюджеты» и создайте первую категорию.",
                    expand=True,
                    size=13,
                    weight=ft.FontWeight.W_500,
                    color=ft.Colors.BLACK,
                ),
            ],
            spacing=10,
        ),
        padding=14,
        border_radius=16,
        gradient=ft.LinearGradient(
            colors=[ft.Colors.AMBER_100, ft.Colors.ORANGE_100],
        ),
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

    expense_form_card = ft.Container(
        padding=18,
        border_radius=22,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW if hasattr(ft.Colors, "SURFACE_CONTAINER_LOW") else None,
        border=ft.Border.all(1, ft.Colors.with_opacity(0.12, ft.Colors.DEEP_PURPLE)),
        scale=1.0,
        animate_scale=ft.Animation(250, ft.AnimationCurve.EASE_OUT_BACK),
    )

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

        # Лёгкая анимация отклика карточки
        expense_form_card.scale = 0.97
        page.update()
        expense_form_card.scale = 1.0
        show_snack(f"Списано {amount:.2f} {currency}")
        page.update()

    add_expense_btn = ft.Container(
        border_radius=16,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.CENTER_LEFT,
            end=ft.Alignment.CENTER_RIGHT,
            colors=[ft.Colors.DEEP_PURPLE_500, ft.Colors.PINK_500],
        ),
        shadow=ft.BoxShadow(
            spread_radius=0,
            blur_radius=12,
            color=ft.Colors.with_opacity(0.35, ft.Colors.PINK_500),
            offset=ft.Offset(0, 4),
        ),
        ink=True,
        on_click=add_expense_click,
        padding=ft.Padding.symmetric(vertical=15),
        content=ft.Row(
            [
                ft.Icon(ft.Icons.REMOVE_CIRCLE_ROUNDED, color=ft.Colors.WHITE, size=22),
                ft.Text("Списать расход", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=8,
        ),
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
            add_expense_btn.opacity = 0.5
        else:
            no_categories_banner.visible = False
            expense_category_dd.disabled = False
            expense_amount_tf.disabled = False
            expense_currency_dd.disabled = False
            expense_comment_tf.disabled = False
            add_expense_btn.opacity = 1.0

            expense_category_dd.options = [
                ft.dropdown.Option(key=b["id"], text=f"{b['name']} ({b['currency']})")
                for b in budgets
            ]
            valid_ids = {b["id"] for b in budgets}
            if expense_category_dd.value not in valid_ids:
                expense_category_dd.value = budgets[0]["id"]
                expense_currency_dd.value = budgets[0]["currency"]

        expense_form_card.content = ft.Column(
            [
                expense_category_dd,
                ft.Row([expense_amount_tf, expense_currency_dd], spacing=10),
                expense_comment_tf,
                ft.Container(height=4),
                add_expense_btn,
            ],
            spacing=14,
        )

        header = ft.Container(
            padding=18,
            border_radius=22,
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=[ft.Colors.DEEP_PURPLE_600, ft.Colors.PINK_600],
            ),
            shadow=ft.BoxShadow(
                blur_radius=14,
                color=ft.Colors.with_opacity(0.25, ft.Colors.DEEP_PURPLE),
                offset=ft.Offset(0, 6),
            ),
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text("Быстрый учёт", size=12, color=ft.Colors.with_opacity(0.8, ft.Colors.WHITE)),
                            ft.Text("Новая трата", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                        ],
                        spacing=2,
                        expand=True,
                    ),
                    ft.Container(
                        padding=10,
                        border_radius=14,
                        bgcolor=ft.Colors.with_opacity(0.2, ft.Colors.WHITE),
                        content=ft.Icon(ft.Icons.ADD_CARD_ROUNDED, color=ft.Colors.WHITE, size=28),
                    ),
                ]
            ),
        )

        return ft.Container(
            padding=16,
            expand=True,
            content=ft.Column(
                [
                    header,
                    no_categories_banner,
                    expense_form_card,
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
        prefix_icon=ft.Icons.LABEL_ROUNDED,
        border_radius=14,
    )
    new_cat_limit_tf = ft.TextField(
        label="Лимит",
        hint_text="1500",
        prefix_icon=ft.Icons.ACCOUNT_BALANCE_WALLET_ROUNDED,
        keyboard_type=ft.KeyboardType.NUMBER,
        border_radius=14,
        expand=2,
    )
    new_cat_curr_dd = ft.Dropdown(
        label="Валюта",
        options=[ft.dropdown.Option(c) for c in CURRENCIES],
        value="BYN",
        border_radius=14,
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
                ft.Container(
                    padding=24,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(
                        "У вас пока нет созданных бюджетов.",
                        color=ft.Colors.GREY_500,
                        italic=True,
                    ),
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
            pct = int(ratio * 100)
            is_over = remaining < 0

            async def on_del(e, cid=cat_id):
                await delete_budget(cid)

            card = ft.Container(
                padding=16,
                border_radius=20,
                border=ft.Border.all(
                    1.5 if is_over else 1,
                    ft.Colors.RED_400 if is_over else ft.Colors.with_opacity(0.15, ft.Colors.BLUE_500),
                ),
                animate=ft.Animation(300, ft.AnimationCurve.EASE_OUT),
                content=ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Container(
                                    padding=10,
                                    border_radius=12,
                                    gradient=ft.LinearGradient(
                                        colors=[ft.Colors.RED_500, ft.Colors.PINK_600]
                                        if is_over
                                        else [ft.Colors.BLUE_500, ft.Colors.CYAN_500]
                                    ),
                                    content=ft.Icon(
                                        ft.Icons.WARNING_ROUNDED if is_over else ft.Icons.PIE_CHART_ROUNDED,
                                        color=ft.Colors.WHITE,
                                        size=20,
                                    ),
                                ),
                                ft.Text(
                                    b["name"],
                                    size=17,
                                    weight=ft.FontWeight.BOLD,
                                    expand=True,
                                ),
                                ft.Container(
                                    padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                                    border_radius=10,
                                    bgcolor=ft.Colors.RED_100 if is_over else ft.Colors.BLUE_100,
                                    content=ft.Text(
                                        f"{pct}%",
                                        size=12,
                                        weight=ft.FontWeight.BOLD,
                                        color=ft.Colors.RED_800 if is_over else ft.Colors.BLUE_800,
                                    ),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                                    icon_color=ft.Colors.RED_400,
                                    tooltip="Удалить категорию",
                                    on_click=on_del,
                                ),
                            ],
                            spacing=10,
                        ),
                        ft.Row(
                            [
                                ft.Text(f"Лимит: {limit_val:.2f} {cat_curr}", size=13),
                                ft.Text(f"Потрачено: {spent_val:.2f} {cat_curr}", size=13),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                        ft.ProgressBar(
                            value=progress_val,
                            color=ft.Colors.RED_500 if is_over else ft.Colors.BLUE_500,
                            bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.BLUE_500),
                            height=10,
                            border_radius=8,
                        ),
                        ft.Text(
                            f"Остаток: {remaining:.2f} {cat_curr}",
                            size=15,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.RED_500 if is_over else ft.Colors.TEAL_500,
                        ),
                    ],
                    spacing=10,
                ),
            )
            budgets_list_col.controls.append(card)

    def build_budgets_tab():
        refresh_budgets_list()
        header = ft.Container(
            padding=18,
            border_radius=22,
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=[ft.Colors.BLUE_600, ft.Colors.CYAN_600],
            ),
            shadow=ft.BoxShadow(
                blur_radius=14,
                color=ft.Colors.with_opacity(0.25, ft.Colors.BLUE_600),
                offset=ft.Offset(0, 6),
            ),
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text("Контроль лимитов", size=12, color=ft.Colors.with_opacity(0.8, ft.Colors.WHITE)),
                            ft.Text("Мои бюджеты", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                        ],
                        spacing=2,
                        expand=True,
                    ),
                    ft.Container(
                        padding=10,
                        border_radius=14,
                        bgcolor=ft.Colors.with_opacity(0.2, ft.Colors.WHITE),
                        content=ft.Icon(ft.Icons.ACCOUNT_BALANCE_WALLET_ROUNDED, color=ft.Colors.WHITE, size=28),
                    ),
                ]
            ),
        )

        create_btn = ft.Container(
            border_radius=14,
            gradient=ft.LinearGradient(
                colors=[ft.Colors.BLUE_500, ft.Colors.CYAN_500],
            ),
            ink=True,
            on_click=create_budget_click,
            padding=ft.Padding.symmetric(vertical=14),
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.ADD_ROUNDED, color=ft.Colors.WHITE),
                    ft.Text("Создать категорию", size=15, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=6,
            ),
        )

        return ft.Container(
            padding=16,
            expand=True,
            content=ft.Column(
                [
                    header,
                    ft.Container(
                        padding=16,
                        border_radius=20,
                        border=ft.Border.all(1, ft.Colors.with_opacity(0.15, ft.Colors.BLUE_500)),
                        content=ft.Column(
                            [
                                ft.Text("Новая категория", size=16, weight=ft.FontWeight.W_600),
                                new_cat_name_tf,
                                ft.Row([new_cat_limit_tf, new_cat_curr_dd], spacing=10),
                                create_btn,
                            ],
                            spacing=12,
                        ),
                    ),
                    ft.Text("Активные лимиты", size=18, weight=ft.FontWeight.BOLD),
                    budgets_list_col,
                ],
                spacing=14,
                scroll=ft.ScrollMode.AUTO,
            ),
        )

    # =========================================================================
    # ВКЛАДКА 3: НАКОПЛЕНИЯ (Цели: на море, поездку и т.д.)
    # =========================================================================
    new_goal_name_tf = ft.TextField(
        label="Название цели",
        hint_text="Например: На море, Поездка, Новый телефон",
        prefix_icon=ft.Icons.FLIGHT_TAKEOFF_ROUNDED,
        border_radius=14,
    )
    new_goal_target_tf = ft.TextField(
        label="Целевая сумма",
        hint_text="3000",
        prefix_icon=ft.Icons.FLAG_ROUNDED,
        keyboard_type=ft.KeyboardType.NUMBER,
        border_radius=14,
        expand=2,
    )
    new_goal_curr_dd = ft.Dropdown(
        label="Валюта",
        options=[ft.dropdown.Option(c) for c in CURRENCIES],
        value="USD",
        border_radius=14,
        expand=1,
    )

    savings_list_col = ft.Column(spacing=14)
    total_savings_text = ft.Text("0.00 BYN", size=26, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)

    def update_total_savings_banner():
        total_byn = 0.0
        for g in savings:
            total_byn += convert_currency(float(g["saved"]), g["currency"], "BYN")
        total_savings_text.value = f"{total_byn:.2f} BYN"

    async def create_goal_click(e):
        name = (new_goal_name_tf.value or "").strip()
        if not name:
            show_snack("Введите название цели накопления", is_error=True)
            return

        raw_target = (new_goal_target_tf.value or "").replace(",", ".").strip()
        try:
            target_val = float(raw_target)
            if target_val <= 0:
                raise ValueError
        except ValueError:
            show_snack("Введите целевую сумму больше нуля", is_error=True)
            return

        curr = new_goal_curr_dd.value or "USD"

        savings.append(
            {
                "id": str(uuid.uuid4()),
                "name": name,
                "target": round(target_val, 2),
                "saved": 0.0,
                "currency": curr,
                "logs": [],
            }
        )
        await save_savings()

        new_goal_name_tf.value = ""
        new_goal_target_tf.value = ""
        show_snack(f"Цель «{name}» создана")
        refresh_savings_list()
        page.update()

    async def delete_goal(goal_id: str):
        nonlocal savings
        savings = [g for g in savings if g["id"] != goal_id]
        await save_savings()
        show_snack("Цель удалена")
        refresh_savings_list()
        page.update()

    def open_savings_action_dialog(goal: dict, is_deposit: bool):
        action_title = f"Пополнить: {goal['name']}" if is_deposit else f"Взять из: {goal['name']}"
        amount_tf = ft.TextField(
            label="Сумма",
            hint_text="0.00",
            keyboard_type=ft.KeyboardType.NUMBER,
            border_radius=12,
            autofocus=True,
            expand=2,
        )
        curr_dd = ft.Dropdown(
            label="Валюта",
            options=[ft.dropdown.Option(c) for c in CURRENCIES],
            value=goal["currency"],
            border_radius=12,
            expand=1,
        )
        note_tf = ft.TextField(
            label="Комментарий (необязательно)",
            hint_text="Зарплата, подарок..." if is_deposit else "На билеты, отель...",
            border_radius=12,
        )

        def close_dlg(e):
            dlg.open = False
            page.update()

        async def confirm_action(e):
            raw = (amount_tf.value or "").replace(",", ".").strip()
            try:
                val = float(raw)
                if val <= 0:
                    raise ValueError
            except ValueError:
                show_snack("Введите корректную сумму", is_error=True)
                return

            op_curr = curr_dd.value or goal["currency"]
            converted = convert_currency(val, op_curr, goal["currency"])

            if not is_deposit and converted > float(goal["saved"]) + 0.009:
                show_snack(
                    f"Недостаточно средств (доступно {float(goal['saved']):.2f} {goal['currency']})",
                    is_error=True,
                )
                return

            if is_deposit:
                goal["saved"] = round(float(goal["saved"]) + converted, 2)
                sign = "+"
            else:
                goal["saved"] = max(0.0, round(float(goal["saved"]) - converted, 2))
                sign = "-"

            note = (note_tf.value or "").strip() or ("Пополнение" if is_deposit else "Снятие")
            goal.setdefault("logs", []).insert(
                0,
                {
                    "sign": sign,
                    "amount": round(val, 2),
                    "currency": op_curr,
                    "note": note,
                    "timestamp": datetime.now().strftime("%d.%m %H:%M"),
                },
            )
            goal["logs"] = goal["logs"][:15]

            await save_savings()
            dlg.open = False
            refresh_savings_list()
            show_snack(f"{'Добавлено' if is_deposit else 'Взято'} {val:.2f} {op_curr}")
            page.update()

        dlg = ft.AlertDialog(
            modal=True,
            shape=ft.RoundedRectangleBorder(radius=20),
            title=ft.Text(action_title, size=18, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                [
                    ft.Row([amount_tf, curr_dd], spacing=8),
                    note_tf,
                ],
                tight=True,
                spacing=12,
            ),
            actions=[
                ft.TextButton("Отмена", on_click=close_dlg),
                ft.FilledButton(
                    "Добавить" if is_deposit else "Взять",
                    on_click=confirm_action,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.overlay.append(dlg)
        dlg.open = True
        page.update()

    def refresh_savings_list():
        update_total_savings_banner()
        savings_list_col.controls.clear()

        if not savings:
            savings_list_col.controls.append(
                ft.Container(
                    padding=24,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(
                        "Создайте свою первую цель: например, «На море» или «Отпуск».",
                        color=ft.Colors.GREY_500,
                        italic=True,
                        text_align=ft.TextAlign.CENTER,
                    ),
                )
            )
            return

        for g in savings:
            goal_id = g["id"]
            curr = g["currency"]
            target_val = float(g["target"])
            saved_val = float(g["saved"])
            ratio = saved_val / target_val if target_val > 0 else 1.0
            progress_val = min(max(ratio, 0.0), 1.0)
            pct = int(ratio * 100)
            is_done = saved_val >= target_val

            async def on_del_goal(e, gid=goal_id):
                await delete_goal(gid)

            def on_add_click(e, goal_obj=g):
                open_savings_action_dialog(goal_obj, is_deposit=True)

            def on_take_click(e, goal_obj=g):
                open_savings_action_dialog(goal_obj, is_deposit=False)

            recent_logs = g.get("logs", [])[:3]
            logs_widgets = []
            for lg in recent_logs:
                is_plus = lg.get("sign") == "+"
                logs_widgets.append(
                    ft.Row(
                        [
                            ft.Text(
                                f"{lg.get('timestamp', '')} • {lg.get('note', '')}",
                                size=11,
                                color=ft.Colors.GREY_500,
                                expand=True,
                            ),
                            ft.Text(
                                f"{lg.get('sign')}{float(lg.get('amount', 0)):.2f} {lg.get('currency')}",
                                size=12,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.TEAL_500 if is_plus else ft.Colors.ORANGE_500,
                            ),
                        ]
                    )
                )

            card_controls = [
                ft.Row(
                    [
                        ft.Container(
                            padding=10,
                            border_radius=12,
                            gradient=ft.LinearGradient(
                                colors=[ft.Colors.TEAL_500, ft.Colors.GREEN_500]
                                if is_done
                                else [ft.Colors.AMBER_500, ft.Colors.ORANGE_500]
                            ),
                            content=ft.Icon(
                                ft.Icons.EMOJI_EVENTS_ROUNDED if is_done else ft.Icons.SAVINGS_ROUNDED,
                                color=ft.Colors.WHITE,
                                size=22,
                            ),
                        ),
                        ft.Column(
                            [
                                ft.Text(g["name"], size=17, weight=ft.FontWeight.BOLD),
                                ft.Text(
                                    f"Цель достигнута ({pct}%)" if is_done else f"Накоплено {pct}% из цели",
                                    size=12,
                                    color=ft.Colors.TEAL_500 if is_done else ft.Colors.GREY_500,
                                ),
                            ],
                            spacing=1,
                            expand=True,
                        ),
                        ft.IconButton(
                            icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                            icon_color=ft.Colors.RED_400,
                            tooltip="Удалить цель",
                            on_click=on_del_goal,
                        ),
                    ],
                    spacing=10,
                ),
                ft.Row(
                    [
                        ft.Text(
                            f"{saved_val:.2f} {curr}",
                            size=20,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.TEAL_500,
                        ),
                        ft.Text(
                            f"цель: {target_val:.2f} {curr}",
                            size=13,
                            color=ft.Colors.GREY_500,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.ProgressBar(
                    value=progress_val,
                    color=ft.Colors.TEAL_500,
                    bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.TEAL_500),
                    height=11,
                    border_radius=8,
                ),
                ft.Row(
                    [
                        ft.Container(
                            border_radius=12,
                            gradient=ft.LinearGradient(
                                colors=[ft.Colors.TEAL_500, ft.Colors.GREEN_500],
                            ),
                            ink=True,
                            on_click=on_add_click,
                            padding=ft.Padding.symmetric(vertical=12),
                            expand=True,
                            content=ft.Row(
                                [
                                    ft.Icon(ft.Icons.ADD_ROUNDED, color=ft.Colors.WHITE, size=18),
                                    ft.Text("Пополнить", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                ],
                                alignment=ft.MainAxisAlignment.CENTER,
                                spacing=4,
                            ),
                        ),
                        ft.OutlinedButton(
                            content=ft.Row(
                                [
                                    ft.Icon(ft.Icons.REMOVE_ROUNDED, size=18),
                                    ft.Text("Взять", size=14, weight=ft.FontWeight.W_600),
                                ],
                                alignment=ft.MainAxisAlignment.CENTER,
                                spacing=4,
                            ),
                            style=ft.ButtonStyle(
                                shape=ft.RoundedRectangleBorder(radius=12),
                                padding=ft.Padding.symmetric(vertical=12),
                            ),
                            expand=True,
                            on_click=on_take_click,
                        ),
                    ],
                    spacing=10,
                ),
            ]

            if logs_widgets:
                card_controls.append(ft.Divider(height=8))
                card_controls.extend(logs_widgets)

            card = ft.Container(
                padding=16,
                border_radius=20,
                border=ft.Border.all(1, ft.Colors.with_opacity(0.2, ft.Colors.TEAL_500)),
                animate=ft.Animation(300, ft.AnimationCurve.EASE_OUT),
                content=ft.Column(card_controls, spacing=10),
            )
            savings_list_col.controls.append(card)

    def build_savings_tab():
        refresh_savings_list()
        create_goal_btn = ft.Container(
            border_radius=14,
            gradient=ft.LinearGradient(
                colors=[ft.Colors.TEAL_500, ft.Colors.CYAN_600],
            ),
            ink=True,
            on_click=create_goal_click,
            padding=ft.Padding.symmetric(vertical=14),
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.ADD_TASK_ROUNDED, color=ft.Colors.WHITE),
                    ft.Text("Создать копилку", size=15, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=6,
            ),
        )

        return ft.Container(
            padding=16,
            expand=True,
            content=ft.Column(
                [
                    ft.Container(
                        padding=20,
                        border_radius=22,
                        gradient=ft.LinearGradient(
                            begin=ft.Alignment.TOP_LEFT,
                            end=ft.Alignment.BOTTOM_RIGHT,
                            colors=[ft.Colors.TEAL_600, ft.Colors.INDIGO_600],
                        ),
                        shadow=ft.BoxShadow(
                            blur_radius=14,
                            color=ft.Colors.with_opacity(0.25, ft.Colors.TEAL_600),
                            offset=ft.Offset(0, 6),
                        ),
                        content=ft.Row(
                            [
                                ft.Column(
                                    [
                                        ft.Text(
                                            "Всего в копилках (в эквиваленте)",
                                            size=12,
                                            color=ft.Colors.with_opacity(0.85, ft.Colors.WHITE),
                                        ),
                                        total_savings_text,
                                    ],
                                    spacing=4,
                                    expand=True,
                                ),
                                ft.Container(
                                    padding=12,
                                    border_radius=16,
                                    bgcolor=ft.Colors.with_opacity(0.2, ft.Colors.WHITE),
                                    content=ft.Icon(ft.Icons.SAVINGS_ROUNDED, color=ft.Colors.WHITE, size=32),
                                ),
                            ]
                        ),
                    ),
                    ft.Container(
                        padding=16,
                        border_radius=20,
                        border=ft.Border.all(1, ft.Colors.with_opacity(0.2, ft.Colors.TEAL_500)),
                        content=ft.Column(
                            [
                                ft.Text("Новая цель накопления", size=16, weight=ft.FontWeight.W_600),
                                new_goal_name_tf,
                                ft.Row([new_goal_target_tf, new_goal_curr_dd], spacing=10),
                                create_goal_btn,
                            ],
                            spacing=12,
                        ),
                    ),
                    ft.Text("Мои цели", size=18, weight=ft.FontWeight.BOLD),
                    savings_list_col,
                ],
                spacing=14,
                scroll=ft.ScrollMode.AUTO,
            ),
        )

    # =========================================================================
    # ВКЛАДКА 4: ИСТОРИЯ ОПЕРАЦИЙ
    # =========================================================================
    history_filter_dd = ft.Dropdown(
        label="Фильтр по категории",
        leading_icon=ft.Icons.FILTER_LIST_ROUNDED,
        border_radius=14,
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
                ft.Container(
                    padding=24,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(
                        "Операций пока нет.",
                        color=ft.Colors.GREY_500,
                        italic=True,
                    ),
                )
            )
            return

        for ex in filtered:
            exp_id = ex["id"]
            cat_name = cat_map.get(ex["category_id"], "Удаленная категория")
            amount_str = f"-{float(ex['amount']):.2f} {ex['currency']}"

            async def on_del_exp(e, eid=exp_id):
                await delete_expense(eid)

            item = ft.Container(
                padding=14,
                border_radius=16,
                border=ft.Border.all(1, ft.Colors.with_opacity(0.15, ft.Colors.INDIGO)),
                animate=ft.Animation(250, ft.AnimationCurve.EASE_OUT),
                content=ft.Row(
                    [
                        ft.Container(
                            padding=10,
                            border_radius=12,
                            bgcolor=ft.Colors.with_opacity(0.12, ft.Colors.PINK_500),
                            content=ft.Icon(ft.Icons.SHOPPING_BAG_ROUNDED, color=ft.Colors.PINK_500, size=20),
                        ),
                        ft.Column(
                            [
                                ft.Text(cat_name, size=15, weight=ft.FontWeight.BOLD),
                                ft.Text(ex["comment"], size=13),
                                ft.Text(ex["timestamp"], size=11, color=ft.Colors.GREY_500),
                            ],
                            spacing=2,
                            expand=True,
                        ),
                        ft.Text(
                            amount_str,
                            size=15,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.PINK_500,
                        ),
                        ft.IconButton(
                            icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                            icon_color=ft.Colors.GREY_500,
                            tooltip="Удалить запись",
                            on_click=on_del_exp,
                        ),
                    ],
                    spacing=10,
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
        header = ft.Container(
            padding=18,
            border_radius=22,
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=[ft.Colors.INDIGO_600, ft.Colors.PURPLE_600],
            ),
            shadow=ft.BoxShadow(
                blur_radius=14,
                color=ft.Colors.with_opacity(0.25, ft.Colors.INDIGO_600),
                offset=ft.Offset(0, 6),
            ),
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text("Лента операций", size=12, color=ft.Colors.with_opacity(0.8, ft.Colors.WHITE)),
                            ft.Text("История трат", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                        ],
                        spacing=2,
                        expand=True,
                    ),
                    ft.Container(
                        padding=10,
                        border_radius=14,
                        bgcolor=ft.Colors.with_opacity(0.2, ft.Colors.WHITE),
                        content=ft.Icon(ft.Icons.HISTORY_ROUNDED, color=ft.Colors.WHITE, size=28),
                    ),
                ]
            ),
        )

        return ft.Container(
            padding=16,
            expand=True,
            content=ft.Column(
                [
                    header,
                    history_filter_dd,
                    history_list_col,
                ],
                spacing=12,
                scroll=ft.ScrollMode.AUTO,
            ),
        )

    # =========================================================================
    # НИЖНЯЯ ПАНЕЛЬ НАВИГАЦИИ С ПЛАВНОЙ АНИМАЦИЕЙ ПЕРЕКЛЮЧЕНИЯ ВКЛАДОК
    # =========================================================================
    animated_body = ft.AnimatedSwitcher(
        content=build_expenses_tab(),
        transition=ft.AnimatedSwitcherTransition.FADE,
        duration=220,
        reverse_duration=150,
        switch_in_curve=ft.AnimationCurve.EASE_OUT,
        switch_out_curve=ft.AnimationCurve.EASE_IN,
        expand=True,
    )

    def update_view(index: int):
        if index == 0:
            view = build_expenses_tab()
        elif index == 1:
            view = build_budgets_tab()
        elif index == 2:
            view = build_savings_tab()
        else:
            view = build_history_tab()
        view.key = f"tab_{index}_{uuid.uuid4().hex[:6]}"
        animated_body.content = view
        page.update()

    def on_nav_change(e):
        update_view(e.control.selected_index)

    page.navigation_bar = ft.NavigationBar(
        selected_index=0,
        on_change=on_nav_change,
        animation_duration=350,
        destinations=[
            ft.NavigationBarDestination(
                icon=ft.Icons.PAYMENTS_OUTLINED,
                selected_icon=ft.Icons.PAYMENTS_ROUNDED,
                label="Затраты",
            ),
            ft.NavigationBarDestination(
                icon=ft.Icons.ACCOUNT_BALANCE_WALLET_OUTLINED,
                selected_icon=ft.Icons.ACCOUNT_BALANCE_WALLET_ROUNDED,
                label="Бюджеты",
            ),
            ft.NavigationBarDestination(
                icon=ft.Icons.SAVINGS_OUTLINED,
                selected_icon=ft.Icons.SAVINGS_ROUNDED,
                label="Накопления",
            ),
            ft.NavigationBarDestination(
                icon=ft.Icons.HISTORY_OUTLINED,
                selected_icon=ft.Icons.HISTORY_ROUNDED,
                label="История",
            ),
        ],
    )

    page.add(animated_body)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8550))
    ft.run(main, view=None, host="0.0.0.0", port=port)
