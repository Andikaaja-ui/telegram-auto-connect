"""config.py — Baca kredensial Telegram dari environment / file .env.

Sumber (urutan prioritas):
  1. Environment variable: TELEGRAM_API_ID, TELEGRAM_API_HASH
     (opsional: TELEGRAM_PHONE untuk login pertama,
      TELEGRAM_2FA_PASSWORD untuk akun dengan verifikasi 2 langkah).
  2. File .env di folder yang sama dengan script ini
     (lihat .env.example). File .env MASUK .gitignore — jangan di-commit.

TIDAK ADA nilai kredensial yang di-hardcode di file ini.
Session Telethon disimpan di ~/.config/telegram-auto-connect/session.session
(BUKAN di dalam folder repo) dan dibuat dengan mode file 0600.
"""

import os
import stat
from pathlib import Path
from urllib.parse import urlparse

SESSION_DIR = Path.home() / ".config" / "telegram-auto-connect"
SESSION_NAME = "session"
_ENV_FILE = Path(__file__).resolve().parent / ".env"


class ConfigError(Exception):
    """Kredensial belum lengkap."""


def _load_dotenv():
    """Baca file .env sederhana (KEY=VALUE, abaikan komentar/# dan baris kosong).

    Variabel yang sudah ada di environment TIDAK ditimpa.
    """
    if not _ENV_FILE.exists():
        return
    for raw in _ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def get_api_credentials():
    """Kembalikan (api_id:int, api_hash:str). Error jelas kalau belum diset."""
    _load_dotenv()
    api_id_raw = os.environ.get("TELEGRAM_API_ID", "").strip()
    api_hash = os.environ.get("TELEGRAM_API_HASH", "").strip()
    if not api_id_raw or not api_hash:
        raise ConfigError(
            "TELEGRAM_API_ID / TELEGRAM_API_HASH belum diset.\n"
            "Isi file .env (lihat .env.example) atau set environment variable, "
            "lalu jalankan lagi. Cara dapat api_id/api_hash ada di README.md."
        )
    try:
        api_id = int(api_id_raw)
    except ValueError:
        raise ConfigError("TELEGRAM_API_ID harus angka (lihat https://my.telegram.org).")
    return api_id, api_hash


def get_proxy():
    """Kembalikan tuple proxy Telethon ("http", host, port, True, user, pass)
    atau None kalau tidak ada proxy yang dikonfigurasi.

    Sumber: TELEGRAM_PROXY dulu, kalau kosong pakai https_proxy/HTTP_PROXY
    dari environment (mis. proxy egress VM/server). Nilai proxy (termasuk
    password-nya) TIDAK PERNAH dicetak atau ditulis ke file — hanya dibaca
    dari environment saat proses jalan.
    """
    raw = (
        os.environ.get("TELEGRAM_PROXY")
        or os.environ.get("https_proxy")
        or os.environ.get("HTTPS_PROXY")
        or os.environ.get("HTTP_PROXY")
        or os.environ.get("http_proxy")
        or ""
    ).strip()
    if not raw:
        return None
    try:
        u = urlparse(raw)
    except ValueError:
        return None
    if not u.hostname or not u.port:
        return None
    return ("http", u.hostname, u.port, True, u.username, u.password)


def get_session_path():
    """Path file session; buat foldernya (0700) kalau belum ada."""
    SESSION_DIR.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(SESSION_DIR, 0o700)
    except OSError:
        pass
    return SESSION_DIR / SESSION_NAME


def secure_session_file():
    """Pastikan file session bermode 0600 (hanya pemilik yang bisa baca)."""
    session_file = SESSION_DIR / (SESSION_NAME + ".session")
    if session_file.exists():
        try:
            os.chmod(session_file, stat.S_IRUSR | stat.S_IWUSR)
        except OSError:
            pass
