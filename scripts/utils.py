import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml
from dotenv import load_dotenv
from slugify import slugify

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = BASE_DIR / "config"
CONTENT_DIR = BASE_DIR / "content"
BLOG_DIR = BASE_DIR / "blog"
TEMPLATES_DIR = BLOG_DIR / "templates"
STATIC_DIR = BLOG_DIR / "static"
DIST_DIR = BLOG_DIR / "dist"
SOCIAL_QUEUE_DIR = BASE_DIR / "social_queue"

load_dotenv(BASE_DIR / ".env")


def load_json(path: Path) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_site_config() -> Dict[str, Any]:
    cfg = load_json(CONFIG_DIR / "site.json")
    if os.getenv("SITE_URL"):
        cfg["site_url"] = os.getenv("SITE_URL").rstrip("/")
    if os.getenv("ADSENSE_CLIENT_ID"):
        cfg["adsense_client_id"] = os.getenv("ADSENSE_CLIENT_ID")
    if os.getenv("GA_MEASUREMENT_ID"):
        cfg["ga_measurement_id"] = os.getenv("GA_MEASUREMENT_ID")
    return cfg


def load_affiliates() -> Dict[str, Any]:
    return load_json(CONFIG_DIR / "affiliates.json")


def load_keywords() -> Dict[str, Any]:
    return load_json(CONFIG_DIR / "keywords.json")


def save_keywords(data: Dict[str, Any]) -> None:
    save_json(CONFIG_DIR / "keywords.json", data)


def load_schedule() -> Dict[str, Any]:
    cfg = load_json(CONFIG_DIR / "schedule.json")
    env_push = os.getenv("AUTO_GIT_PUSH")
    if env_push is not None:
        cfg["auto_git_push"] = env_push.lower() == "true"
    return cfg


def make_slug(text: str) -> str:
    return slugify(text, max_length=72)


def parse_markdown_file(path: Path) -> Tuple[Dict[str, Any], str]:
    raw = path.read_text(encoding="utf-8")
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) >= 3:
            meta = yaml.safe_load(parts[1]) or {}
            body = parts[2].lstrip("\r\n")
            return meta, body
    return {}, raw


def write_markdown_file(path: Path, meta: Dict[str, Any], body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fm = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False).strip()
    content = f"---\n{fm}\n---\n\n{body.strip()}\n"
    path.write_text(content, encoding="utf-8")


def list_all_articles(status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    articles: List[Dict[str, Any]] = []
    for lang in ("id", "en"):
        lang_dir = CONTENT_DIR / lang
        if not lang_dir.exists():
            continue
        for md_file in sorted(lang_dir.glob("*.md")):
            meta, body = parse_markdown_file(md_file)
            status = str(meta.get("status", "draft")).lower()
            if status_filter and status != status_filter:
                continue
            words = len(re.findall(r"\b\w+\b", body))
            reading_time = max(1, round(words / 200))
            articles.append(
                {
                    "path": md_file,
                    "lang": meta.get("lang", lang),
                    "slug": meta.get("slug", md_file.stem),
                    "title": meta.get("title", md_file.stem.replace("-", " ").title()),
                    "description": meta.get("description", ""),
                    "keyword": meta.get("keyword", ""),
                    "category": meta.get("category", "AI Tools"),
                    "tags": meta.get("tags", []),
                    "affiliates": meta.get("affiliates", []),
                    "date": str(meta.get("date", datetime.now().strftime("%Y-%m-%d"))),
                    "updated_date": str(meta.get("updated_date", meta.get("date", ""))),
                    "status": status,
                    "meta": meta,
                    "body": body,
                    "word_count": words,
                    "reading_time": reading_time,
                }
            )
    articles.sort(key=lambda a: a["date"], reverse=True)
    return articles


def get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key_here":
        raise RuntimeError(
            "GEMINI_API_KEY belum diisi! Salin .env.example menjadi .env lalu masukkan Gemini API key Anda "
            "(gratis di https://aistudio.google.com/apikey)."
        )
    from google import genai

    return genai.Client(api_key=api_key)


def get_gemini_model() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
