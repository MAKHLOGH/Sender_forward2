from pyrogram import Client, filters, idle
import asyncio
import os

API_ID = 19392
API_HASH = "API HADH"

SESSION_NAME = "stable_session"
CACHE_FILE = "valid_chats.txt"

chats_list = []
forwarding = False
stop_signal = False

app = Client(SESSION_NAME, api_id=API_ID, api_hash=API_HASH)

def load_cached_chats():
    global chats_list
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r") as f:
                chats_list = [int(line.strip()) for line in f if line.strip().isdigit()]
            print(f"[✅] {len(chats_list)} چت معتبر بارگذاری شد.")
            return True
        except Exception as e:
            print(f"[⚠️] خطا در بارگذاری: {e}")
    return False

def save_chats():
    try:
        with open(CACHE_FILE, "w") as f:
            for cid in chats_list:
                f.write(f"{cid}\n")
        print(f"[💾] {len(chats_list)} چت ذخیره شد.")
    except Exception as e:
        print(f"[⚠️] خطا در ذخیره: {e}")

async def perform_scan():
    global chats_list
    print("[🔍] اسکن چت‌های معتبر...")
    valid = []
    async for dialog in app.get_dialogs():
        chat = dialog.chat
        chat_id = chat.id

        # فیلتر اولیه: فقط چت‌هایی که ID معتبر دارن
        if not isinstance(chat_id, int):
            continue

        # تست دسترسی: فقط چت‌هایی که Pyrogram می‌تونه اطلاعاتشون رو بگیره
        try:
            # برای private: chat.first_name یا username
            # برای گروه/کانال: chat.title
            title_or_name = getattr(chat, "title", None) or getattr(chat, "first_name", None)
            if title_or_name is None:
                continue  # چت نامعتبر
        except:
            continue

        # اگر کانال بود، فقط اگر ادمین بودی اضافه کن
        if chat.type == "channel":
            try:
                member = await app.get_chat_member(chat_id, "me")
                if member.status not in ["administrator", "creator"]:
                    continue
            except:
                continue

        valid.append(chat_id)

    chats_list = valid
    save_chats()
    print(f"[✅] اسکن کامل! تعداد چت‌های قابل فوروارد: {len(chats_list)}")

@app.on_message(filters.me)
async def handle_commands(_, msg):
    global forwarding, stop_signal
    text = (msg.text or "").strip()
    if not text:
        return

    if text == ".scan":
        await msg.edit("🔄 اسکن مجدد چت‌های معتبر...")
        await perform_scan()
        await msg.edit(f"✅ تعداد چت‌های قابل فوروارد: {len(chats_list)}")
        return

    if not msg.reply_to_message:
        if text.startswith(".forward"):
            return await msg.edit("❌ لطفاً روی پیام ریپلای کنید.")

    if text.startswith(".forward"):
        delay = 0.0
        if len(text.split()) > 1:
            try:
                delay = float(text.split()[1])
            except:
                pass

        await msg.edit(f"▶️ شروع فوروارد به {len(chats_list)} چت...")

        forwarding = True
        stop_signal = False
        sent = 0

        for i, chat_id in enumerate(chats_list):
            if stop_signal:
                break
            try:
                await msg.reply_to_message.forward(chat_id)
                sent += 1
            except Exception as e:
                err = str(e)
                if "USER_BANNED" in err or "CHAT_ADMIN_REQUIRED" in err or "FLOOD_WAIT" in err:
                    pass  # نادیده بگیر
                else:
                    print(f"[⚠️] خطا به {chat_id}: {e}")
            if delay > 0 and i < len(chats_list) - 1 and not stop_signal:
                await asyncio.sleep(delay)

        forwarding = False
        await msg.edit(f"✅ موفق: {sent} پیام فوروارد شد.")

    elif text == ".stop":
        stop_signal = True
        await msg.edit("✋ درخواست توقف داده شد.")

    elif text == ".help":
        await msg.edit("""
.scan          → اسکن چت‌های معتبر
.forward       → فوروارد سریع
.forward 1.5   → با تأخیر
.stop          → توقف
.help          → راهنما
        """)

async def main():
    print("[🚀] ورود...")
    try:
        await app.start()
        me = await app.get_me()
        print(f"[✅] وارد شدی: {me.first_name}")
    except Exception as e:
        print(f"[❌] خطا: {e}")
        return

    if not load_cached_chats():
        await perform_scan()
    else:
        print(f"[ℹ️] از کش استفاده شد ({len(chats_list)} چت)")

    print("[✅] سیستم آماده است.")
    await idle()

if __name__ == "__main__":
    app.run(main())