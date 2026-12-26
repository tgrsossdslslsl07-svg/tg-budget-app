import os
import asyncio
import aiohttp
from aiohttp import web
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import LabeledPrice, PreCheckoutQuery

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0").strip())
# Очищаем URL от лишних слэшей и /rest/v1, если они случайно попали в переменную
SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/").replace("/rest/v1", "")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "").strip()
PRO_PRICE_STARS = 100

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

def sb_headers():
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=representation",
    }

async def db_add_pro(user_id: int | None = None, username: str | None = None) -> tuple[bool, str]:
    if not SUPABASE_URL or not SUPABASE_KEY:
        return False, "Не заданы SUPABASE_URL или SUPABASE_KEY в настройках Render."

    payload = {}
    if user_id:
        payload["user_id"] = user_id
    if username:
        payload["username"] = username.lstrip("@").lower()
    if not payload:
        return False, "Пустые данные пользователя."

    on_conflict = "user_id" if user_id and not username else ("username" if username and not user_id else "user_id")
    url = f"{SUPABASE_URL}/rest/v1/pro_users?on_conflict={on_conflict}"

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=sb_headers(), json=payload) as resp:
                text = await resp.text()
                if resp.status in (200, 201):
                    return True, "OK"
                return False, f"Ошибка Supabase ({resp.status}): {text}"
    except Exception as e:
        return False, f"Ошибка соединения: {e}"

async def db_remove_pro(target: str) -> tuple[bool, str]:
    clean = target.lstrip("@").lower()
    col = "user_id" if clean.isdigit() else "username"
    url = f"{SUPABASE_URL}/rest/v1/pro_users?{col}=eq.{clean}"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.delete(url, headers=sb_headers()) as resp:
                if resp.status in (200, 204):
                    return True, "OK"
                return False, f"Ошибка ({resp.status}): {await resp.text()}"
    except Exception as e:
        return False, str(e)

async def db_check_pro(user_id: str, username: str) -> bool:
    filters = []
    if user_id and user_id.isdigit():
        filters.append(f"user_id.eq.{user_id}")
    if username:
        clean = username.lstrip("@").lower()
        filters.append(f"username.eq.{clean}")
    if not filters:
        return False

    query = f"{SUPABASE_URL}/rest/v1/pro_users?or=({','.join(filters)})&select=id"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(query, headers=sb_headers()) as resp:
                if resp.status == 200:
                    rows = await resp.json()
                    return len(rows) > 0
    except Exception:
        pass
    return False

async def db_list_pro() -> tuple[list, str]:
    url = f"{SUPABASE_URL}/rest/v1/pro_users?select=user_id,username"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=sb_headers()) as resp:
                if resp.status == 200:
                    return await resp.json(), "OK"
                return [], f"Ошибка ({resp.status}): {await resp.text()}"
    except Exception as e:
        return [], str(e)

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer("👋 Добро пожаловать! Нажмите кнопку меню слева от поля ввода, чтобы открыть планировщик бюджета.")

@dp.message(Command("addpro"))
async def cmd_add_pro(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) < 2:
        return await message.answer("⚠️ Пример: `/addpro @username` или `/addpro 123456789`", parse_mode="Markdown")

    target = parts[1].lstrip("@").lower()
    if target.isdigit():
        ok, err = await db_add_pro(user_id=int(target))
    else:
        ok, err = await db_add_pro(username=target)

    if ok:
        await message.answer(f"✅ Пользователю **{parts[1]}** выдан **PRO навсегда**!", parse_mode="Markdown")
    else:
        await message.answer(f"❌ Не удалось сохранить в базу:\n`{err}`", parse_mode="Markdown")

@dp.message(Command("delpro"))
async def cmd_del_pro(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) < 2:
        return await message.answer("⚠️ Пример: `/delpro @username`", parse_mode="Markdown")
    ok, err = await db_remove_pro(parts[1])
    if ok:
        await message.answer(f"🚫 У пользователя **{parts[1]}** снят PRO-доступ.", parse_mode="Markdown")
    else:
        await message.answer(f"❌ Ошибка: `{err}`", parse_mode="Markdown")

@dp.message(Command("prolist"))
async def cmd_pro_list(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    rows, err = await db_list_pro()
    if err != "OK":
        return await message.answer(f"❌ Ошибка чтения базы:\n`{err}`", parse_mode="Markdown")
    if not rows:
        return await message.answer("Список PRO-пользователей пуст.")
    lines = []
    for r in rows:
        u = f"@{r['username']}" if r.get("username") else ""
        i = f"ID: `{r['user_id']}`" if r.get("user_id") else ""
        lines.append(f"• {u} {i}".strip())
    await message.answer("👑 **Активные PRO:**\n" + "\n".join(lines), parse_mode="Markdown")

@dp.pre_checkout_query()
async def process_pre_checkout(pre_checkout_query: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)

@dp.message(F.successful_payment)
async def process_successful_payment(message: types.Message):
    u = message.from_user
    await db_add_pro(user_id=u.id, username=u.username)
    await message.answer("🎉 **Оплата прошла успешно!** Вам открыт **PRO-доступ навсегда**!", parse_mode="Markdown")

async def check_pro_handler(request):
    user_id = request.query.get("user_id", "")
    username = request.query.get("username", "")
    is_pro = await db_check_pro(user_id, username)
    return web.json_response({"is_pro": is_pro}, headers={"Access-Control-Allow-Origin": "*"})

async def create_invoice_handler(request):
    try:
        link = await bot.create_invoice_link(
            title="PRO Доступ навсегда",
            description="Круговая диаграмма расходов, экспорт в Excel (CSV) и тёмная Gold-тема.",
            payload="pro_lifetime_100_stars",
            provider_token="",
            currency="XTR",
            prices=[LabeledPrice(label="PRO Навсегда", amount=PRO_PRICE_STARS)],
        )
        return web.json_response({"invoice_link": link}, headers={"Access-Control-Allow-Origin": "*"})
    except Exception as e:
        return web.json_response({"error": str(e)}, status=500, headers={"Access-Control-Allow-Origin": "*"})

async def main():
    app = web.Application()
    app.router.add_get("/check_pro", check_pro_handler)
    app.router.add_get("/create_invoice", create_invoice_handler)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    await web.TCPSite(runner, "0.0.0.0", port).start()
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
