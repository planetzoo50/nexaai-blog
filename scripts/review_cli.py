from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

from scripts.build_site import build_site
from scripts.seo_optimizer import audit_article
from scripts.utils import list_all_articles, parse_markdown_file, write_markdown_file

console = Console()


def run_review_session() -> None:
    """Interactive 15-minute daily quality control dashboard for drafts."""
    all_articles = list_all_articles()
    drafts = [a for a in all_articles if a["status"] in ("draft", "approved")]

    if not drafts:
        console.print("[green]Tidak ada draft menunggu review! Semua artikel sudah terbit.[/green]")
        console.print("Tip: Jalankan [bold]python run.py generate --count 2[/bold] untuk membuat draft baru.")
        return

    table = Table(title="Antrean Review Artikel (Draft & Approved)")
    table.add_column("#", width=4, justify="right")
    table.add_column("Lang", width=5)
    table.add_column("Status", width=10)
    table.add_column("SEO", width=6, justify="center")
    table.add_column("Kata", width=6, justify="right")
    table.add_column("Judul")

    audits = []
    for idx, art in enumerate(drafts, start=1):
        aud = audit_article(art, all_articles)
        audits.append(aud)
        sc = aud["score"]
        color = "green" if sc >= 85 else ("yellow" if sc >= 70 else "red")
        table.add_row(
            str(idx),
            art["lang"].upper(),
            art["status"],
            f"[{color}]{sc}[/{color}]",
            str(art["word_count"]),
            art["title"],
        )

    console.print(table)

    while True:
        choice = Prompt.ask("\nPilih nomor artikel untuk review (atau 'q' untuk keluar)", default="q").strip()
        if choice.lower() == "q":
            break
        if not choice.isdigit() or not (1 <= int(choice) <= len(drafts)):
            console.print("[red]Nomor tidak valid.[/red]")
            continue

        idx = int(choice) - 1
        art = drafts[idx]
        aud = audits[idx]

        preview = art["body"][:700].strip() + ("\n..." if len(art["body"]) > 700 else "")
        issues_txt = "\n".join(f"- {i}" for i in aud["issues"]) if aud["issues"] else "Tidak ada masalah SEO!"

        console.print(
            Panel(
                f"[bold]{art['title']}[/bold]\n"
                f"File: {art['path']}\n"
                f"Meta: {art['description']}\n"
                f"Kata: {art['word_count']} | Skor SEO: {aud['score']}/100\n\n"
                f"[yellow]Catatan SEO:[/yellow]\n{issues_txt}\n\n"
                f"[cyan]Cuplikan Isi:[/cyan]\n{preview}",
                title=f"Review #{choice} ({art['lang'].upper()})",
            )
        )

        action = Prompt.ask(
            "Aksi",
            choices=["approve", "publish", "delete", "skip"],
            default="approve",
        )

        if action == "approve":
            meta, body = parse_markdown_file(art["path"])
            meta["status"] = "approved"
            write_markdown_file(art["path"], meta, body)
            art["status"] = "approved"
            console.print("[green]✓ Status diubah menjadi 'approved' (siap auto-publish).[/green]")
        elif action == "publish":
            meta, body = parse_markdown_file(art["path"])
            meta["status"] = "published"
            write_markdown_file(art["path"], meta, body)
            art["status"] = "published"
            build_site(verbose=True)
            console.print("[green]✓ Artikel langsung dipublikasikan & blog di-rebuild![/green]")
        elif action == "delete":
            art["path"].unlink(missing_ok=True)
            console.print("[red]✗ Draft dihapus.[/red]")


if __name__ == "__main__":
    run_review_session()
