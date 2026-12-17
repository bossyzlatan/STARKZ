from live_emoji import plan_badge, dev_badge
import asyncio
import re
import logging
import random
import aiohttp
import time
import psycopg2.extras
from html import escape

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AIogram Imports
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
from aiogram import types, F, Router
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.exceptions import TelegramForbiddenError, TelegramBadRequest

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LOCAL IMPORTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
from database import is_gate_enabled, get_user_credits, update_credits, get_db_connection, create_user
from bin import get_bin_info
from sub import get_premium_status
from privacy import protect
from gates.braintree import run_check as run_braintree_check, SITES, DEFAULT_SITE
from gates.caption import build_caption, build_log_caption, build_processing_caption, status_badge
from whitter import trigger_whop_auto_hit
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CONFIGURATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

GATE_NAME = "BRAINTREE AUTH"
GATE_KEY = "b3"
COOLDOWN_SECONDS = 10
B3_HIT_CHANNEL_ID = -1004360842523
BOT = "https://t.me/StarkzchkBot"

user_last_command_time = {}
router = Router()

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GIF REACTIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

REACTIONS = [
    "airkiss", "blush", "brofist", "celebrate", "cheers", "clap",
    "cool", "cuddle", "dance", "handhold", "happy", "hug",
    "kiss", "laugh", "lick", "love", "nervous", "nom",
    "nuzzle", "nyah", "pat", "peek", "shy", "sip",
    "sleep", "smile", "smug", "sorry", "thumbsup",
    "tickle", "tired", "wave", "wink", "yay", "yes"
]

async def get_anime_gif():
    reaction = random.choice(REACTIONS)
    api_url = f"https://api.otakugifs.xyz/gif?reaction={reaction}"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(api_url, timeout=10) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data.get("url")
    except Exception as e:
        logging.error(f"Error fetching anime gif: {e}")
    return "https://media.giphy.com/media/v1.Y2lkPTc5MGI3NjExM3Z6eXF6eXF6eXF6eXF6eXF6eXF6eXF6SZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/LdOyjZ7h5xS3yCjQ8I/giphy.gif"

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATABASE INITIALIZATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def ensure_stats_columns():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS cc_checked INTEGER DEFAULT 0")
        except Exception:
            pass
        try:
            cursor.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS cc_charged INTEGER DEFAULT 0")
        except Exception:
            pass
        conn.commit()
        conn.close()
        print("[DB] B3 Stats columns checked/created.")
    except Exception as e:
        print(f"[DB] Error checking stats columns: {e}")

ensure_stats_columns()

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# HELPERS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def update_user_stats(user_id, is_charged):
    def _sync_update():
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET cc_checked = cc_checked + 1 WHERE user_id = %s", (user_id,))
        if is_charged:
            cursor.execute("UPDATE users SET cc_charged = cc_charged + 1 WHERE user_id = %s", (user_id,))
        conn.commit()
        conn.close()

    await asyncio.to_thread(_sync_update)

async def get_user_plan_name(user_id):
    is_premium, _ = get_premium_status(user_id)
    
    if is_premium:
        try:
            def _sync_fetch():
                conn = get_db_connection()
                cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
                cursor.execute("SELECT plan FROM receipts WHERE user_id = %s ORDER BY purchased_on DESC LIMIT 1", (user_id,))
                row = cursor.fetchone()
                conn.close()
                return row['plan'].upper() if row else "PREMIUM"
            
            return await asyncio.to_thread(_sync_fetch)
        except Exception as e:
            logging.error(f"Error fetching plan name: {e}")
        return "PREMIUM"
    else:
        return "FREE"

def luhn_check(card_number: str) -> bool:
    card_number = str(card_number).strip()
    if not card_number.isdigit():
        return False
    
    total = 0
    reverse_digits = card_number[::-1]
    
    for i, char in enumerate(reverse_digits):
        digit = int(char)
        if i % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
        
    return total % 10 == 0

def build_user_link(user_obj) -> str:
    name = escape(user_obj.first_name or "User")
    if user_obj.username:
        return f'<a href="https://t.me/{escape(user_obj.username)}">{name}</a>'
    return f'<a href="tg://user?id={user_obj.id}">{name}</a>'

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# COMMAND HANDLER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.message(F.text.startswith("/b3"))
async def b3_command(message: types.Message):
    if not is_gate_enabled(GATE_KEY):
        await message.reply(
            "🚧 <b>Braintree Auth is under maintenance.</b>\n"
            "It will be back shortly with exciting improvements.⚙️",
            parse_mode="HTML"
        )
        return

    user = message.from_user
    user_id = user.id
    current_time = time.time()

    is_premium, _ = await asyncio.to_thread(get_premium_status, user_id)

    if not is_premium:
        if user_id in user_last_command_time:
            elapsed = current_time - user_last_command_time[user_id]
            if elapsed < 10:
                remaining_time = round(10 - elapsed, 1)
                await message.reply(
                    f"<tg-emoji emoji-id=\"6255910249362885846\">⚠️</tg-emoji> <b>ACTIVE COOLDOWN !</b>\n\n"
                    f"<b>PLEASE WAIT <code>{remaining_time}</code> SECONDS BEFORE CONTINUING.</b>\n\n"
                    f"<tg-emoji emoji-id=\"6136275172283391020\">⭐</tg-emoji> <b>PURCHASE PREMIUM PLAN FOR USE COMMANDS WITHOUT COOLDOWN.</b>",
                    parse_mode="HTML"
                )
                return
        
        user_last_command_time[user_id] = current_time
    
    parts = message.text.split(maxsplit=1)
    raw_text = ""
    
    if len(parts) > 1:
        raw_text = parts[1].strip()
    elif message.reply_to_message:
        raw_text = message.reply_to_message.text or message.reply_to_message.caption
        
    if not raw_text:
        await message.reply(
            "<tg-emoji emoji-id=\"4956612582816351459\">❌</tg-emoji> <b>Usage:</b> /b3 <code>cc|mm|yy|cvv</code>\n"
            "Or reply to a message containing card details.\n"
            "Optional site prefix: <code>/b3 &lt;site&gt; cc|mm|yy|cvv</code>",
            parse_mode="HTML"
        )
        return

    site_key = DEFAULT_SITE
    tokens = raw_text.split(maxsplit=1)
    if tokens and tokens[0].lower() in SITES:
        site_key = tokens[0].lower()
        raw_text = tokens[1].strip() if len(tokens) > 1 else ""

    pattern = r'\b(\d{15,16})[|\s/?\\:]+(\d{2,4})[|\s/?\\:]+(\d{2,4})[|\s/?\\:]+(\d{3,4})\b'
    match = re.search(pattern, raw_text)

    if not match:
        await message.reply(
            "<tg-emoji emoji-id=\"4956612582816351459\">❌</tg-emoji> <b>Invalid Card Format.</b>\n"
            "Please provide CC as <code>4242424242424242|05|27|123</code>",
            parse_mode="HTML"
        )
        return

    cc, mm, yy_raw, cvv = match.groups()

    if len(yy_raw) == 4:
        yy = yy_raw[2:]
    else:
        yy = yy_raw

    formatted_cc = f"{cc}|{mm}|{yy}|{cvv}"

    if not luhn_check(cc):
        await message.reply(
            "<tg-emoji emoji-id=\"4956612582816351459\">❌</tg-emoji> <b>Invalid Card</b>\n"
            "Your card number is incorrect.",
            parse_mode="HTML"
        )
        return

    current_credits = await asyncio.to_thread(get_user_credits, user_id)
    
    if current_credits is None or current_credits < 1:
        await message.reply(
            "<tg-emoji emoji-id=\"4956612582816351459\">❌</tg-emoji> <b>INSUFFICIENT CREDITS</b>\n\n"
            "YOU NEED AT LEAST <b>1 CREDIT</b> TO USE THIS GATE.\n"
            "USE /plan TO GET MORE.",
            parse_mode="HTML"
        )
        return

    plan_name = await get_user_plan_name(user_id)

    proc_msg = await message.reply(
        build_processing_caption(GATE_NAME, formatted_cc),
        parse_mode="HTML"
    )

    asyncio.create_task(
        process_b3_check(
            message, proc_msg, user, user_id, formatted_cc, cc, plan_name, site_key
        )
    )

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# BACKGROUND PROCESSOR
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def process_b3_check(message, proc_msg, user, user_id, formatted_cc, cc, plan_name, site_key=DEFAULT_SITE):
    check_started = time.time()
    try:
        await asyncio.to_thread(create_user, user_id, user.username)
    except Exception as e:
        logging.error(f"Error ensuring user exists: {e}")

    api_result = {"status": "ERROR", "response": "Unknown Error", "raw_status": "ERROR", "card": formatted_cc}

    # Blocking curl_cffi pipeline with proxy retries -> keep off the event loop.
    try:
        api_result = await asyncio.to_thread(run_braintree_check, formatted_cc, site_key)
    except Exception as e:
        logging.error(f"Braintree checker error: {e}")
        api_result["response"] = f"Connection Error: {str(e)}"
        api_result["status"] = "error"
        api_result["raw_status"] = "ERROR"

    try:
        bin_info = await get_bin_info(cc[:6])
    except Exception:
        bin_info = {}

    bin_scheme = bin_info.get("scheme", "N/A")
    bin_bank = bin_info.get("bank", "N/A")
    
    country_name = bin_info.get("country", "N/A")
    country_flag = bin_info.get("country_emoji", "")
    bin_country = f"{country_name} {country_flag}" if country_flag else country_name
    type = bin_info.get("type") or "N/A"

    CUSTOM_LIVE_EMOJI_ID = "4958610528588008305"
    CUSTOM_DEAD_EMOJI_ID = "4956612582816351459"
    
    # RAW field shows the human-readable gateway message returned by the
    # local braintree checker (CheckResult.message).
    api_raw_status = api_result.get("raw_status", "") or str(api_result.get("status", "")).upper()
    api_response_msg = str(api_result.get("response") or api_result.get("message") or "N/A")
    
    is_charged = False
    
    # Determine status based on raw_status field
    if api_raw_status == "APPROVED":
        status_state = "approved"
        is_charged = True
    elif api_raw_status == "DECLINED":
        status_state = "declined"
    elif api_raw_status == "LIVE":
        status_state = "approved"
        is_charged = True
    elif api_raw_status == "DEAD":
        status_state = "declined"
    elif api_raw_status == "ERROR":
        status_state = "error"
    else:
        # Fallback to status field for compatibility
        api_status = api_result.get("status", "").lower()
        if api_status == "approved":
            status_state = "approved"
            is_charged = True
        elif api_status == "declined":
            status_state = "declined"
        elif api_status == "live":
            status_state = "approved"
            is_charged = True
        elif api_status == "dead":
            status_state = "declined"
        elif api_status == "error":
            status_state = "error"
        else:
            status_state = "error"

    try:
        await update_user_stats(user_id, is_charged)
    except Exception as e:
        logging.error(f"Failed to update stats: {e}")

    try:
        current_credits = await asyncio.to_thread(get_user_credits, user_id)
        
        if current_credits is not None and current_credits > 0:
            new_balance = current_credits - 1
            await asyncio.to_thread(update_credits, user_id, new_balance)
            print(f"[CREDIT LOG B3] User {user_id} deducted 1 credit. Old: {current_credits} -> New: {new_balance}")
        else:
            print(f"[CREDIT LOG B3] User {user_id} has 0 credits. Skipping deduction (should have been blocked earlier).")
            
    except Exception as e:
        logging.error(f"Failed to deduct credits for user {user_id}: {e}")
        print(f"[ERROR] Credit deduction failed: {e}")

    # Forward approved hits to log channel (Shopify-style: GIF + canonical log caption)
    if is_charged:
        try:
            log_state = "approved" if api_raw_status == "LIVE" else "charged"
            log_user = f"{protect(build_user_link(user))} {plan_badge(str(plan_name))}"
            hit_caption = build_log_caption(
                state=log_state,
                gate=GATE_NAME,
                raw=api_response_msg,
                user=log_user,
            )
            reply_markup = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="𝐋𝐀𝐍𝐗𝐎 𝐂𝐇𝐊", url=BOT, style="primary",
                                      icon_custom_emoji_id="4958869558065627840")]
            ])
            await message.bot.send_animation(
                chat_id=B3_HIT_CHANNEL_ID,
                animation=await get_anime_gif(),
                caption=hit_caption,
                parse_mode="HTML",
                reply_markup=reply_markup,
            )
        except Exception as e:
            logging.error(f"Failed to send B3 hit message: {e}")

    user_link = build_user_link(user)
    dev_link = dev_badge()
    user_display = f"{user_link} {plan_badge(plan_name)}"
    
    elapsed = time.time() - check_started
    await trigger_whop_auto_hit(formatted_cc, GATE_NAME, is_charged)
    final_caption = build_caption(
        state=status_state,
        gate=GATE_NAME,
        raw=api_response_msg,
        card=formatted_cc,
        card_type=bin_info.get("type") or "N/A",
        scheme=bin_scheme,
        bank=bin_bank,
        country=bin_country,
        elapsed=elapsed,
        user=user_display,
        dev=dev_link,
    )

    gif_url = await get_anime_gif()

    try:
        try:
            await proc_msg.delete()
        except Exception:
            pass
        
        await message.reply_animation(
            animation=gif_url,
            caption=final_caption,
            parse_mode="HTML",
            disable_web_page_preview=True
        )
    except (TelegramForbiddenError, TelegramBadRequest) as e:
        logging.warning(f"[B3] Could not send GIF, falling back to text: {e}")
        try:
            await proc_msg.edit_text(
                text=final_caption,
                parse_mode="HTML",
                disable_web_page_preview=True
            )
        except Exception as edit_err:
            logging.error(f"Error editing message: {edit_err}")
            await message.reply(
                text=final_caption,
                parse_mode="HTML",
                disable_web_page_preview=True
            )
    except Exception as e:
        logging.error(f"Error sending result: {e}")
        try:
            await proc_msg.edit_text(
                text=final_caption,
                parse_mode="HTML",
                disable_web_page_preview=True
            )
        except Exception:
            await message.reply(
                text=final_caption,
                parse_mode="HTML",
                disable_web_page_preview=True
            )
