import aiohttp
import time

# Updated URL
BINLIST_URL = "https://bins.antipublic.cc/bins/{}"

_bin_session: aiohttp.ClientSession | None = None
_bin_cache: dict = {}
_BIN_CACHE_TTL = 3600  # 1 hour


def _get_bin_session() -> aiohttp.ClientSession:
    global _bin_session
    if _bin_session is None or _bin_session.closed:
        _bin_session = aiohttp.ClientSession()
    return _bin_session


async def close_bin_session():
    global _bin_session
    if _bin_session is not None and not _bin_session.closed:
        await _bin_session.close()
        _bin_session = None


async def get_bin_info(bin_number: str) -> dict:
    """
    Fetch BIN information from the antipublic.cc API with caching and shared session.
    """
    if not bin_number.isdigit() or len(bin_number) < 6:
        return {"error": "Invalid BIN. Must be at least 6 digits."}

    now = time.time()
    cached = _bin_cache.get(bin_number)
    if cached and now - cached["ts"] < _BIN_CACHE_TTL:
        return cached["data"]

    try:
        async with _get_bin_session().get(BINLIST_URL.format(bin_number), timeout=10) as resp:
            if resp.status == 429:
                return {"error": "Rate limit exceeded. Try again later."}
            if resp.status == 404:
                return {"error": "BIN not found."}
            if resp.status != 200:
                return {"error": f"API request failed (status {resp.status})"}

            data = await resp.json()

            result = {
                "bin": data.get("bin"),
                "length": "N/A",
                "luhn": "N/A",
                "scheme": data.get("brand"),
                "type": data.get("type"),
                "brand": data.get("level"),
                "bank": data.get("bank"),
                "bank_phone": "N/A",
                "bank_url": "N/A",
                "country": data.get("country_name"),
                "country_emoji": data.get("country_flag"),
            }

            _bin_cache[bin_number] = {"ts": now, "data": result}
            return result
    except Exception as e:
        return {"error": f"Exception: {str(e)}"}
