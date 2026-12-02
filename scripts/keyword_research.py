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
    affiliates = list(load_affiliates().keys())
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


def main():
    parser = argparse.ArgumentParser(description="Riset keyword SEO otomatis menggunakan Gemini API.")
    parser.add_argument("--topic", required=True, help="Topik induk (contoh: 'AI coding tools', 'AI video generator')")
    parser.add_argument("--lang", choices=["id", "en", "both"], default="both")
    parser.add_argument("--count", type=int, default=6, help="Jumlah keyword baru yang dicari")
    args = parser.parse_args()
    research_keywords(topic=args.topic, lang=args.lang, count=args.count)


if __name__ == "__main__":
    main()
