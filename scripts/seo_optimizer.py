import argparse
import re
from pathlib import Path
from typing import Any, Dict, List

from rich.console import Console
from rich.table import Table

from scripts.utils import (
    list_all_articles,
    parse_markdown_file,
    write_markdown_file,
)

console = Console()


def audit_article(article: Dict[str, Any], all_articles: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Score an article 0-100 across key on-page SEO factors."""
    score = 0
    issues: List[str] = []
    passed: List[str] = []

    title = article["title"]
    desc = article["description"]
    keyword = (article.get("keyword") or "").strip().lower()
    body = article["body"]
    words = article["word_count"]

    # 1. Title length (15 pts)
    if 35 <= len(title) <= 68:
        score += 15
        passed.append(f"Panjang judul optimal ({len(title)} karakter)")
    else:
        issues.append(f"Panjang judul {len(title)} karakter (target ideal: 35–68 karakter)")

    # 2. Meta description length (15 pts)
    if 110 <= len(desc) <= 165:
        score += 15
        passed.append(f"Meta description optimal ({len(desc)} karakter)")
    else:
        issues.append(f"Meta description {len(desc)} karakter (target ideal: 110–165 karakter)")

    # 3. Word count (20 pts)
    if words >= 900:
        score += 20
        passed.append(f"Panjang konten kuat ({words} kata)")
    elif words >= 600:
        score += 12
        issues.append(f"Jumlah kata {words} (disarankan >= 900 kata untuk SEO kompetitif)")
    else:
        issues.append(f"Konten terlalu pendek ({words} kata, minimal 900 kata)")

    # 4. Heading structure H2 & H3 (15 pts)
    h2_count = len(re.findall(r"^##\s+", body, flags=re.MULTILINE))
    h3_count = len(re.findall(r"^###\s+", body, flags=re.MULTILINE))
    if h2_count >= 3:
        score += 15
        passed.append(f"Struktur heading baik ({h2_count} H2, {h3_count} H3)")
    else:
        issues.append(f"Heading H2 kurang ({h2_count} ditemukan, minimal 3 H2)")

    # 5. Keyword placement (15 pts)
    if keyword:
        key_tokens = [t for t in re.findall(r"\w+", keyword) if len(t) > 2]
        title_lower = title.lower()
        intro_lower = body[:600].lower()
        title_hits = sum(1 for t in key_tokens if t in title_lower)
        intro_hits = sum(1 for t in key_tokens if t in intro_lower)
        if key_tokens and (title_hits / len(key_tokens) >= 0.5) and (intro_hits / len(key_tokens) >= 0.4):
            score += 15
            passed.append("Keyword target muncul di judul & paragraf pembuka")
        else:
            score += 5
            issues.append("Keyword target kurang menonjol di judul atau 100 kata pertama")
    else:
        issues.append("Field 'keyword' di frontmatter kosong")

    # 6. Structured element: Table or FAQ (10 pts)
    has_table = bool(re.search(r"^\|.+\|$", body, flags=re.MULTILINE))
    has_faq = bool(re.search(r"(^##\s+.*faq|pertanyaan yang sering|frequently asked)", body, flags=re.IGNORECASE | re.MULTILINE))
    if has_table or has_faq:
        score += 10
        passed.append("Memiliki tabel perbandingan / bagian FAQ")
    else:
        issues.append("Tambahkan tabel perbandingan atau bagian FAQ untuk rich snippet")

    # 7. Internal links to same-language articles (10 pts)
    same_lang_slugs = {
        a["slug"] for a in all_articles if a["lang"] == article["lang"] and a["slug"] != article["slug"]
    }
    internal_hits = [s for s in same_lang_slugs if f"{s}.html" in body]
    if internal_hits:
        score += 10
        passed.append(f"Memiliki {len(internal_hits)} internal link")
    else:
        issues.append("Belum ada internal link ke artikel lain di bahasa yang sama")

    return {
        "article": article,
        "score": min(100, score),
        "issues": issues,
        "passed": passed,
    }


def auto_fix_article(article: Dict[str, Any], all_articles: List[Dict[str, Any]]) -> bool:
    """Auto-fix common SEO issues: trim meta description and append internal links if missing."""
    path: Path = article["path"]
    meta, body = parse_markdown_file(path)
    changed = False

    desc = str(meta.get("description", "")).strip()
    if len(desc) > 162:
        meta["description"] = desc[:157].rsplit(" ", 1)[0].rstrip(".,;:") + "..."
        changed = True

    same_lang = [
        a
        for a in all_articles
        if a["lang"] == article["lang"]
        and a["slug"] != article["slug"]
        and a["status"] == "published"
    ]
    already_linked = any(f"{a['slug']}.html" in body for a in same_lang)
    if not already_linked and same_lang:
        picks = sorted(
            same_lang,
            key=lambda a: (a["category"] == article["category"], a["date"]),
            reverse=True,
        )[:2]
        heading = "## Baca Juga" if article["lang"] == "id" else "## Further Reading"
        links_md = "\n".join(f"- [{p['title']}]({p['slug']}.html)" for p in picks)
        body = body.rstrip() + f"\n\n{heading}\n\n{links_md}\n"
        changed = True

    if changed:
        write_markdown_file(path, meta, body)
    return changed


def run_seo_audit(fix: bool = False, status_filter: str = None) -> List[Dict[str, Any]]:
    all_articles = list_all_articles()
    targets = [a for a in all_articles if not status_filter or a["status"] == status_filter]

    if fix:
        fixed_count = 0
        for art in targets:
            if auto_fix_article(art, all_articles):
                fixed_count += 1
        if fixed_count:
            console.print(f"[green]Auto-fix diterapkan ke {fixed_count} artikel.[/green]")
            all_articles = list_all_articles()
            targets = [a for a in all_articles if not status_filter or a["status"] == status_filter]

    results = [audit_article(a, all_articles) for a in targets]

    table = Table(title="SEO Audit Report", show_lines=True)
    table.add_column("Lang", width=5, justify="center")
    table.add_column("Status", width=10)
    table.add_column("Skor", width=7, justify="center")
    table.add_column("Kata", width=7, justify="right")
    table.add_column("Judul", max_width=44)
    table.add_column("Catatan Perbaikan", max_width=48)

    for res in results:
        art = res["article"]
        sc = res["score"]
        color = "green" if sc >= 85 else ("yellow" if sc >= 70 else "red")
        notes = "; ".join(res["issues"][:2]) if res["issues"] else "SEO optimal!"
        table.add_row(
            art["lang"].upper(),
            art["status"],
            f"[{color}]{sc}[/{color}]",
            str(art["word_count"]),
            art["title"][:44],
            notes,
        )

    console.print(table)
    return results


def main():
    parser = argparse.ArgumentParser(description="Audit & optimasi SEO artikel blog.")
    parser.add_argument("--fix", action="store_true", help="Otomatis perbaiki meta description & internal link")
    parser.add_argument("--status", choices=["draft", "approved", "published"], default=None)
    args = parser.parse_args()
    run_seo_audit(fix=args.fix, status_filter=args.status)


if __name__ == "__main__":
    main()
