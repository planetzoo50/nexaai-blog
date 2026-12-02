import argparse
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from rich.console import Console

from scripts.seo_optimizer import audit_article
from scripts.utils import (
    CONTENT_DIR,
    get_gemini_client,
    get_gemini_model,
    list_all_articles,
    load_affiliates,
    load_keywords,
    make_slug,
    save_keywords,
    write_markdown_file,
)

console = Console()


def _build_article_prompt(
    keyword: str,
    lang: str,
    category: str,
    affiliate_keys: List[str],
    existing_links: List[Dict[str, str]],
) -> str:
    affiliates = load_affiliates()
    aff_hints = []
    for k in affiliate_keys:
        if k in affiliates:
            aff_hints.append(f"- Use shortcode [aff:{k}] when naturally mentioning {affiliates[k]['name']}")
    aff_block = "\n".join(aff_hints) if aff_hints else "No specific affiliate shortcodes required."

    links_block = "\n".join(
        f"- [{a['title']}]({a['slug']}.html)" for a in existing_links[:5]
    ) or "None yet."

    language_label = "Bahasa Indonesia yang natural, mengalir, dan informatif (tidak kaku seperti terjemahan mesin)" if lang == "id" else "clear, authoritative, human-sounding American English (concise, zero fluff)"

    return f"""You are a senior tech editor writing for an AI Tools & Technology blog in 2026.

Write a comprehensive, original, SEO-optimized blog article targeting:
- Target Keyword: "{keyword}"
- Category: {category}
- Language: {language_label}

STRICT QUALITY & SEO REQUIREMENTS:
1. Length: 1,200 to 1,800 words of genuinely useful, practical content.
2. Title: 45–64 characters, compelling, naturally includes the main keyword.
3. Meta Description: 130–155 characters, action-oriented, includes the main keyword.
4. Structure:
   - Engaging opening paragraph (hook + include target keyword within first 80 words).
   - At least 4–5 clear H2 (`##`) sections with supporting H3 (`###`) subsections.
   - Include at least ONE clean Markdown comparison or summary table (`| Column | ... |`).
   - Include practical pros, cons, pricing context, and real-world use cases (no generic filler like "In today's fast-paced digital world").
   - Include an H2 FAQ section (`## FAQ` or `## Pertanyaan yang Sering Diajukan`) with 3–4 direct Q&As.
   - End with a clear verdict / actionable next step.
5. Internal linking: Naturally link to 1–2 of these existing same-language articles using exact relative links:
{links_block}
6. Affiliate shortcodes (insert naturally where relevant):
{aff_block}

OUTPUT FORMAT:
Return ONLY a valid JSON object (no markdown fences) with these exact keys:
{{
  "title": "SEO title string",
  "description": "Meta description 130-155 chars",
  "tags": ["tag1", "tag2", "tag3", "tag4"],
  "body_markdown": "Full article in Markdown starting directly with the opening paragraph (DO NOT repeat the H1 title)"
}}
"""


def generate_single_article(
    keyword: str,
    lang: str = "id",
    category: str = "Review",
    affiliate_keys: Optional[List[str]] = None,
    status: str = "draft",
) -> Path:
    client = get_gemini_client()
    model = get_gemini_model()
    affiliate_keys = affiliate_keys or []

    all_articles = list_all_articles()
    existing_same_lang = [
        {"title": a["title"], "slug": a["slug"]}
        for a in all_articles
        if a["lang"] == lang and a["status"] == "published"
    ]

    prompt = _build_article_prompt(keyword, lang, category, affiliate_keys, existing_same_lang)
    console.print(f"[cyan]Menulis artikel ({lang.upper()}): '{keyword}' via {model}...[/cyan]")

    response = client.models.generate_content(model=model, contents=prompt)
    raw = (response.text or "").strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    data = json.loads(raw)
    title = str(data["title"]).strip()
    description = str(data["description"]).strip()
    tags = [str(t).strip() for t in data.get("tags", []) if str(t).strip()]
    body_md = str(data["body_markdown"]).strip()

    slug = make_slug(title)
    today = datetime.now().strftime("%Y-%m-%d")

    meta = {
        "title": title,
        "slug": slug,
        "lang": lang,
        "category": category,
        "keyword": keyword,
        "description": description,
        "tags": tags,
        "affiliates": affiliate_keys,
        "date": today,
        "updated_date": today,
        "status": status,
    }

    out_path = CONTENT_DIR / lang / f"{slug}.md"
    write_markdown_file(out_path, meta, body_md)

    # Audit SEO immediately
    updated_all = list_all_articles()
    created = next(a for a in updated_all if a["path"] == out_path)
    audit = audit_article(created, updated_all)

    console.print(f"[green]✓ Draft tersimpan:[/green] {out_path}")
    console.print(f"  Kata: {created['word_count']} | Skor SEO: [bold]{audit['score']}/100[/bold]")
    if audit["issues"]:
        console.print("  Catatan SEO:", "; ".join(audit["issues"]))
    return out_path


def generate_from_queue(count: int = 1, lang: Optional[str] = None) -> List[Path]:
    kw_data = load_keywords()
    keywords = kw_data.get("keywords", [])
    created_paths: List[Path] = []

    for item in keywords:
        if len(created_paths) >= count:
            break
        if item.get("status") != "pending":
            continue
        if lang and item.get("lang") != lang:
            continue

        out_path = generate_single_article(
            keyword=item["keyword"],
            lang=item.get("lang", "id"),
            category=item.get("category", "Review"),
            affiliate_keys=item.get("affiliates", []),
            status="draft",
        )
        item["status"] = "draft"
        item["slug"] = out_path.stem
        save_keywords(kw_data)
        created_paths.append(out_path)

    if not created_paths:
        console.print("[yellow]Tidak ada keyword 'pending' yang cocok di config/keywords.json. Jalankan keyword_research dulu.[/yellow]")
    return created_paths


def main():
    parser = argparse.ArgumentParser(description="Generate artikel SEO bilingual dengan Gemini API.")
    parser.add_argument("--count", type=int, default=1, help="Jumlah artikel dari antrean keywords.json")
    parser.add_argument("--lang", choices=["id", "en"], default=None, help="Filter bahasa antrean")
    parser.add_argument("--keyword", type=str, default=None, help="Generate langsung dari 1 keyword custom")
    parser.add_argument("--category", type=str, default="Review", help="Kategori untuk keyword custom")
    args = parser.parse_args()

    if args.keyword:
        generate_single_article(
            keyword=args.keyword,
            lang=args.lang or "id",
            category=args.category,
        )
    else:
        generate_from_queue(count=args.count, lang=args.lang)


if __name__ == "__main__":
    main()
