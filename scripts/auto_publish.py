import argparse
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from rich.console import Console

from scripts.build_site import build_site
from scripts.seo_optimizer import audit_article, auto_fix_article
from scripts.utils import (
    BASE_DIR,
    SOCIAL_QUEUE_DIR,
    list_all_articles,
    load_keywords,
    load_schedule,
    load_site_config,
    parse_markdown_file,
    save_keywords,
    write_markdown_file,
)

console = Console()


def generate_social_snippets(article: Dict[str, Any], site: Dict[str, Any], schedule: Dict[str, Any]) -> Path:
    """Create ready-to-post social media captions (X/Twitter, LinkedIn, Facebook) for a published article."""
    SOCIAL_QUEUE_DIR.mkdir(parents=True, exist_ok=True)
    site_url = site["site_url"].rstrip("/")
    url = f"{site_url}/{article['lang']}/{article['slug']}.html"
    hashtags = " ".join(schedule.get("social_hashtags", {}).get(article["lang"], ["#AITools"]))

    if article["lang"] == "id":
        content = f"""# Social Media Snippets — {article['title']}
URL: {url}
Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}

## X / Twitter
🚀 Baru terbit: {article['title']}

{article['description']}

Baca lengkapnya di sini 👉 {url}

{hashtags}

## LinkedIn / Facebook
Sedang cari panduan praktis soal {article.get('keyword') or article['title']}?

Kami baru saja merilis ulasan lengkap: "{article['title']}" — lengkap dengan perbandingan fitur, kelebihan & kekurangan, serta rekomendasi terbaik untuk 2026.

Baca selengkapnya: {url}

{hashtags}
"""
    else:
        content = f"""# Social Media Snippets — {article['title']}
URL: {url}
Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}

## X / Twitter
🚀 New guide live: {article['title']}

{article['description']}

Read the full breakdown 👉 {url}

{hashtags}

## LinkedIn / Facebook
Looking for an honest breakdown of {article.get('keyword') or article['title']}?

We just published our latest guide: "{article['title']}" — covering key features, trade-offs, pricing context, and practical recommendations.

Full article: {url}

{hashtags}
"""

    out_file = SOCIAL_QUEUE_DIR / f"{article['date']}-{article['lang']}-{article['slug']}.md"
    out_file.write_text(content, encoding="utf-8")
    return out_file


def _update_keyword_status(slug: str, status: str) -> None:
    kw_data = load_keywords()
    changed = False
    for item in kw_data.get("keywords", []):
        if item.get("slug") == slug:
            item["status"] = status
            changed = True
    if changed:
        save_keywords(kw_data)


def _git_commit_and_push(published_titles: List[str]) -> None:
    try:
        msg = f"Auto-publish {len(published_titles)} article(s): {published_titles[0][:50]}"
        subprocess.run(["git", "add", "content/", "config/keywords.json"], cwd=BASE_DIR, check=True)
        subprocess.run(["git", "commit", "-m", msg], cwd=BASE_DIR, check=True)
        subprocess.run(["git", "push"], cwd=BASE_DIR, check=True)
        console.print("[green]✓ Git commit & push berhasil![/green]")
    except Exception as exc:
        console.print(f"[yellow]⚠ Git push dilewati/gagal: {exc}[/yellow]")


def run_auto_publish(
    limit: int = None,
    include_unapproved_drafts: bool = False,
    dry_run: bool = False,
) -> List[Dict[str, Any]]:
    schedule = load_schedule()
    site = load_site_config()

    posts_per_run = limit if limit is not None else int(schedule.get("posts_per_run", 1))
    require_approval = bool(schedule.get("require_human_approval", True)) and not include_unapproved_drafts
    min_score = int(schedule.get("min_seo_score_to_publish", 70))

    all_articles = list_all_articles()
    eligible_statuses = {"approved"} if require_approval else {"approved", "draft"}
    candidates = [a for a in all_articles if a["status"] in eligible_statuses]

    if not candidates:
        mode_note = "status 'approved'" if require_approval else "status 'draft'/'approved'"
        console.print(f"[yellow]Tidak ada artikel dengan {mode_note} yang siap dipublikasikan.[/yellow]")
        if require_approval:
            console.print("Tip: Jalankan [bold]python run.py review[/bold] untuk approve draft, atau gunakan [bold]--force-drafts[/bold].")
        return []

    published_now: List[Dict[str, Any]] = []
    today = datetime.now().strftime("%Y-%m-%d")

    for art in candidates:
        if len(published_now) >= posts_per_run:
            break

        # Auto-fix minor SEO issues before checking score
        if not dry_run:
            auto_fix_article(art, all_articles)
            all_articles = list_all_articles()
            art = next(a for a in all_articles if a["path"] == art["path"])

        audit = audit_article(art, all_articles)
        if audit["score"] < min_score:
            console.print(
                f"[yellow]Lewati '{art['title']}' — skor SEO {audit['score']} < minimum {min_score}.[/yellow]"
            )
            continue

        if dry_run:
            console.print(f"[cyan][DRY RUN] Akan publish:[/cyan] {art['title']} (SEO {audit['score']}/100)")
            published_now.append(art)
            continue

        meta, body = parse_markdown_file(art["path"])
        meta["status"] = "published"
        meta["date"] = today
        meta["updated_date"] = today
        write_markdown_file(art["path"], meta, body)
        _update_keyword_status(art["slug"], "published")

        art["status"] = "published"
        art["date"] = today
        published_now.append(art)

        if schedule.get("generate_social_posts", True):
            snip = generate_social_snippets(art, site, schedule)
            console.print(f"[green]✓ Published:[/green] {art['title']} (SEO {audit['score']}/100)")
            console.print(f"  Social snippets: {snip}")
        else:
            console.print(f"[green]✓ Published:[/green] {art['title']} (SEO {audit['score']}/100)")

    if published_now and not dry_run:
        if schedule.get("auto_rebuild_site", True):
            build_site(verbose=True)
        if schedule.get("auto_git_push", False):
            _git_commit_and_push([p["title"] for p in published_now])

    return published_now


def main():
    parser = argparse.ArgumentParser(description="Auto-publish artikel yang sudah siap + rebuild website.")
    parser.add_argument("--limit", type=int, default=None, help="Maksimal artikel yang di-publish per eksekusi")
    parser.add_argument("--force-drafts", action="store_true", help="Publish juga draft tanpa approval manual")
    parser.add_argument("--dry-run", action="store_true", help="Simulasi tanpa mengubah file")
    args = parser.parse_args()
    run_auto_publish(
        limit=args.limit,
        include_unapproved_drafts=args.force_drafts,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()
