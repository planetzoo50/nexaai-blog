import json
import re
import shutil
import textwrap
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple
from xml.sax.saxutils import escape as xml_escape

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markdown_it import MarkdownIt
from PIL import Image, ImageDraw, ImageFont

from scripts.utils import (
    BLOG_DIR,
    DIST_DIR,
    STATIC_DIR,
    TEMPLATES_DIR,
    list_all_articles,
    load_affiliates,
    load_site_config,
    make_slug,
)

CATEGORY_PALETTES = {
    "listicle": ((15, 23, 42), (37, 99, 235)),
    "comparison": ((30, 27, 75), (124, 58, 237)),
    "review": ((6, 78, 59), (16, 185, 129)),
    "tutorial": ((124, 45, 18), (234, 88, 12)),
    "monetisasi": ((17, 24, 39), (5, 150, 105)),
    "default": ((15, 23, 42), (59, 130, 246)),
}


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for font_path in candidates:
        if Path(font_path).exists():
            try:
                return ImageFont.truetype(font_path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def generate_thumbnail(
    output_path: Path,
    title: str,
    category: str,
    lang: str,
    site_name: str,
) -> None:
    """Generate a crisp 1200x630 OpenGraph & featured thumbnail locally via Pillow."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    w, h = 1200, 630
    c1, c2 = CATEGORY_PALETTES.get(category.lower(), CATEGORY_PALETTES["default"])

    img = Image.new("RGB", (w, h), c1)
    draw = ImageDraw.Draw(img)

    # Vertical/diagonal gradient blend
    for y in range(h):
        ratio = y / h
        r = int(c1[0] * (1 - ratio * 0.55) + c2[0] * (ratio * 0.55))
        g = int(c1[1] * (1 - ratio * 0.55) + c2[1] * (ratio * 0.55))
        b = int(c1[2] * (1 - ratio * 0.55) + c2[2] * (ratio * 0.55))
        draw.line([(0, y), (w, y)], fill=(r, g, b))

    # Decorative geometric glow circles
    draw.ellipse((860, -120, 1340, 360), fill=tuple(min(255, c + 24) for c in c2))
    draw.ellipse((-120, 420, 320, 820), fill=tuple(max(0, c - 12) for c in c2))

    # Border frame
    draw.rounded_rectangle((36, 36, w - 36, h - 36), radius=24, outline=(255, 255, 255), width=2)

    font_badge = _load_font(26, bold=True)
    font_title = _load_font(56, bold=True)
    font_footer = _load_font(28, bold=False)

    # Category pill
    badge_text = f"{category.upper()}  •  {'INDONESIA' if lang == 'id' else 'ENGLISH'}"
    bbox = draw.textbbox((0, 0), badge_text, font=font_badge)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    bw = text_w + 48
    bh = text_h + 26
    draw.rounded_rectangle((84, 88, 84 + bw, 88 + bh), radius=14, fill=(255, 255, 255))
    draw.text((84 + (bw - text_w) // 2 - bbox[0], 88 + (bh - text_h) // 2 - bbox[1]), badge_text, fill=c1, font=font_badge)

    # Title wrapped neatly
    wrapped = textwrap.wrap(title, width=32)[:4]
    y_cursor = 185
    for line in wrapped:
        draw.text((84, y_cursor), line, fill=(255, 255, 255), font=font_title)
        y_cursor += 72

    # Footer brand line
    draw.line((84, h - 110, w - 84, h - 110), fill=(255, 255, 255), width=1)
    draw.text((84, h - 90), f"{site_name}  |  AI Tools Reviews & Guides", fill=(226, 232, 240), font=font_footer)

    img.save(output_path, format="PNG", optimize=True)


def render_markdown_with_toc(md_text: str, affiliates: Dict[str, Any]) -> Tuple[str, List[Dict[str, Any]]]:
    """Render Markdown to HTML, inject heading IDs for TOC, and resolve [aff:key] shortcodes."""

    def _replace_aff(match: re.Match) -> str:
        key = match.group(1).strip().lower()
        tool = affiliates.get(key)
        if not tool:
            return match.group(0)
        return f'<a href="{tool["url"]}" target="_blank" rel="nofollow sponsored noopener">{tool["name"]}</a>'

    processed_md = re.sub(r"\[aff:([a-zA-Z0-9_-]+)\]", _replace_aff, md_text)

    md = MarkdownIt("commonmark", {"html": True, "linkify": True, "typographer": True}).enable("table")
    html = md.render(processed_md)

    toc: List[Dict[str, Any]] = []
    used_ids: Dict[str, int] = {}

    def _add_heading_id(match: re.Match) -> str:
        level = int(match.group(1))
        inner_html = match.group(2)
        plain_text = re.sub(r"<[^>]+>", "", inner_html).strip()
        hid = make_slug(plain_text) or f"section-{len(toc) + 1}"
        if hid in used_ids:
            used_ids[hid] += 1
            hid = f"{hid}-{used_ids[hid]}"
        else:
            used_ids[hid] = 1
        toc.append({"level": level, "id": hid, "text": plain_text})
        return f'<h{level} id="{hid}">{inner_html}</h{level}>'

    html = re.sub(r"<h([23])>(.*?)</h\1>", _add_heading_id, html, flags=re.DOTALL)
    return html, toc


def build_legal_pages(env: Environment, site: Dict[str, Any], year: int) -> None:
    """Generate mandatory trust & legal pages required for Google AdSense approval."""
    page_tpl = env.get_template("page.html")
    site_url = site["site_url"].rstrip("/")
    email = site.get("contact_email", "hello@example.com")
    name = site["name"]

    pages = [
        (
            "about.html",
            "about",
            f"About {name}",
            f"Learn about {name}, our AI testing methodology, editorial standards, and bilingual mission.",
            f"""
            <p><strong>{name}</strong> adalah publikasi teknologi bilingual (Bahasa Indonesia &amp; English) yang berfokus pada review jujur, perbandingan objektif, dan tutorial praktis seputar <em>AI Tools &amp; Automation</em>.</p>
            <h2>Misi Kami / Our Mission</h2>
            <p>Dunia kecerdasan buatan berkembang sangat cepat setiap minggu. Misi kami adalah membantu kreator, freelancer, pelajar, dan pemilik bisnis menemukan AI tools terbaik yang benar-benar menghemat waktu dan menghasilkan nilai nyata — tanpa hype berlebihan.</p>
            <h2>Standar Editorial</h2>
            <ul>
              <li>Setiap artikel melalui proses riset terstruktur dan peninjauan editorial manusia sebelum dipublikasikan.</li>
              <li>Kami selalu mencantumkan kelebihan, kekurangan, serta kisaran harga secara transparan.</li>
              <li>Panduan kami diperbarui secara berkala mengikuti rilis fitur terbaru.</li>
            </ul>
            """,
        ),
        (
            "contact.html",
            "contact",
            f"Contact {name}",
            f"Get in touch with {name} for partnerships, tool submissions, corrections, or advertising.",
            f"""
            <p>Punya pertanyaan, saran AI tool untuk kami review, koreksi artikel, atau penawaran kerja sama sponsorship?</p>
            <h2>Hubungi Kami / Get in Touch</h2>
            <ul>
              <li><strong>Email Editorial &amp; Partnership:</strong> <a href="mailto:{email}">{email}</a></li>
              <li><strong>Waktu Respon:</strong> 1–2 hari kerja (Senin–Jumat)</li>
            </ul>
            <p>Untuk pengajuan review produk AI, sertakan nama produk, situs resmi, ringkasan fitur utama, dan akun demo (jika tersedia).</p>
            """,
        ),
        (
            "privacy-policy.html",
            "privacy",
            "Privacy Policy",
            f"Privacy Policy for {name} covering cookies, Google AdSense, Google Analytics, and user data.",
            f"""
            <p><em>Last updated: {datetime.now().strftime('%B %d, %Y')}</em></p>
            <p>At <strong>{name}</strong> ({site_url}), the privacy of our visitors is extremely important to us. This Privacy Policy outlines the types of information collected and how we use it.</p>
            <h2>1. Log Files &amp; Analytics</h2>
            <p>We may use analytics tools such as Google Analytics to understand aggregate visitor behavior (pages visited, reading duration, device type) in order to improve our content quality.</p>
            <h2>2. Cookies &amp; Google AdSense</h2>
            <p>Third-party vendors, including Google, use cookies to serve ads based on a user's prior visits to this website or other websites. Users may opt out of personalized advertising by visiting <a href="https://www.google.com/settings/ads" target="_blank" rel="noopener">Google Ads Settings</a>.</p>
            <h2>3. External &amp; Affiliate Links</h2>
            <p>Our articles contain links to third-party AI software websites. We are not responsible for the privacy practices of external websites.</p>
            <h2>4. Contact</h2>
            <p>If you have any questions about this Privacy Policy, please contact us at <a href="mailto:{email}">{email}</a>.</p>
            """,
        ),
        (
            "affiliate-disclosure.html",
            "disclosure",
            "Affiliate Disclosure",
            f"Transparency statement regarding affiliate links and partnerships on {name}.",
            f"""
            <p><strong>{name}</strong> berpartisipasi dalam berbagai program pemasaran afiliasi (affiliate marketing) dengan penyedia perangkat lunak dan AI tools.</p>
            <h2>Apa Artinya Bagi Anda?</h2>
            <p>Beberapa tautan menuju produk AI di situs ini adalah tautan afiliasi. Jika Anda mengklik tautan tersebut dan mendaftar atau membeli paket berbayar, kami mungkin menerima komisi <strong>tanpa biaya tambahan apa pun bagi Anda</strong>.</p>
            <h2>Independensi Review</h2>
            <p>Komisi afiliasi membantu kami menjaga situs ini tetap gratis dan terus memperbarui riset kami. Namun, opini, kelebihan, kekurangan, serta peringkat dalam setiap artikel tetap didasarkan pada evaluasi objektif dan pengalaman penggunaan.</p>
            """,
        ),
    ]

    for filename, nav_key, heading, desc, body_html in pages:
        html = page_tpl.render(
            site=site,
            lang="en",
            root_prefix="",
            active_nav=nav_key,
            page_title=f"{heading} | {site['name']}",
            meta_description=desc,
            canonical_url=f"{site_url}/{filename}",
            og_image=f"{site_url}/static/images/og-default.png",
            heading=heading,
            body_html=body_html,
            current_year=year,
        )
        (DIST_DIR / filename).write_text(html, encoding="utf-8")


def write_rss_feed(posts: List[Dict[str, Any]], lang: str, site: Dict[str, Any], out_path: Path) -> None:
    site_url = site["site_url"].rstrip("/")
    title = f"{site['name']} ({'Indonesia' if lang == 'id' else 'English'})"
    desc = site["tagline_id"] if lang == "id" else site["tagline_en"]
    now_rfc = format_datetime(datetime.now(timezone.utc))

    items_xml = []
    for p in posts[:25]:
        link = f"{site_url}/{p['lang']}/{p['slug']}.html"
        try:
            dt = datetime.strptime(p["date"][:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
            pub_date = format_datetime(dt)
        except Exception:
            pub_date = now_rfc
        items_xml.append(
            f"""    <item>
      <title>{xml_escape(p['title'])}</title>
      <link>{xml_escape(link)}</link>
      <guid>{xml_escape(link)}</guid>
      <pubDate>{pub_date}</pubDate>
      <description>{xml_escape(p['description'])}</description>
    </item>"""
        )

    rss = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>{xml_escape(title)}</title>
    <link>{xml_escape(site_url)}/{lang}/index.html</link>
    <description>{xml_escape(desc)}</description>
    <language>{'id-ID' if lang == 'id' else 'en-US'}</language>
    <lastBuildDate>{now_rfc}</lastBuildDate>
{chr(10).join(items_xml)}
  </channel>
</rss>
"""
    out_path.write_text(rss, encoding="utf-8")


def write_sitemap(posts: List[Dict[str, Any]], site: Dict[str, Any], out_path: Path) -> None:
    site_url = site["site_url"].rstrip("/")
    today = datetime.now().strftime("%Y-%m-%d")
    static_urls = [
        (f"{site_url}/index.html", today, "daily", "1.0"),
        (f"{site_url}/id/index.html", today, "daily", "0.9"),
        (f"{site_url}/en/index.html", today, "daily", "0.9"),
        (f"{site_url}/about.html", today, "monthly", "0.5"),
        (f"{site_url}/contact.html", today, "monthly", "0.5"),
        (f"{site_url}/privacy-policy.html", today, "yearly", "0.3"),
        (f"{site_url}/affiliate-disclosure.html", today, "yearly", "0.3"),
    ]

    entries = []
    for loc, lastmod, freq, prio in static_urls:
        entries.append(
            f"  <url><loc>{xml_escape(loc)}</loc><lastmod>{lastmod}</lastmod><changefreq>{freq}</changefreq><priority>{prio}</priority></url>"
        )

    for p in posts:
        loc = f"{site_url}/{p['lang']}/{p['slug']}.html"
        lastmod = (p.get("updated_date") or p["date"])[:10]
        entries.append(
            f"  <url><loc>{xml_escape(loc)}</loc><lastmod>{lastmod}</lastmod><changefreq>weekly</changefreq><priority>0.8</priority></url>"
        )

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(entries)
        + "\n</urlset>\n"
    )
    out_path.write_text(xml, encoding="utf-8")


def build_site(verbose: bool = True) -> Dict[str, Any]:
    site = load_site_config()
    affiliates = load_affiliates()
    site_url = site["site_url"].rstrip("/")
    year = datetime.now().year

    # Clean & prepare output directory
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    (DIST_DIR / "id").mkdir(parents=True, exist_ok=True)
    (DIST_DIR / "en").mkdir(parents=True, exist_ok=True)

    # Copy static assets
    dist_static = DIST_DIR / "static"
    if STATIC_DIR.exists():
        shutil.copytree(STATIC_DIR, dist_static)
    (dist_static / "images" / "generated").mkdir(parents=True, exist_ok=True)

    # Copy root-level public files (e.g. Google verification HTML, ads.txt, CNAME)
    public_dir = BLOG_DIR / "public"
    if public_dir.exists():
        for pub_file in public_dir.iterdir():
            if pub_file.is_file():
                shutil.copy2(pub_file, DIST_DIR / pub_file.name)

    # Default OG image
    default_og = dist_static / "images" / "og-default.png"
    generate_thumbnail(
        default_og,
        site["hero_title"],
        "AI Tools",
        "en",
        site["name"],
    )

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
    )

    published = list_all_articles(status_filter="published")
    rendered_posts: List[Dict[str, Any]] = []

    for post in published:
        thumb_rel = f"static/images/generated/{post['lang']}-{post['slug']}.png"
        generate_thumbnail(
            DIST_DIR / thumb_rel,
            post["title"],
            post["category"],
            post["lang"],
            site["name"],
        )

        html_content, toc = render_markdown_with_toc(post["body"], affiliates)
        aff_cards = [affiliates[k] for k in post.get("affiliates", []) if k in affiliates]

        rendered_posts.append(
            {
                **post,
                "thumbnail": thumb_rel,
                "html_content": html_content,
                "toc": toc,
                "affiliate_cards": aff_cards,
            }
        )

    id_posts = [p for p in rendered_posts if p["lang"] == "id"]
    en_posts = [p for p in rendered_posts if p["lang"] == "en"]

    # 1. Homepage
    index_tpl = env.get_template("index.html")
    home_json_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": site["name"],
            "url": site_url,
            "description": site["hero_subtitle"],
        },
        ensure_ascii=False,
        indent=2,
    )
    featured_affiliates = {k: v for k, v in affiliates.items() if v.get("featured", True)}

    home_html = index_tpl.render(
        site=site,
        lang=site.get("default_lang", "id"),
        root_prefix="",
        active_nav="home",
        page_title=f"{site['name']} — AI Tools Reviews, Comparisons & Guides (ID & EN)",
        meta_description=site["hero_subtitle"],
        canonical_url=f"{site_url}/index.html",
        og_image=f"{site_url}/static/images/og-default.png",
        json_ld=home_json_ld,
        all_posts=rendered_posts,
        featured_posts=rendered_posts[:6],
        id_posts=id_posts,
        en_posts=en_posts,
        affiliates=featured_affiliates,
        current_year=year,
    )
    (DIST_DIR / "index.html").write_text(home_html, encoding="utf-8")

    # 2. Language Hub Pages (/id/index.html & /en/index.html)
    lang_tpl = env.get_template("lang_index.html")
    for lang_code, posts_list in (("id", id_posts), ("en", en_posts)):
        categories = sorted({p["category"] for p in posts_list})
        hub_html = lang_tpl.render(
            site=site,
            lang=lang_code,
            root_prefix="../",
            active_nav=lang_code,
            page_title=f"{'Artikel AI Indonesia' if lang_code == 'id' else 'AI Tools English Guides'} | {site['name']}",
            meta_description=site["tagline_id"] if lang_code == "id" else site["tagline_en"],
            canonical_url=f"{site_url}/{lang_code}/index.html",
            og_image=f"{site_url}/static/images/og-default.png",
            posts=posts_list,
            categories=categories,
            current_year=year,
        )
        (DIST_DIR / lang_code / "index.html").write_text(hub_html, encoding="utf-8")

    # 3. Individual Article Pages
    article_tpl = env.get_template("article.html")
    for post in rendered_posts:
        same_lang = [p for p in rendered_posts if p["lang"] == post["lang"] and p["slug"] != post["slug"]]
        related = sorted(
            same_lang,
            key=lambda p: (p["category"] == post["category"], p["date"]),
            reverse=True,
        )[:3]

        canonical = f"{site_url}/{post['lang']}/{post['slug']}.html"
        og_img = f"{site_url}/{post['thumbnail']}"

        article_json_ld = json.dumps(
            {
                "@context": "https://schema.org",
                "@type": "Article",
                "headline": post["title"],
                "description": post["description"],
                "image": og_img,
                "datePublished": post["date"],
                "dateModified": post.get("updated_date") or post["date"],
                "inLanguage": "id-ID" if post["lang"] == "id" else "en-US",
                "author": {"@type": "Organization", "name": site["author"]["name"]},
                "publisher": {"@type": "Organization", "name": site["name"]},
                "mainEntityOfPage": canonical,
            },
            ensure_ascii=False,
            indent=2,
        )

        article_html = article_tpl.render(
            site=site,
            lang=post["lang"],
            root_prefix="../",
            active_nav=post["lang"],
            page_title=f"{post['title']} | {site['name']}",
            meta_description=post["description"],
            meta_keywords=", ".join(post.get("tags", [])),
            canonical_url=canonical,
            og_type="article",
            og_image=og_img,
            json_ld=article_json_ld,
            post=post,
            related_posts=related,
            current_year=year,
        )
        (DIST_DIR / post["lang"] / f"{post['slug']}.html").write_text(article_html, encoding="utf-8")

    # 4. Legal/AdSense pages
    build_legal_pages(env, site, year)

    # 5. Search Index JSON
    search_index = [
        {
            "title": p["title"],
            "description": p["description"],
            "lang": p["lang"],
            "category": p["category"],
            "tags": p.get("tags", []),
            "date": p["date"],
            "url": f"{p['lang']}/{p['slug']}.html",
        }
        for p in rendered_posts
    ]
    (DIST_DIR / "search-index.json").write_text(
        json.dumps(search_index, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # 6. RSS Feeds, Sitemap, robots.txt
    write_rss_feed(id_posts, "id", site, DIST_DIR / "rss-id.xml")
    write_rss_feed(en_posts, "en", site, DIST_DIR / "rss-en.xml")
    write_sitemap(rendered_posts, site, DIST_DIR / "sitemap.xml")

    robots_txt = (
        "User-agent: *\n"
        "Allow: /\n\n"
        f"Sitemap: {site_url}/sitemap.xml\n"
    )
    (DIST_DIR / "robots.txt").write_text(robots_txt, encoding="utf-8")

    summary = {
        "total_published": len(rendered_posts),
        "id_count": len(id_posts),
        "en_count": len(en_posts),
        "dist_dir": str(DIST_DIR),
    }
    if verbose:
        print(
            f"[BUILD OK] {summary['total_published']} artikel dipublikasikan "
            f"(ID: {summary['id_count']}, EN: {summary['en_count']}) -> {summary['dist_dir']}"
        )
    return summary


if __name__ == "__main__":
    build_site()
