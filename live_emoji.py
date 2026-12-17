# ═══════════════════════════════════════════════════════════════════════════════
# live_emoji.py — Animated plan badges for card result UI  |  CHK X WIZ
# ═══════════════════════════════════════════════════════════════════════════════
#
# Each plan maps to a fixed animated (premium) Telegram emoji. Because the badge
# is derived from the plan key, a user keeps the SAME emoji for their whole
# session (their plan never changes mid-session).

PLAN_EMOJI_IDS = {
    "SWIFT": "5384277294116284331",
    "TURBO": "5303400229549135579",
    "NITRO": "6136464120779638846",
    "APEX":  "6154611916678369390",
    "OWNER": "5379869575338812919",
}

DEFAULT_EMOJI_ID = "5956561749070057536"

DEV_EMOJI_ID = "5260681660189408650"

# Feedback channel premium emojis
FEEDBACK_NEW_EMOJI_ID       = "5465465194056525619"  # 👍 NEW FEEDBACK
FEEDBACK_USER_EMOJI_ID      = "5445174334031166029"  # 😵 USER
FEEDBACK_ID_EMOJI_ID        = "5445358884480916784"  # 😎 ID
FEEDBACK_MESSAGE_EMOJI_ID   = "5445344161333015312"  # ⭐️ MESSAGE


# Every known spelling of a plan (keys + branded display names) maps to its key.
_ALIASES = {
    "swift":    "SWIFT",
    "SWig†":   "SWIFT",
    "Swif†":    "SWIFT",
    "ꕶᴡ𝖎ғ†":  "SWIFT",
    "turbo":    "TURBO",
    "TURBO":   "TURBO",
    "TurBs":    "TURBO",
    "Ƭᴜʀʙᴏ":   "TURBO",
    "ƭᴜʀʙᴏ":   "TURBO",
    "nitro":    "NITRO",
    "NITRO":   "NITRO",
    "Nitgo":   "NITRO",
    "apex":     "APEX",
    "APE✗":    "APEX",
    "owner":    "OWNER",
    "OoNER":   "OWNER",
    "trial":    "TRIAL",
}

_LOOKUP = {}
for _alias, _plan in _ALIASES.items():
    _LOOKUP[_alias] = _plan
    _LOOKUP[_alias.casefold()] = _plan


def plan_badge(plan_name) -> str:
    """Return an animated <tg-emoji> badge for the user's plan."""
    raw = str(plan_name or "").strip()
    plan = _LOOKUP.get(raw) or _LOOKUP.get(raw.casefold())
    eid = PLAN_EMOJI_IDS.get(plan, DEFAULT_EMOJI_ID)
    return f'<tg-emoji emoji-id="{eid}">💎</tg-emoji>'


def dev_badge() -> str:
    """Return the dev link with the animated trophy beside it."""
    return (
        '<a href="https://t.me/btcbuoy">STARKZ</a> '
        f'<tg-emoji emoji-id="{DEV_EMOJI_ID}">🏆</tg-emoji>'
    )