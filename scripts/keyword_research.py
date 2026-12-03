import argparse
import json
import re
from typing import List

from rich.console import Console
from rich.table import Table

from scripts.utils import (
    get_gemini_client,
    get_gemini_model,
    load_affiliates,
    load_keywords,
    save_keywords,
)

console = Console()


def research_keywords(topic: str, lang: str = "both", count: int = 8) -> List[dict]:
    """Use Gemini API to generate fresh, low-competition SEO keywords and append to config/keywords.json."""
    client = get_gemini_client()
    model = get_gemini_model()
    all_affs = load_affiliates()
    affiliates = [k for k, v in all_affs.items() if v.get("featured", True)] or list(all_affs.keys())
    existing_data = load_keywords()
    existing_set = {k["keyword"].strip().lower() for k in existing_data.get("keywords", [])}

    lang_instruction = (
        "50% in Bahasa Indonesia (lang: 'id') and 50% in English (lang: 'en')"
        if lang == "both"
        else f"all in {'Bahasa Indonesia (lang: id)' if lang == 'id' else 'English (lang: en)'}"
    )

    prompt = f"""You are an expert SEO strategist for a bilingual AI Tools & Technology blog in 2026.
Generate {count} high-potential, low-to-medium competition SEO blog article keywords related to: "{topic}".
Language split: {lang_instruction}.
Avoid duplicating any of these existing keywords: {list(existing_set)[:30]}.

Available affiliate keys to attach when relevant (pick 1 to 3 keys): {affiliates}.
Allowed categories: ["Listicle", "Comparison", "Review", "Tutorial", "Monetisasi"].

Return ONLY a valid JSON array (no markdown fences, no commentary) where each item has:
{{
  "keyword": "SEO article title/keyword phrase",
  "lang": "id" or "en",
  "category": "one of allowed categories",
  "intent": "informational" or "commercial",
  "affiliates": ["key1", "key2"]
}}
"""

    console.print(f"[cyan]Menjalankan riset keyword AI untuk topik '{topic}' ({model})...[/cyan]")
    response = client.models.generate_content(model=model, contents=prompt)
    raw = (response.text or "").strip()

    # Strip accidental markdown code fences
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    candidates = json.loads(raw)
    added = []
    for item in candidates:
        kw = str(item.get("keyword", "")).strip()
        if not kw or kw.lower() in existing_set:
            continue
        entry = {
            "keyword": kw,
            "lang": item.get("lang", "id") if item.get("lang") in ("id", "en") else "id",
            "category": item.get("category", "Review"),
            "intent": item.get("intent", "informational"),
            "affiliates": [a for a in item.get("affiliates", []) if a in affiliates],
            "status": "pending",
            "slug": "",
        }
        existing_data.setdefault("keywords", []).append(entry)
        existing_set.add(kw.lower())
        added.append(entry)

    save_keywords(existing_data)

    table = Table(title=f"Keyword Baru Ditambahkan ({len(added)})")
    table.add_column("Lang", width=5)
    table.add_column("Category", width=13)
    table.add_column("Keyword")
    table.add_column("Affiliates")
    for item in added:
        table.add_row(
            item["lang"].upper(),
            item["category"],
            item["keyword"],
            ", ".join(item["affiliates"]),
        )
    console.print(table)
    return added


AUTO_TOPICS = [
    "AI productivity tools for freelancers and creators 2026",
    "AI video and audio editing tools comparison 2026",
    "AI coding assistants and no-code app builders 2026",
    "AI writing, SEO, and marketing automation tools 2026",
    "Free AI tools for students, teachers, and small business 2026",
    "AI image design and presentation generators 2026",
]


def ensure_keyword_queue(min_pending: int = 3, refill_count: int = 6) -> List[dict]:
    """Auto-refill bilingual keywords if pending queue drops below min_pending."""
    existing_data = load_keywords()
    all_kws = existing_data.get("keywords", [])
    pending_count = sum(1 for k in all_kws if k.get("status") == "pending")
    if pending_count >= min_pending:
        console.print(f"[green]Antrean keyword masih cukup ({pending_count} pending >= {min_pending}).[/green]")
        return []
    topic = AUTO_TOPICS[len(all_kws) % len(AUTO_TOPICS)]
    console.print(f"[yellow]Antrean keyword menipis ({pending_count} pending). Auto-refill {refill_count} keyword...[/yellow]")
    return research_keywords(topic=topic, lang="both", count=refill_count)


def main():
    parser = argparse.ArgumentParser(description="Riset keyword SEO otomatis menggunakan Gemini API.")
    parser.add_argument("--topic", default=None, help="Topik induk (contoh: 'AI coding tools', 'AI video generator')")
    parser.add_argument("--lang", choices=["id", "en", "both"], default="both")
    parser.add_argument("--count", type=int, default=6, help="Jumlah keyword baru yang dicari")
    parser.add_argument("--if-low", type=int, default=None, help="Auto-refill hanya jika pending < angka ini")
    args = parser.parse_args()
    if args.if_low is not None:
        ensure_keyword_queue(min_pending=args.if_low, refill_count=args.count)
    elif args.topic:
        research_keywords(topic=args.topic, lang=args.lang, count=args.count)
    else:
        parser.error("Berikan --topic atau --if-low.")


if __name__ == "__main__":
    main()
