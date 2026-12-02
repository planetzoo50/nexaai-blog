# ⚡ AI Blog Otomatis — Bilingual AI Tools Blog & Automation Suite

> **Status:** ✅ Sistem siap digunakan & di-deploy  
> **Niche:** AI Tools & Technology  
> **Bahasa:** Bilingual (🇮🇩 Indonesia + 🌐 English)  
> **Stack:** 100% Python Static Site Generator + Gemini API + GitHub Actions

---

## ✨ Fitur Utama yang Sudah Terbangun

1. **Website Static Bilingual Super Cepat (`blog/dist/`)**
   - Halaman utama dengan filter bahasa (Semua / ID / EN) dan pencarian instan (*client-side*).
   - Halaman hub khusus `/id/` dan `/en/` dengan filter kategori.
   - Dark / Light mode, responsif mobile, Table of Contents otomatis, estimasi waktu baca, tombol share.
   - **Auto-Thumbnail 1200×630 PNG** dibuat lokal per artikel menggunakan `Pillow` (tanpa biaya API tambahan).
   - **SEO Lengkap:** Meta OpenGraph, Twitter Card, Schema.org JSON-LD (`WebSite` & `Article`), `sitemap.xml`, `robots.txt`, `rss-id.xml`, dan `rss-en.xml`.
   - **Halaman Wajib Google AdSense:** `about.html`, `contact.html`, `privacy-policy.html`, dan `affiliate-disclosure.html` dibuat otomatis.
   - **Affiliate Auto-Injection:** Dukungan shortcode `[aff:canva]`, `[aff:jasper]`, `[aff:elevenlabs]`, dll., ditambah kotak rekomendasi di bawah artikel dengan `rel="nofollow sponsored"`.

2. **Otomatisasi AI Berbasis Gemini API (`scripts/`)**
   - `keyword_research.py` — Riset keyword SEO baru (ID & EN) otomatis ke `config/keywords.json`.
   - `article_generator.py` — Menulis artikel SEO 1.200–1.800 kata lengkap dengan tabel perbandingan & FAQ, tersimpan sebagai `draft`.
   - `seo_optimizer.py` — Menilai skor SEO 0–100 tiap artikel + auto-fix meta description & internal link.
   - `review_cli.py` — Dashboard terminal untuk review harian 15 menit (Approve / Publish / Hapus).
   - `auto_publish.py` — Mempublikasikan artikel `approved` sesuai jadwal, rebuild website, membuat draf caption sosmed di `social_queue/`, dan opsional `git push`.

---

## 🚀 Cara Menggunakan (Quick Start)

### 1. Setup API Key (1 Kali Saja)
1. Salin file `.env.example` menjadi `.env`.
2. Ambil **Gemini API Key** di [Google AI Studio](https://aistudio.google.com/apikey) lalu isi `GEMINI_API_KEY=...` di `.env`.
3. Edit `config/site.json` (ganti nama blog, domain, email, AdSense ID, GA4 ID) dan isi link afiliasi Anda di `config/affiliates.json`.

### 2. Jalankan Menu Interaktif
```powershell
cd G:\My_Project\AI-Blog-Otomatis
python run.py
```

### 3. Perintah CLI Langsung
```powershell
# Lihat ringkasan status artikel & antrean keyword
python run.py status

# Build website static (HTML + Thumbnail + Sitemap + RSS)
python run.py build

# Preview website di browser lokal (http://localhost:8080)
python run.py serve

# Audit skor SEO seluruh artikel (tambah --fix untuk perbaikan otomatis)
python run.py seo --fix

# Riset 6 keyword baru via Gemini AI
python run.py keywords --topic "AI coding tools 2026" --count 6

# Generate 2 artikel baru dari antrean keyword (disimpan sebagai draft)
python run.py generate --count 2

# Review harian 15 menit (approve/publish draft)
python run.py review

# Auto-publish artikel yang sudah Approved + buat caption sosmed
python run.py publish
```

---

## 🌐 Cara Deploy Gratis ($0/bulan)

### Opsi A: Cloudflare Pages (Rekomendasi Utama)
1. Push folder `G:\My_Project\AI-Blog-Otomatis` ke repository GitHub Anda.
2. Buka [Cloudflare Pages](https://pages.cloudflare.com/) → **Connect to Git** → pilih repo.
3. Build command: `pip install -r requirements.txt && python run.py build`
4. Build output directory: `blog/dist`
5. Hubungkan domain `.com` Anda (gratis SSL & CDN global!).

### Opsi B: GitHub Pages + Otomatisasi Harian (GitHub Actions)
Workflow siap pakai sudah tersedia di `.github/workflows/auto-blog.yml`.
1. Push repo ke GitHub.
2. Di GitHub Repo → **Settings → Secrets and variables → Actions**, tambahkan secret `GEMINI_API_KEY`.
3. Di **Settings → Pages**, pilih source **GitHub Actions**.
4. Sistem akan otomatis jalan setiap hari pukul **09:00 WIB** untuk generate draft, publish artikel yang sudah di-approve, dan deploy website!

---

## 👤 Rutinitas Harian (15–30 Menit/Hari)

1. Jalankan `python run.py generate --count 1` (atau biarkan GitHub Actions membuat draft otomatis).
2. Jalankan `python run.py review` — cek skor SEO, sunting sedikit fakta/opini agar terasa personal, lalu pilih `approve` atau `publish`.
3. Bagikan caption siap pakai dari folder `social_queue/` ke X, LinkedIn, atau Facebook.

---

## 🗂️ Struktur Folder

```
AI-Blog-Otomatis/
├── run.py                          ← Launcher CLI utama & menu interaktif
├── .env.example                    ← Template API key & config monetisasi
├── requirements.txt                ← Daftar library Python
├── config/
│   ├── site.json                   ← Identitas situs, domain, AdSense, GA4
│   ├── keywords.json               ← Antrean keyword SEO (ID & EN)
│   ├── affiliates.json             ← Database link afiliasi AI tools
│   └── schedule.json               ← Aturan jadwal auto-publish
├── content/
│   ├── id/                         ← Artikel Markdown Bahasa Indonesia
│   └── en/                         ← Artikel Markdown Bahasa English
├── blog/
│   ├── templates/                  ← Template HTML Jinja2 (SEO + AdSense)
│   ├── static/                     ← CSS, JS, dan assets
│   └── dist/                       ← Output static HTML siap deploy
├── scripts/
│   ├── build_site.py               ← Static Site Generator + Pillow thumbnails
│   ├── keyword_research.py         ← Riset keyword via Gemini API
│   ├── article_generator.py        ← Generator artikel SEO via Gemini API
│   ├── seo_optimizer.py            ← Auditor & auto-fixer SEO
│   ├── auto_publish.py             ← Auto-publish + social snippets + git push
│   ├── review_cli.py               ← Review harian interaktif
│   └── utils.py                    ← Helper bersama
└── .github/workflows/auto-blog.yml ← Otomatisasi harian & deploy GitHub Pages
```
