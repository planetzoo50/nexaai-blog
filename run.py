import argparse
import http.server
import socketserver
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.article_generator import generate_from_queue, generate_single_article
from scripts.auto_publish import run_auto_publish
from scripts.build_site import build_site
from scripts.keyword_research import ensure_keyword_queue, research_keywords
from scripts.review_cli import run_review_session
from scripts.seo_optimizer import run_seo_audit
from scripts.utils import DIST_DIR, list_all_articles, load_keywords

console = Console()


def show_status() -> None:
    articles = list_all_articles()
    published = [a for a in articles if a["status"] == "published"]
    approved = [a for a in articles if a["status"] == "approved"]
    drafts = [a for a in articles if a["status"] == "draft"]
    kw_pending = [k for k in load_keywords().get("keywords", []) if k.get("status") == "pending"]

    id_pub = sum(1 for a in published if a["lang"] == "id")
    en_pub = sum(1 for a in published if a["lang"] == "en")

    console.print(
        Panel(
            f"[bold cyan]AI Blog Otomatis — Dashboard[/bold cyan]\n\n"
            f"Published : [green]{len(published)}[/green] artikel (ID: {id_pub}, EN: {en_pub})\n"
            f"Approved  : [blue]{len(approved)}[/blue] artikel siap auto-publish\n"
            f"Drafts    : [yellow]{len(drafts)}[/yellow] artikel menunggu review\n"
            f"Keywords  : [magenta]{len(kw_pending)}[/magenta] keyword pending di antrean\n"
            f"Output    : {DIST_DIR}",
            title="Status Sistem",
        )
    )


def serve_local(port: int = 8080) -> None:
    if not DIST_DIR.exists() or not (DIST_DIR / "index.html").exists():
        build_site(verbose=True)

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(DIST_DIR), **kwargs)

    console.print(f"[green]Server preview berjalan di http://localhost:{port}[/green]")
    console.print("Tekan Ctrl+C untuk berhenti.")
    with socketserver.TCPServer(("", port), Handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            console.print("\n[yellow]Server dihentikan.[/yellow]")


def interactive_menu() -> None:
    while True:
        show_status()
        console.print(
            "\n[bold]Menu Utama:[/bold]\n"
            "  1. Build website static (HTML + Thumbnail + Sitemap + RSS)\n"
            "  2. Generate artikel baru dari antrean keyword (Gemini AI)\n"
            "  3. Riset keyword SEO baru (Gemini AI)\n"
            "  4. Audit & optimasi skor SEO semua artikel\n"
            "  5. Review harian draft (Approve / Publish / Hapus)\n"
            "  6. Auto-publish artikel yang sudah Approved\n"
            "  7. Preview website di browser lokal (localhost:8080)\n"
            "  0. Keluar\n"
        )
        choice = Prompt.ask("Pilih menu", choices=["0", "1", "2", "3", "4", "5", "6", "7"], default="1")
        try:
            if choice == "0":
                break
            elif choice == "1":
                build_site(verbose=True)
            elif choice == "2":
                cnt = int(Prompt.ask("Berapa artikel mau di-generate?", default="1"))
                generate_from_queue(count=cnt)
            elif choice == "3":
                topic = Prompt.ask("Topik induk riset keyword", default="AI tools productivity 2026")
                cnt = int(Prompt.ask("Jumlah keyword baru?", default="6"))
                research_keywords(topic=topic, lang="both", count=cnt)
            elif choice == "4":
                fix = Prompt.ask("Terapkan auto-fix SEO?", choices=["y", "n"], default="y") == "y"
                run_seo_audit(fix=fix)
            elif choice == "5":
                run_review_session()
            elif choice == "6":
                run_auto_publish()
            elif choice == "7":
                serve_local(8080)
        except Exception as exc:
            console.print(f"[red]Error: {exc}[/red]")


def main() -> None:
    parser = argparse.ArgumentParser(description="AI Blog Otomatis — Unified CLI")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("status", help="Tampilkan ringkasan status blog")
    sub.add_parser("build", help="Build static website ke blog/dist/")

    p_gen = sub.add_parser("generate", help="Generate artikel baru via Gemini API")
    p_gen.add_argument("--count", type=int, default=1)
    p_gen.add_argument("--lang", choices=["id", "en"], default=None)
    p_gen.add_argument("--keyword", type=str, default=None)
    p_gen.add_argument("--category", type=str, default="Review")

    p_kw = sub.add_parser("keywords", help="Riset keyword baru via Gemini API")
    p_kw.add_argument("--topic", default=None)
    p_kw.add_argument("--lang", choices=["id", "en", "both"], default="both")
    p_kw.add_argument("--count", type=int, default=6)
    p_kw.add_argument("--if-low", type=int, default=None)

    p_seo = sub.add_parser("seo", help="Audit & optimasi SEO")
    p_seo.add_argument("--fix", action="store_true")
    p_seo.add_argument("--status", choices=["draft", "approved", "published"], default=None)

    sub.add_parser("review", help="Review harian draft")

    p_pub = sub.add_parser("publish", help="Auto-publish artikel siap terbit")
    p_pub.add_argument("--limit", type=int, default=None)
    p_pub.add_argument("--force-drafts", action="store_true")
    p_pub.add_argument("--dry-run", action="store_true")

    p_srv = sub.add_parser("serve", help="Jalankan server preview lokal")
    p_srv.add_argument("--port", type=int, default=8080)

    args = parser.parse_args()

    if not args.command:
        interactive_menu()
        return

    if args.command == "status":
        show_status()
    elif args.command == "build":
        build_site(verbose=True)
    elif args.command == "generate":
        if args.keyword:
            generate_single_article(args.keyword, lang=args.lang or "id", category=args.category)
        else:
            generate_from_queue(count=args.count, lang=args.lang)
    elif args.command == "keywords":
        if args.if_low is not None:
            ensure_keyword_queue(min_pending=args.if_low, refill_count=args.count)
        elif args.topic:
            research_keywords(topic=args.topic, lang=args.lang, count=args.count)
        else:
            parser.error("Berikan --topic atau --if-low.")
    elif args.command == "seo":
        run_seo_audit(fix=args.fix, status_filter=args.status)
    elif args.command == "review":
        run_review_session()
    elif args.command == "publish":
        run_auto_publish(
            limit=args.limit,
            include_unapproved_drafts=args.force_drafts,
            dry_run=args.dry_run,
        )
    elif args.command == "serve":
        serve_local(port=args.port)


if __name__ == "__main__":
    main()
