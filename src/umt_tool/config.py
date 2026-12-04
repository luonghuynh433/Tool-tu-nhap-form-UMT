"""Configuration and local user settings management."""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from dotenv import load_dotenv, set_key
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
SCREENSHOTS_DIR = DATA_DIR / "screenshots"
QUEUE_PATH = DATA_DIR / "queue.json"
SUBMISSIONS_PATH = DATA_DIR / "submissions.jsonl"
SETTINGS_PATH = DATA_DIR / "settings.json"
ENV_PATH = PROJECT_ROOT / ".env"

try:
    VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
except ZoneInfoNotFoundError:
    VN_TZ = timezone(timedelta(hours=7))


def ensure_data_dirs() -> None:
    """Create local data directories if they do not exist."""
    for d in (DATA_DIR, UPLOADS_DIR, SCREENSHOTS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def today_vn_str() -> str:
    """Return today's date in dd/mm/yyyy format in Vietnam timezone."""
    return datetime.now(VN_TZ).strftime("%d/%m/%Y")


class AppSettings(BaseModel):
    """User-configurable session defaults (stored locally, no secrets)."""

    ctv_name: str = Field(default="", description="Tên CTV nhập liệu mặc định")
    default_entry_date: str = Field(default="", description="Để trống để tự lấy ngày hôm nay")
    default_province: str = Field(default="", description="Tỉnh/TP mặc định cho đợt nhập")
    gemini_model: str = Field(default="gemini-4-hydrogen", description="Model Gemini sử dụng")
    browser_channel: str = Field(default="auto", description="auto | chromium | msedge | chrome")


def load_env_file() -> None:
    """Load environment variables from .env if present."""
    if ENV_PATH.exists():
        load_dotenv(ENV_PATH, override=False)


def get_gemini_api_key() -> str:
    """Return the configured Gemini API key from environment or .env."""
    load_env_file()
    return os.environ.get("GEMINI_API_KEY", "").strip()


def save_gemini_api_key(api_key: str) -> None:
    """Persist GEMINI_API_KEY to local .env file and current process env."""
    clean_key = api_key.strip()
    if not ENV_PATH.exists():
        ENV_PATH.write_text("", encoding="utf-8")
    set_key(str(ENV_PATH), "GEMINI_API_KEY", clean_key)
    os.environ["GEMINI_API_KEY"] = clean_key


def load_settings() -> AppSettings:
    """Load persisted settings, falling back to environment defaults."""
    ensure_data_dirs()
    load_env_file()
    if SETTINGS_PATH.exists():
        try:
            raw = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            return AppSettings.model_validate(raw)
        except Exception:
            pass
    return AppSettings(
        ctv_name=os.environ.get("UMT_DEFAULT_CTV_NAME", "").strip(),
        default_province=os.environ.get("UMT_DEFAULT_PROVINCE", "").strip(),
        gemini_model=os.environ.get("UMT_GEMINI_MODEL", "gemini-4-hydrogen").strip()
        or "gemini-4-hydrogen",
        browser_channel=os.environ.get("UMT_BROWSER_CHANNEL", "auto").strip() or "auto",
    )


def save_settings(settings: AppSettings) -> AppSettings:
    """Save settings to local JSON file."""
    ensure_data_dirs()
    SETTINGS_PATH.write_text(
        settings.model_dump_json(indent=2),
        encoding="utf-8",
    )
    return settings
