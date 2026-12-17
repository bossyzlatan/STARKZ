"""Canonical result caption shared by every card-check gate.

Every gate renders the exact same layout so the bot output is identical
across commands — one status badge, one field order, one separator style.
"""

from html import escape

OWNER_LINK = "https://t.me/btcbuoy"
SEP = "━━━━━━━━━━━"

EMOJI_APPROVED = "4958610528588008305"
EMOJI_DECLINED = "4956612582816351459"
EMOJI_CHARGED = "5359719332542718652"
EMOJI_CARD = "5920055227133725805"
EMOJI_TIME = "5440621591387980068"
EMOJI_USER = "6028240037366207289"
EMOJI_DEV = "5429615084856969948"


def _text(value, default="N/A"):
    """Coerce a value into a safe display string."""
    if value is None:
        return default
    value = str(value).strip()
    return value or default


def status_badge(state: str) -> str:
    """Canonical status badge: CHARGED / APPROVED / DECLINED / ERROR."""
    state = _text(state, "error").lower()
    if state == "charged":
        return f'CHARGED <tg-emoji emoji-id="{EMOJI_CHARGED}">💎</tg-emoji>'
    if state == "approved":
        return f'APPROVED <tg-emoji emoji-id="{EMOJI_APPROVED}">✅</tg-emoji>'
    if state == "declined":
        return f'DECLINED <tg-emoji emoji-id="{EMOJI_DECLINED}">❌</tg-emoji>'
    return "ERROR / TIMEOUT ⚠️"


def build_caption(state, gate, raw, card, card_type, scheme, bank, country,
                  elapsed, user, dev) -> str:
    """Canonical card-result caption used by every gate."""
    return (
        f'<b><a href="{OWNER_LINK}">[⌭]</a> Status ➵ {status_badge(state)}</b>\n'
        f'<tg-emoji emoji-id="{EMOJI_CARD}">💳</tg-emoji>\n'
        f'⤷ <code>{escape(_text(card))}</code>\n'
        f'{SEP}\n'
        f'<b><a href="{OWNER_LINK}">⬢</a> GATE ➵ {escape(_text(gate))}</b>\n'
        f'<b><a href="{OWNER_LINK}">⬡</a> RAW ➵ {escape(_text(raw))}</b>\n'
        f'{SEP}\n'
        f'<b>TYPE ➵</b> <code>[ {escape(_text(card_type))} ]</code>\n'
        f'<b>INFO ➵</b> <code>{escape(_text(scheme))} - {escape(_text(bank))} - {escape(_text(country))}</code>\n'
        f'{SEP}\n'
        f'<tg-emoji emoji-id="{EMOJI_TIME}">🔜</tg-emoji> <b>➵ {float(elapsed):.2f}s</b>\n'
        f'<tg-emoji emoji-id="{EMOJI_USER}">👤</tg-emoji> <b>➵ {user}</b>\n'
        f'<tg-emoji emoji-id="{EMOJI_DEV}">🏴‍☠️</tg-emoji> <b>➵ {dev}</b>'
    )


def build_log_caption(state, gate, raw, user) -> str:
    """Compact log variant of the canonical caption (no card / bin / timer)."""
    return (
        f'<b><a href="{OWNER_LINK}">[⌭]</a> Status ➵ {status_badge(state)}</b>\n'
        f'{SEP}\n'
        f'<b><a href="{OWNER_LINK}">⬢</a> GATE ➵ {escape(_text(gate))}</b>\n'
        f'<b><a href="{OWNER_LINK}">⬡</a> RAW ➵ {escape(_text(raw))}</b>\n'
        f'{SEP}\n'
        f'<tg-emoji emoji-id="{EMOJI_USER}">👤</tg-emoji> <b>➵ {user}</b>'
    )


def build_processing_caption(gate, card) -> str:
    """Canonical "processing" message shown while a gate is running."""
    return (
        f'<b>PROCESSING...</b><tg-emoji emoji-id="6154603635981423575">⏳</tg-emoji>\n'
        f'<pre><code>{escape(_text(card))}</code></pre>\n'
        f'<b><a href="{OWNER_LINK}">⬢</a> GATE ➵ {escape(_text(gate))}</b>'
    )
