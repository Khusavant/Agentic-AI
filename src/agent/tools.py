import webbrowser
import os
import subprocess
import requests
from datetime import datetime


# ── ddgs (formerly duckduckgo-search) — soft-import ─────────────────────────
try:
    from ddgs import DDGS
    _DDG_AVAILABLE = True
except ImportError:
    _DDG_AVAILABLE = False


# Common TLDs — if the site already has one, skip appending .com
_KNOWN_TLDS = {
    ".com", ".org", ".net", ".io", ".gov", ".edu",
    ".co", ".uk", ".in", ".ai", ".dev", ".app",
}


# ── Known-apps table — maps spoken/common names to their real Windows commands ─
# UWP / Microsoft Store apps can't be launched via os.startfile or PATH;
# they require "explorer.exe shell:AppsFolder\<PackageFamilyName>!<AppId>"
_KNOWN_APPS: dict[str, list[str]] = {
    # Media & Entertainment
    "spotify":        ["explorer.exe", "shell:AppsFolder\\SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify"],
    "netflix":        ["explorer.exe", "shell:AppsFolder\\4DF9E0F8.Netflix_mcm4njqhnhss8!Netflix"],
    "whatsapp":       ["explorer.exe", "shell:AppsFolder\\5319275A.WhatsAppDesktop_cv1g1gvanyjgm!WhatsAppDesktop"],
    "prime video":    ["explorer.exe", "shell:AppsFolder\\AmazonVideo.PrimeVideo_pwbj9vvecjh7j!AmazonVideo"],
    # Microsoft built-ins
    "calculator":     ["explorer.exe", "shell:AppsFolder\\Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"],
    "calendar":       ["explorer.exe", "shell:AppsFolder\\microsoft.windowscommunicationsapps_8wekyb3d8bbwe!microsoft.windowslive.calendar"],
    "mail":           ["explorer.exe", "shell:AppsFolder\\microsoft.windowscommunicationsapps_8wekyb3d8bbwe!microsoft.windowslive.mail"],
    "teams":          ["explorer.exe", "shell:AppsFolder\\MSTeams_8wekyb3d8bbwe!MSTeams"],
    "store":          ["explorer.exe", "shell:AppsFolder\\Microsoft.WindowsStore_8wekyb3d8bbwe!App"],
    "settings":       ["explorer.exe", "ms-settings:"],
    "task manager":   ["taskmgr.exe"],
    "file explorer":  ["explorer.exe"],
    "explorer":       ["explorer.exe"],
    # Common executables (spoken name ≠ binary name)
    "chrome":         ["chrome.exe"],
    "google chrome":  ["chrome.exe"],
    "firefox":        ["firefox.exe"],
    "edge":           ["msedge.exe"],
    "vs code":        ["code.exe"],
    "visual studio code": ["code.exe"],
    "notepad":        ["notepad.exe"],
    "paint":          ["mspaint.exe"],
    "word":           ["WINWORD.EXE"],
    "excel":          ["EXCEL.EXE"],
    "powerpoint":     ["POWERPNT.EXE"],
    "vlc":            ["vlc.exe"],
    "discord":        ["discord.exe"],
    "telegram":       ["telegram.exe"],
}


def open_app(app_name: str) -> str:
    """
    Open any application on Windows using a 3-stage strategy:
      1. Look up the spoken name in the known-apps table (handles UWP / Store apps)
      2. Try os.startfile  — works for anything with a registered file association
      3. Fallback: subprocess PATH lookup — finds CLI tools like 'code', 'git', etc.
    """
    key = app_name.strip().lower()

    # 1️⃣ Known-apps lookup — handles UWP / Store apps and name-alias mappings
    cmd = _KNOWN_APPS.get(key)
    if cmd:
        try:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return f"Opening {app_name}"
        except Exception:
            pass   # fall through to startfile

    # 2️⃣ Try os.startfile — works for installed apps with file associations
    try:
        os.startfile(app_name.strip())
        return f"Opening {app_name}"
    except (FileNotFoundError, OSError):
        pass

    # 3️⃣ Fallback: subprocess PATH lookup — shell=False prevents injection
    try:
        subprocess.Popen(
            [app_name.strip()],
            shell=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        return f"Opening {app_name}"
    except Exception as e:
        return f"Could not open {app_name}: {e}"



def open_website(site: str) -> str:
    """
    Open any website in the default browser.
    Handles bare names ('youtube' → 'https://youtube.com') and
    partial URLs ('youtube.com' → 'https://youtube.com').
    """
    site = site.strip().lower()

    # Remove any accidental leading protocol the user may have included
    for prefix in ("https://", "http://"):
        if site.startswith(prefix):
            site = site[len(prefix):]
            break

    # If there's no recognised TLD, append .com
    has_tld = any(site.endswith(tld) or f"{tld}/" in site for tld in _KNOWN_TLDS)
    if not has_tld:
        site = site + ".com"

    url = f"https://{site}"

    try:
        webbrowser.open(url)
        return f"Opening {site}"
    except Exception as e:
        return f"Could not open {site}: {e}"


def close_app(app_name: str) -> str:
    """
    Terminate a running application on Windows using taskkill.
    Accepts the app name with or without the .exe extension.
    """
    app_name = app_name.strip()

    # Normalise: ensure it ends with .exe for taskkill
    process = app_name if app_name.lower().endswith(".exe") else f"{app_name}.exe"

    try:
        result = subprocess.run(
            ["taskkill", "/im", process, "/f"],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            return f"Closing {app_name}"
        else:
            # taskkill prints its own error — surface it concisely
            error = result.stderr.strip() or result.stdout.strip()
            return f"Could not close {app_name}: {error}"
    except Exception as e:
        return f"Could not close {app_name}: {e}"


# ── New tools ─────────────────────────────────────────────────────────────────

def search_web(query: str) -> str:
    """Search the internet using DuckDuckGo and return the top result snippet."""
    if not _DDG_AVAILABLE:
        return "Web search is unavailable. Install duckduckgo-search to enable it."
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query.strip(), max_results=3))
        if results:
            # Only return the actual snippet text so the AI speaks clearly, not dict dumps
            snippet = results[0].get("body", "").strip()
            return f"{snippet[:450]}" if snippet else "Found a page, but no clear text snippet."
        return f"No search results found for '{query}'."
    except Exception as e:
        return f"Search failed: {e}"


def get_weather(city: str) -> str:
    """Get current weather — tries wttr.in first, falls back to Open-Meteo."""
    city = city.strip()

    # ── Primary: wttr.in ─────────────────────────────────────────────────────
    try:
        url  = f"https://wttr.in/{city.replace(' ', '+')}?format=j1"
        resp = requests.get(url, timeout=12)
        resp.raise_for_status()
        data = resp.json()
        curr     = data["current_condition"][0]
        desc     = curr["weatherDesc"][0]["value"]
        temp_c   = curr["temp_C"]
        feels_c  = curr["FeelsLikeC"]
        humidity = curr["humidity"]
        return f"In {city}: {desc}, {temp_c}°C, feels like {feels_c}°C, humidity {humidity}%."
    except Exception:
        pass   # fall through to Open-Meteo

    # ── Fallback: Open-Meteo (no API key, very fast) ──────────────────────────
    try:
        # Step 1 — geocode the city name to lat/lon
        geo = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1, "language": "en", "format": "json"},
            timeout=8,
        ).json()
        if not geo.get("results"):
            return f"Sorry, I couldn't find weather data for {city}."
        result   = geo["results"][0]
        lat, lon = result["latitude"], result["longitude"]
        name     = result.get("name", city)

        # Step 2 — get current weather
        wx = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat, "longitude": lon,
                "current_weather": "true",
                "hourly": "relativehumidity_2m",
                "forecast_days": 1,
            },
            timeout=8,
        ).json()
        cw   = wx["current_weather"]
        temp = cw["temperature"]
        wind = cw["windspeed"]
        wmo  = {0:"Clear sky",1:"Mainly clear",2:"Partly cloudy",3:"Overcast",
                45:"Fog",48:"Icy fog",51:"Light drizzle",61:"Light rain",
                63:"Moderate rain",65:"Heavy rain",71:"Light snow",80:"Rain showers",
                95:"Thunderstorm"}.get(int(cw["weathercode"]), "Mixed conditions")
        return f"In {name}: {wmo}, {temp}°C, wind {wind} km/h."

    except Exception as e:
        return f"Could not get weather for {city}: {e}"



def set_volume(level: str) -> str:
    """
    Set the Windows master volume precisely using pycaw (WASAPI/COM).
    Handles both old pycaw (GetSpeakers returns IMMDevice COM pointer with .Activate())
    and new pycaw (returns AudioDevice wrapper — use ._dev to reach the COM pointer).
    """
    try:
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
        from comtypes import CLSCTX_ALL

        level_int = max(0, min(100, int(float(level))))

        speakers = AudioUtilities.GetSpeakers()

        # Newer pycaw wraps the COM pointer → use ._dev; older exposes .Activate directly
        com_device = speakers._dev if hasattr(speakers, "_dev") else speakers
        interface  = com_device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volume     = interface.QueryInterface(IAudioEndpointVolume)
        volume.SetMasterVolumeLevelScalar(level_int / 100.0, None)

        return f"Volume set to {level_int}%."

    except Exception as e:
        return f"Could not set volume: {e}"


def create_note(text: str) -> str:
    """Save a note to the Desktop with a smart, topic-based filename."""
    try:
        import re as _re

        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        content = text.strip()

        # ── Extract a meaningful filename from the note content ────────────
        _STOP_WORDS = {
            "i", "me", "my", "we", "our", "you", "your", "he", "she", "it",
            "the", "a", "an", "and", "or", "but", "is", "are", "was", "were",
            "be", "been", "being", "have", "has", "had", "do", "does", "did",
            "to", "of", "in", "for", "on", "at", "by", "with", "from",
            "that", "this", "not", "so", "if", "as", "up", "out", "about",
            "will", "can", "just", "also", "very", "today", "tomorrow",
        }

        # Pull meaningful words (3+ chars, not stopwords)
        words = _re.findall(r"[a-zA-Z]{3,}", content)
        keywords = [w.capitalize() for w in words if w.lower() not in _STOP_WORDS]

        if keywords:
            # Take first 4 keywords for a concise but descriptive name
            name_part = "_".join(keywords[:4])
        else:
            name_part = f"Note_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        # Sanitize: remove any characters not safe for Windows filenames
        name_part = _re.sub(r'[<>:"/\\|?*]', '', name_part)[:60]  # cap at 60 chars
        filename = f"{name_part}.txt"

        path = os.path.join(desktop, filename)

        # If a note with this name already exists, append a short timestamp
        if os.path.exists(path):
            stamp = datetime.now().strftime('%H%M%S')
            filename = f"{name_part}_{stamp}.txt"
            path = os.path.join(desktop, filename)

        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Note saved to Desktop as {filename}."
    except Exception as e:
        return f"Could not save note: {e}"


def get_time(_: str = "") -> str:
    """Return the current local time in a natural spoken format."""
    now = datetime.now()
    # Format as "2:30 PM" using 12-hour clock
    return f"It's {now.strftime('%I:%M %p').lstrip('0')}."


def get_date(_: str = "") -> str:
    """Return today's date in a natural spoken format."""
    now = datetime.now()
    day = now.day
    suffix = (
        "th" if 11 <= day <= 13 else
        {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
    )
    # Changed from '%A, %B' to just '%B' to prevent "Today is Sunday, Sunday, March..."
    # 'Sunday, March 8th, 2026'
    return f"Today is {now.strftime('%A')}, {now.strftime('%B')} {day}{suffix}, {now.year}."


# ── Productivity Tools ─────────────────────────────────────────────────────────

def read_notes(_: str = "") -> str:
    """List the 5 most recent notes saved on the Desktop."""
    try:
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        notes = [
            f for f in os.listdir(desktop)
            if f.endswith(".txt") and not f.startswith("~")
        ]
        if not notes:
            return "No notes found on your Desktop."

        # Sort by modification time (newest first) and take top 5
        notes.sort(key=lambda f: os.path.getmtime(os.path.join(desktop, f)), reverse=True)
        top = notes[:5]
        listing = ", ".join(n.replace(".txt", "") for n in top)
        return f"Your recent notes: {listing}."
    except Exception as e:
        return f"Could not read notes: {e}"


def set_reminder(text: str) -> str:
    """
    Set a session-based reminder. The reminder will speak after the delay.
    Accepts text like '5 minutes call dentist' or just 'call dentist in 10 minutes'.
    For simplicity, defaults to 5 minutes if no time is specified.
    """
    import re as _re
    import threading

    # Try to extract "N minutes" from the text
    match = _re.search(r"(\d+)\s*(?:min(?:ute)?s?)", text, _re.IGNORECASE)
    if match:
        minutes = int(match.group(1))
        reminder_text = _re.sub(r"\d+\s*(?:min(?:ute)?s?)", "", text).strip()
    else:
        minutes = 5
        reminder_text = text.strip()

    if not reminder_text:
        reminder_text = "your reminder"

    def _fire():
        from src.audio.text_to_speech import speak
        from src.utils.logger import get_logger
        logger = get_logger(__name__)
        msg = f"Reminder: {reminder_text}"
        logger.info(msg)
        print(f"\n🔔 {msg}")
        speak(msg)

    timer = threading.Timer(minutes * 60, _fire)
    timer.daemon = True
    timer.start()

    return f"Reminder set for {minutes} minutes: {reminder_text}."


# ── Utility Tools ──────────────────────────────────────────────────────────────

def screenshot(_: str = "") -> str:
    """Capture a screenshot and save it to the Desktop."""
    try:
        from PIL import ImageGrab

        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        filename = f"Screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        path = os.path.join(desktop, filename)

        img = ImageGrab.grab()
        img.save(path, "PNG")

        return f"Screenshot saved to Desktop as {filename}."
    except ImportError:
        return "Screenshot failed: Pillow is not installed. Run: pip install Pillow"
    except Exception as e:
        return f"Could not take screenshot: {e}"


def clipboard_read(_: str = "") -> str:
    """Read the current text content of the Windows clipboard."""
    try:
        result = subprocess.run(
            ["powershell", "-Command", "Get-Clipboard"],
            capture_output=True, text=True, timeout=5
        )
        text = result.stdout.strip()
        if not text:
            return "Clipboard is empty."
        preview = text[:200]
        return f"Clipboard contains: {preview}"
    except Exception as e:
        return f"Could not read clipboard: {e}"


def clipboard_write(text: str) -> str:
    """Write text to the Windows clipboard."""
    try:
        content = text.strip()
        if not content:
            return "Nothing to copy — text was empty."

        subprocess.run(
            ["powershell", "-Command", f"Set-Clipboard -Value '{content}'"],
            capture_output=True, text=True, timeout=5
        )
        return f"Copied to clipboard: {content[:80]}"
    except Exception as e:
        return f"Could not write to clipboard: {e}"



