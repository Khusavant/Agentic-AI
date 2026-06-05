import webbrowser
import os
import subprocess
import requests
from datetime import datetime


# ── duckduckgo-search — soft-import ─────────────────────────
try:
    from duckduckgo_search import DDGS
    _DDG_AVAILABLE = True
except ImportError:
    _DDG_AVAILABLE = False


# Common TLDs — if the site already has one, skip appending .com
_KNOWN_TLDS = {
    ".com", ".org", ".net", ".io", ".gov", ".edu",
    ".co", ".uk", ".in", ".ai", ".dev", ".app",
}


from src.utils.app_registry import get_app_command

def open_app(app_name: str) -> str:
    """
    Open any application on Windows or Linux using a multi-stage strategy.
    """
    import sys
    import shutil
    import os
    import subprocess
    key = app_name.strip().lower()

    if sys.platform == "win32":
        # 1️⃣ Known-apps lookup
        cmd = get_app_command(key, sys.platform)
        if cmd:
            # If it's not a UWP shell command, verify the executable exists
            if cmd[0].lower() != "explorer.exe" and not shutil.which(cmd[0]):
                return f"App '{app_name}' is not installed on your system. Should I open the website version instead?"
            try:
                subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return f"Opening {app_name}"
            except Exception:
                pass

        # 2️⃣ Try os.startfile
        try:
            os.startfile(app_name.strip())
            return f"Opening {app_name}"
        except (FileNotFoundError, OSError, AttributeError):
            pass

        # 3️⃣ Fallback: subprocess PATH lookup
        if shutil.which(app_name.strip()):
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
        else:
            return f"App '{app_name}' does not appear to be installed on your system. Should I open the website version instead?"
    else:
        # Linux
        cmd = get_app_command(key, sys.platform)
        if cmd:
            if not shutil.which(cmd[0]):
                return f"App '{app_name}' is not installed on your system. Should I open the website version instead?"
            try:
                subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return f"Opening {app_name}"
            except Exception:
                pass

        # Fallback 1: xdg-open for existing paths
        if os.path.exists(app_name.strip()):
            try:
                subprocess.Popen(["xdg-open", app_name.strip()], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return f"Opening {app_name}"
            except Exception:
                pass

        # Fallback 2: Direct path/command run
        if shutil.which(app_name.strip()):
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
        else:
            return f"App '{app_name}' does not appear to be installed on your system. Should I open the website version instead?"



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
    Terminate a running application. Supports Windows (taskkill) and Linux (pkill/killall).
    """
    import sys
    app_name = app_name.strip()

    if sys.platform == "win32":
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
                error = result.stderr.strip() or result.stdout.strip()
                return f"Could not close {app_name}: {error}"
        except Exception as e:
            return f"Could not close {app_name}: {e}"
    else:
        # Linux - try pkill -f, then fallback to killall
        try:
            # Map common names to actual processes if defined in known apps
            cmd_list = get_app_command(app_name.lower(), sys.platform)
            process_name = cmd_list[0] if cmd_list else app_name

            # Try pkill -f first (matches full process name/command line)
            result = subprocess.run(["pkill", "-f", process_name], capture_output=True, text=True)
            if result.returncode == 0:
                return f"Closing {app_name}"

            # Fallback to killall
            result = subprocess.run(["killall", process_name], capture_output=True, text=True)
            if result.returncode == 0:
                return f"Closing {app_name}"

            error = result.stderr.strip() or result.stdout.strip()
            return f"Could not close {app_name}: {error or 'process not found'}"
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


def search_youtube(query: str) -> str:
    """Open YouTube with a specific search query."""
    import urllib.parse
    query = query.strip()
    encoded_query = urllib.parse.quote_plus(query)
    url = f"https://www.youtube.com/results?search_query={encoded_query}"
    
    try:
        webbrowser.open(url)
        return f"Searching YouTube for {query}"
    except Exception as e:
        return f"Could not search YouTube: {e}"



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
    Set master volume. Supports Windows (via pycaw) and Linux (via wpctl/pactl/amixer).
    """
    import sys
    import subprocess

    try:
        level_int = max(0, min(100, int(float(level))))
    except (ValueError, TypeError):
        return f"Invalid volume level: {level}"

    if sys.platform == "win32":
        try:
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
            from comtypes import CLSCTX_ALL

            speakers = AudioUtilities.GetSpeakers()
            # Newer pycaw wraps the COM pointer → use ._dev; older exposes .Activate directly
            com_device = speakers._dev if hasattr(speakers, "_dev") else speakers
            interface  = com_device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume     = interface.QueryInterface(IAudioEndpointVolume)
            volume.SetMasterVolumeLevelScalar(level_int / 100.0, None)

            return f"Volume set to {level_int}%."
        except Exception as e:
            return f"Could not set volume: {e}"
    else:
        # Linux audio systems support (wpctl, pactl, amixer)
        errors = []
        try:
            # Modern default (PipeWire)
            level_float = level_int / 100.0
            result = subprocess.run(
                ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{level_float}"],
                capture_output=True, text=True
            )
            if result.returncode == 0:
                return f"Volume set to {level_int}%."
            errors.append(f"wpctl: {result.stderr.strip()}")
        except Exception as e:
            errors.append(f"wpctl failed: {e}")

        try:
            # PulseAudio fallback
            result = subprocess.run(
                ["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{level_int}%"],
                capture_output=True, text=True
            )
            if result.returncode == 0:
                return f"Volume set to {level_int}%."
            errors.append(f"pactl: {result.stderr.strip()}")
        except Exception as e:
            errors.append(f"pactl failed: {e}")

        try:
            # ALSA fallback
            result = subprocess.run(
                ["amixer", "set", "Master", f"{level_int}%"],
                capture_output=True, text=True
            )
            if result.returncode == 0:
                return f"Volume set to {level_int}%."
            errors.append(f"amixer: {result.stderr.strip()}")
        except Exception as e:
            errors.append(f"amixer failed: {e}")

        return f"Could not set volume. Details: {', '.join(errors)}"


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


def read_emails(_: str = "") -> str:
    """Connect via IMAP to read the 3 most recent unread emails."""
    import imaplib
    import email
    from email.header import decode_header
    
    email_user = os.getenv("EMAIL_ADDRESS")
    email_pass = os.getenv("EMAIL_PASSWORD")
    
    if not email_user or not email_pass:
        return "I cannot check your email. Please add EMAIL_ADDRESS and EMAIL_PASSWORD to your .env file."
        
    try:
        # Connect to Gmail's IMAP server (works for most Google accounts)
        # For non-Gmail, you'd need to adapt imap.gmail.com
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(email_user, email_pass)
        mail.select("inbox")

        # Search for all unread emails
        status, messages = mail.search(None, "UNSEEN")
        if status != "OK":
            return "Could not retrieve emails from inbox."
            
        email_ids = messages[0].split()
        if not email_ids:
            return "You have no unread emails."
            
        # Get the latest 3
        latest_ids = email_ids[-3:]
        latest_ids.reverse() # newest first
        
        results = []
        for e_id in latest_ids:
            res, msg_data = mail.fetch(e_id, "(RFC822)")
            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    
                    # Decode Subject
                    subject, encoding = decode_header(msg["Subject"])[0]
                    if isinstance(subject, bytes):
                        subject = subject.decode(encoding if encoding else "utf-8", errors="ignore")
                        
                    # Decode Sender
                    from_header, from_encoding = decode_header(msg.get("From"))[0]
                    if isinstance(from_header, bytes):
                        from_header = from_header.decode(from_encoding if from_encoding else "utf-8", errors="ignore")
                        
                    results.append(f"From {from_header}: {subject}")

        mail.logout()
        return "Your latest unread emails are: " + " | ".join(results)
        
    except Exception as e:
        return f"Failed to check emails: {e}"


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
    """Read the current text content of the clipboard."""
    import sys
    try:
        if sys.platform == "win32":
            result = subprocess.run(
                ["powershell", "-Command", "Get-Clipboard"],
                capture_output=True, text=True, timeout=5
            )
            text = result.stdout.strip()
            if not text:
                return "Clipboard is empty."
            preview = text[:200]
            return f"Clipboard contains: {preview}"
        else:
            # Linux xclip
            try:
                result = subprocess.run(
                    ["xclip", "-selection", "clipboard", "-o"],
                    capture_output=True, text=True, timeout=5
                )
                if result.returncode == 0:
                    text = result.stdout.strip()
                    if not text:
                        return "Clipboard is empty."
                    return f"Clipboard contains: {text[:200]}"
            except Exception:
                pass

            # Linux xsel fallback
            try:
                result = subprocess.run(
                    ["xsel", "--clipboard", "--output"],
                    capture_output=True, text=True, timeout=5
                )
                if result.returncode == 0:
                    text = result.stdout.strip()
                    if not text:
                        return "Clipboard is empty."
                    return f"Clipboard contains: {text[:200]}"
            except Exception:
                pass

            return "Could not read clipboard. Please install 'xclip' or 'xsel' on Linux."
    except Exception as e:
        return f"Could not read clipboard: {e}"


def clipboard_write(text: str) -> str:
    """Write text to the clipboard."""
    import sys
    try:
        content = text.strip()
        if not content:
            return "Nothing to copy — text was empty."

        if sys.platform == "win32":
            # Using single quotes inside powershell is risky if content contains quotes, but we preserve original logic.
            # Escaping single quotes for PowerShell: double them up.
            escaped_content = content.replace("'", "''")
            subprocess.run(
                ["powershell", "-Command", f"Set-Clipboard -Value '{escaped_content}'"],
                capture_output=True, text=True, timeout=5
            )
            return f"Copied to clipboard: {content[:80]}"
        else:
            # Linux xclip
            try:
                result = subprocess.run(
                    ["xclip", "-selection", "clipboard"],
                    input=content, capture_output=True, text=True, timeout=5
                )
                if result.returncode == 0:
                    return f"Copied to clipboard: {content[:80]}"
            except Exception:
                pass

            # Linux xsel fallback
            try:
                result = subprocess.run(
                    ["xsel", "--clipboard", "--input"],
                    input=content, capture_output=True, text=True, timeout=5
                )
                if result.returncode == 0:
                    return f"Copied to clipboard: {content[:80]}"
            except Exception:
                pass

            return "Could not write to clipboard. Please install 'xclip' or 'xsel' on Linux."
    except Exception as e:
        return f"Could not write to clipboard: {e}"



