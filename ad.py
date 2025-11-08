# ==============================================
import asyncio
import os
import re
from urllib.parse import urlparse
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError, UsernameInvalidError, UsernameNotOccupiedError, InviteHashInvalidError, InviteHashExpiredError
from telethon.tl.functions.messages import ImportChatInviteRequest
# ==============================================

BOT_TOKEN = "7606844180:AAF30fz6f2yUUSUoAaCdk80MMgF0mpta47I"  # Replace with your bot token
ADMIN_ID = 5492114686
TARGET_CHAT_LIST = [
    "https://t.me/GooMarketplace/14577",
"https://t.me/crisgalaxymarket/6",
"https://t.me/iinvd/120080",
"https://t.me/aizenmarket/21",
"https://t.me/NiggaMarketplace/2",
"https://t.me/TradeMarketHub/28",
"https://t.me/crypto_forums/513",
"https://t.me/Social_M_Marketplace/57",
"https://t.me/pluggerz/3",
"https://t.me/social/22",
"https://t.me/c/2256623070/11992",
"https://t.me/ghostly2/1554",
"https://t.me/RareHandle/79",
"https://t.me/girlsclub24/347558",
"https://t.me/capitalofm/48828",
"https://t.me/marketplaccers/6",
"https://t.me/crisgalaxymarket/6",
"https://t.me/binoltshops/11460",
"https://t.me/unknownmart/10",
"https://t.me/unbant/8",
"https://t.me/social/22",
"https://t.me/c/2256623070/11992",
"https://t.me/NiggaMarketplace/2",

    "https://t.me/markeplacetopic/4", 
"https://t.me/porkmarket/15", 
"https://t.me/emarket/224", 
"https://t.me/texted/24", 
"https://t.me/CreeperForum/17", 
"https://t.me/celismarket/8266", 
"https://t.me/stockless/39", 
"https://t.me/marketunlimited/71892", 
"https://t.me/StateMarkets/319",
"https://t.me/SocialCove/3",
"https://t.me/totalsmp/31",
"https://t.me/kimsocialMP/2",
"https://t.me/buffestmarket/20",
"https://t.me/Nitroraid/17",
"https://t.me/EscrowpIace/21",
"https://t.me/VipexMarket/11",
"https://t.me/marketplace_forums/13748",

]
# ==============================================

bot = Bot(BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
tele_clients = {}
forwarding_active = {}  # track ongoing forwarding loops


# ---------- UI helpers ----------
def main_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📱 Login", callback_data="login")],
            [InlineKeyboardButton(text="🚀 Forward Ads", callback_data="forward")],
            [InlineKeyboardButton(text="🛑 Stop Forwarding", callback_data="stop")],
            [InlineKeyboardButton(text="❌ Logout", callback_data="logout")],
        ]
    )


# ---------- Start ----------
@dp.message(Command("start"))
async def start_cmd(msg: Message):
    if msg.from_user.id != ADMIN_ID:
        return await msg.answer("❌ Unauthorized user.")
    await msg.answer("🤖 AdBot Ready!", reply_markup=main_menu())


# ---------- Login Flow ----------
@dp.callback_query(F.data == "login")
async def login_start(cq: CallbackQuery, state: FSMContext):
    if cq.from_user.id != ADMIN_ID:
        return await cq.answer("Not allowed", show_alert=True)
    await state.set_data({"step": "api_id"})
    await cq.message.edit_text("Enter your **API ID**:")


@dp.message()
async def handle_login_and_messages(msg: Message, state: FSMContext):
    if msg.from_user.id != ADMIN_ID:
        return

    data = await state.get_data()
    step = data.get("step")

    # --- Step 1: API ID ---
    if step == "api_id":
        try:
            data["api_id"] = int(msg.text)
        except ValueError:
            return await msg.answer("❌ Invalid API ID. Enter a number.")
        data["step"] = "api_hash"
        await state.set_data(data)
        return await msg.answer("Enter your **API Hash**:")

    # --- Step 2: API Hash ---
    if step == "api_hash":
        data["api_hash"] = msg.text.strip()
        data["step"] = "phone"
        await state.set_data(data)
        return await msg.answer("Enter your **phone number** (+countrycode):")

    # --- Step 3: Phone ---
    if step == "phone":
        data["phone"] = msg.text.strip()
        api_id, api_hash, phone = data["api_id"], data["api_hash"], data["phone"]
        session_file = f"{msg.from_user.id}.session"

        client = TelegramClient(session_file, api_id, api_hash)
        await client.connect()

        if not await client.is_user_authorized():
            await client.send_code_request(phone)
            tele_clients[msg.from_user.id] = client
            data["step"] = "login_code"
            await state.set_data(data)
            return await msg.answer("Enter the **login code** you received:")
        else:
            tele_clients[msg.from_user.id] = client
            data["step"] = None
            await state.set_data(data)
            return await msg.answer("✅ Already logged in.", reply_markup=main_menu())

    # --- Step 4: Code ---
    if step == "login_code":
        client = tele_clients.get(msg.from_user.id)
        if not client:
            return await msg.answer("⚠️ Please start login again with /start.")
        phone = (await state.get_data()).get("phone")
        code = msg.text.strip()
        try:
            await client.sign_in(phone=phone, code=code)
        except SessionPasswordNeededError:
            data["step"] = "password"
            await state.set_data(data)
            return await msg.answer("🔐 2FA enabled. Enter password:")
        except Exception as e:
            return await msg.answer(f"❌ Login failed: {e}")
        data["step"] = None
        await state.set_data(data)
        return await msg.answer("✅ Login successful!", reply_markup=main_menu())

    # --- Step 5: 2FA Password ---
    if step == "password":
        client = tele_clients.get(msg.from_user.id)
        try:
            await client.sign_in(password=msg.text.strip())
            data["step"] = None
            await state.set_data(data)
            return await msg.answer("✅ Logged in with 2FA!", reply_markup=main_menu())
        except Exception as e:
            return await msg.answer(f"❌ Password error: {e}")

    # --- Step: Delay setup ---
    if step == "delay_main":
        try:
            data["delay_main"] = float(msg.text)
            data["step"] = "delay_group"
            await state.set_data(data)
            return await msg.answer("⏱ Enter delay between each group (seconds):")
        except ValueError:
            return await msg.answer("❌ Invalid number. Try again.")

    if step == "delay_group":
        try:
            data["delay_group"] = float(msg.text)
            data["step"] = None
            await state.set_data(data)
            return await msg.answer("✅ Delays set. Now forward any message from the source channel.")
        except ValueError:
            return await msg.answer("❌ Invalid number. Try again.")

    # --- If no login step is active, handle auto-forward ---
    await handle_auto_forward(msg, state)


# ---------- Set Delay ----------
@dp.callback_query(F.data == "forward")
async def ask_delay(cq: CallbackQuery, state: FSMContext):
    if cq.from_user.id != ADMIN_ID:
        return await cq.answer("Not allowed", show_alert=True)
    await state.set_data({"step": "delay_main"})
    await cq.message.edit_text("Set global delay (seconds):")


# ---------- Stop Forward ----------
@dp.callback_query(F.data == "stop")
async def stop_forward_callback(cq: CallbackQuery):
    forwarding_active[cq.from_user.id] = False
    await cq.message.edit_text("🛑 Forwarding loop stopped.", reply_markup=main_menu())


@dp.message(Command("stop"))
async def stop_forward_cmd(msg: Message):
    forwarding_active[msg.from_user.id] = False
    await msg.answer("🛑 Forwarding loop stopped.")


# ---------- Entity Resolver ----------
# ---------- Entity Resolver ----------
from telethon.tl.functions.channels import JoinChannelRequest, GetFullChannelRequest
from telethon.tl.functions.messages import ImportChatInviteRequest, GetMessagesRequest
from telethon.tl.types import PeerChannel, InputMessageID

async def resolve_target(client, raw_link):
    try:
        parsed = urlparse(raw_link)
        path = parsed.path.strip("/")
        parts = path.split("/")
        username = parts[0]
        topic_id = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None

        # Try to get or join entity
        try:
            entity = await client.get_entity(username)
        except Exception:
            if "joinchat" in raw_link or "+" in raw_link:
                invite_hash = raw_link.split("+")[1]
                entity = (await client(ImportChatInviteRequest(invite_hash))).chats[0]
            else:
                entity = (await client(JoinChannelRequest(username)))

        # Try to cache full channel info
        try:
            if isinstance(entity, PeerChannel) or hasattr(entity, "id"):
                await client(GetFullChannelRequest(entity))
        except Exception:
            pass

        topic_root_id = None
        if topic_id:
            try:
                # In forums, topic_id corresponds to root message id of the thread
                topic_root_id = topic_id
                # Double-check that message exists (helps catch invalid topics)
                await client(GetMessagesRequest(id=[InputMessageID(topic_root_id)]))
            except Exception:
                topic_root_id = None

        return entity, topic_root_id

    except Exception as e:
        raise RuntimeError(f"Resolve failed for {raw_link}: {e}")

# ---------- Forwarding Function ----------
# ---------- Forwarding Function ----------
# ---------- Forwarding Function ----------
# ---------- Forwarding Function ----------
from telethon.tl import functions

async def handle_auto_forward(msg: Message, state: FSMContext):
    """
    Handles real forwarding from a source message (forwarded to bot)
    to a list of target chats/forum topics defined in TARGET_CHAT_LIST.
    """
    client = tele_clients.get(msg.from_user.id)
    if not client:
        return await msg.answer("⚠️ You must log in first via 📱 Login.")

    data = await state.get_data()
    delay_main = data.get("delay_main", 0)
    delay_group = data.get("delay_group", 0)

    source_chat = None
    source_msg_id = None

    # Detect forwarded message origin
    if msg.forward_from_chat:
        source_chat = msg.forward_from_chat.id
        source_msg_id = msg.forward_from_message_id
    elif hasattr(msg, "forward_origin") and getattr(msg.forward_origin, "chat", None):
        source_chat = msg.forward_origin.chat.id
        source_msg_id = getattr(msg.forward_origin, "message_id", None)

    # Try to extract t.me link if text contains one
    text = (msg.text or msg.caption or "").strip()
    link = None
    if "t.me/" in text:
        link = [word for word in text.split() if "t.me/" in word][0]

    if not source_chat and not link:
        return await msg.answer(
            "⚠️ Please forward a message from the source channel or send a valid t.me link.\n"
            "If this keeps happening, disable bot privacy in BotFather."
        )

    await msg.answer("🚀 Starting forwarding loop...")
    forwarding_active[msg.from_user.id] = True

    loop_count = 0
    while forwarding_active.get(msg.from_user.id, False):
        loop_count += 1
        await msg.answer(f"🔁 Starting loop #{loop_count} ...")

        # Global delay before starting
        if delay_main > 0:
            await asyncio.sleep(delay_main)

        for raw_link in TARGET_CHAT_LIST:
            try:
                entity, topic_id = await resolve_target(client, raw_link)

                # Ensure account can access source
                if source_chat and source_msg_id:
                    try:
                        source_entity = await client.get_entity(source_chat)
                    except Exception as e:
                        await msg.answer(
                            f"⚠️ Could not access source channel: {e}\n"
                            "👉 Join the source channel with your account first."
                        )
                        continue

                    # ✅ REAL FORWARD LOGIC
                    if topic_id:
                        # --- FORUM TOPIC FORWARD (real forward with topic support) ---
                        try:
                            await client(functions.messages.ForwardMessagesRequest(
                                from_peer=source_entity,
                                id=[source_msg_id],
                                to_peer=entity,
                                top_msg_id=topic_id,   # ✅ Correct parameter for forum threads
                                drop_author=False,
                                drop_media_captions=False
                            ))
                            await msg.answer(f"✅ Forwarded into topic: {raw_link}")
                        except Exception as e:
                            await msg.answer(f"❌ Error sending to {raw_link}: `{e}`", parse_mode="Markdown")

                    else:
                        # --- NORMAL CHANNEL / GROUP FORWARD ---
                        try:
                            await client.forward_messages(
                                entity=entity,
                                messages=source_msg_id,
                                from_peer=source_entity
                            )
                            await msg.answer(f"✅ Forwarded to {raw_link}")
                        except Exception as e:
                            await msg.answer(f"❌ Error sending to {raw_link}: `{e}`", parse_mode="Markdown")

                elif link:
                    # No forward info, just send link text
                    try:
                        await client.send_message(
                            entity=entity,
                            message=f"📢 {link}",
                            reply_to=topic_id if topic_id else None
                        )
                        await msg.answer(f"✅ Link sent to {raw_link}")
                    except Exception as e:
                        await msg.answer(f"❌ Error sending to {raw_link}: `{e}`", parse_mode="Markdown")

                # Delay between each group target
                if delay_group > 0:
                    await asyncio.sleep(delay_group)

            except Exception as e:
                await msg.answer(f"❌ Error processing {raw_link}: `{e}`", parse_mode="Markdown")

        await msg.answer("🔁 Cycle complete. Waiting before next run...")

# ---------- Logout ----------
@dp.callback_query(F.data == "logout")
async def logout_user(cq: CallbackQuery):
    client = tele_clients.pop(cq.from_user.id, None)
    if client:
        await client.log_out()
        try:
            os.remove(f"{cq.from_user.id}.session")
        except FileNotFoundError:
            pass
        await cq.message.edit_text("👋 Logged out.", reply_markup=main_menu())
    else:
        await cq.message.edit_text("⚠️ Not logged in.", reply_markup=main_menu())


# ---------- Run ----------
async def main():
    print(f"Starting AdBot (aiogram v3 + Telethon). Admin ID: {ADMIN_ID}")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
