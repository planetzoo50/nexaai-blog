from fpdf import FPDF
import os

class ProjectPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(100, 100, 100)
        self.cell(0, 8, "AI Blog Otomatis - Project Plan", align="R")
        self.ln(12)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f"Halaman {self.page_no()}/{{nb}}", align="C")

    def section_title(self, title):
        self.set_font("Helvetica", "B", 16)
        self.set_text_color(30, 100, 200)
        self.cell(0, 12, title)
        self.ln(8)
        # underline
        self.set_draw_color(30, 100, 200)
        self.set_line_width(0.5)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(6)

    def sub_title(self, title):
        self.set_font("Helvetica", "B", 13)
        self.set_text_color(50, 50, 50)
        self.cell(0, 10, title)
        self.ln(8)

    def body_text(self, text):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(40, 40, 40)
        self.multi_cell(0, 6, text)
        self.ln(3)

    def bullet(self, text):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(40, 40, 40)
        x = self.get_x()
        self.cell(6, 6, "-")
        self.multi_cell(0, 6, text)
        self.ln(1)

    def add_table(self, headers, rows, col_widths=None):
        if col_widths is None:
            w = (self.w - self.l_margin - self.r_margin) / len(headers)
            col_widths = [w] * len(headers)

        # Header
        self.set_font("Helvetica", "B", 9)
        self.set_fill_color(30, 100, 200)
        self.set_text_color(255, 255, 255)
        for i, h in enumerate(headers):
            self.cell(col_widths[i], 8, h, border=1, fill=True, align="C")
        self.ln()

        # Rows
        self.set_font("Helvetica", "", 9)
        self.set_text_color(40, 40, 40)
        fill = False
        for row in rows:
            if fill:
                self.set_fill_color(240, 245, 255)
            else:
                self.set_fill_color(255, 255, 255)
            max_h = 8
            for i, cell in enumerate(row):
                self.cell(col_widths[i], max_h, str(cell), border=1, fill=True)
            self.ln()
            fill = not fill
        self.ln(4)

    def info_box(self, text, box_type="info"):
        colors = {
            "info": (220, 235, 255, 30, 100, 200),
            "warning": (255, 245, 220, 200, 150, 30),
            "success": (220, 255, 220, 30, 150, 50),
            "tip": (240, 255, 240, 40, 160, 60),
        }
        bg_r, bg_g, bg_b, br_r, br_g, br_b = colors.get(box_type, colors["info"])

        self.set_fill_color(bg_r, bg_g, bg_b)
        self.set_draw_color(br_r, br_g, br_b)
        self.set_line_width(0.3)
        
        y_start = self.get_y()
        x_start = self.l_margin
        width = self.w - self.l_margin - self.r_margin

        self.set_x(x_start + 4)
        self.set_font("Helvetica", "I", 9)
        self.set_text_color(60, 60, 60)
        self.multi_cell(width - 8, 5.5, text, fill=False)
        y_end = self.get_y()
        
        self.rect(x_start, y_start - 2, width, y_end - y_start + 4, style="DF")
        
        self.set_xy(x_start + 4, y_start)
        self.multi_cell(width - 8, 5.5, text, fill=False)
        self.ln(4)


def create_pdf():
    pdf = ProjectPDF()
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)
    
    # ============ PAGE 1: Cover ============
    pdf.add_page()
    pdf.ln(40)
    pdf.set_font("Helvetica", "B", 32)
    pdf.set_text_color(30, 100, 200)
    pdf.cell(0, 15, "AI Blog Otomatis", align="C")
    pdf.ln(18)
    pdf.set_font("Helvetica", "", 18)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 10, "Project Plan & Konsep", align="C")
    pdf.ln(15)
    pdf.set_font("Helvetica", "I", 12)
    pdf.set_text_color(120, 120, 120)
    pdf.cell(0, 8, "Niche: AI Tools & Technology", align="C")
    pdf.ln(8)
    pdf.cell(0, 8, "Bahasa: Bilingual (Indonesia + English)", align="C")
    pdf.ln(8)
    pdf.cell(0, 8, "Tanggal: 1 Desember 2026", align="C")
    pdf.ln(30)
    
    # Status box
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(200, 150, 30)
    pdf.cell(0, 8, "Status: Menunggu Reset Quota Google One AI", align="C")

    # ============ PAGE 2: Ringkasan ============
    pdf.add_page()
    pdf.section_title("1. Ringkasan Project")
    pdf.body_text(
        "Membangun blog otomatis berbasis AI yang menghasilkan passive income melalui "
        "Google AdSense, Affiliate Marketing, Sponsored Posts, dan Digital Products."
    )
    pdf.body_text(
        "Blog akan menggunakan AI untuk secara otomatis melakukan riset keyword, menulis "
        "artikel SEO-optimized, dan mempublikasikannya secara terjadwal. Konten berfokus "
        "pada review, tutorial, dan perbandingan AI tools."
    )

    pdf.ln(2)
    pdf.section_title("2. Target & Timeline")
    pdf.add_table(
        ["Milestone", "Timeline", "Target"],
        [
            ["Setup teknis", "Hari 1-2", "Blog live + sistem AI jalan"],
            ["Konten awal", "Minggu 1-2", "20-30 artikel terbit"],
            ["Traffic awal", "Bulan 1-3", "1,000-5,000 visitors/bulan"],
            ["Mulai cuan", "Bulan 3-6", "$50-200/bulan"],
            ["Income stabil", "Bulan 6-12", "$500-1,000+/bulan"],
            ["Scale up", "Tahun 2+", "$1,000-3,000+/bulan"],
        ],
        [55, 45, 85]
    )

    pdf.ln(2)
    pdf.section_title("3. Modal Bulanan")
    pdf.add_table(
        ["Item", "Biaya"],
        [
            ["Domain (.com)", "~$10/tahun"],
            ["Hosting (Cloudflare/Vercel)", "Gratis atau ~$5/bulan"],
            ["AI API (Gemini/GPT)", "$5-10/bulan"],
            ["TOTAL", "~$10-15/bulan"],
        ],
        [95, 90]
    )

    # ============ PAGE 3: Yang Akan Dibangun ============
    pdf.add_page()
    pdf.section_title("4. Yang Akan Dibangun")

    pdf.sub_title("4.1 Struktur Blog/Website")
    pdf.bullet("Static site (Astro/Next.js/Hugo) atau WordPress")
    pdf.bullet("SEO-optimized template")
    pdf.bullet("Mobile responsive design")
    pdf.ln(2)

    pdf.sub_title("4.2 Script AI Article Generator")
    pdf.bullet("Auto riset keyword trending")
    pdf.bullet("Auto generate artikel (1500-3000 kata)")
    pdf.bullet("Auto SEO optimization (title, meta, headings)")
    pdf.bullet("Auto generate/cari gambar untuk artikel")
    pdf.ln(2)

    pdf.sub_title("4.3 Sistem Auto-Publish")
    pdf.bullet("Jadwal publish otomatis (harian/mingguan)")
    pdf.bullet("Auto submit ke Google Search Console")
    pdf.bullet("Auto share ke social media (Twitter/Facebook/Pinterest)")
    pdf.ln(2)

    pdf.sub_title("4.4 Konten Awal (10-30 Artikel)")
    pdf.add_table(
        ["Judul Artikel", "Jenis", "Bahasa"],
        [
            ["10 AI Tools Gratis untuk Pemula 2026", "Listicle", "ID"],
            ["ChatGPT vs Gemini vs Claude: Mana Terbaik?", "Comparison", "ID"],
            ["Best AI Video Generators 2026 (Review)", "Review", "EN"],
            ["How to Use [Tool Baru] - Complete Guide", "Tutorial", "EN"],
            ["Cara Menghasilkan Uang dengan AI", "How-to", "ID"],
        ],
        [100, 40, 30]
    )

    # ============ PAGE 4: Sumber Pendapatan ============
    pdf.add_page()
    pdf.section_title("5. Sumber Pendapatan")

    pdf.sub_title("5.1 Google AdSense")
    pdf.body_text("CPC niche AI Tools: $2-8 per klik (sangat tinggi dibanding niche lain)")
    pdf.body_text("Dipasang setelah 20-30 artikel terbit dan mulai ada traffic.")
    pdf.ln(2)

    pdf.sub_title("5.2 Affiliate Marketing (Recurring!)")
    pdf.add_table(
        ["AI Tool", "Komisi", "Jenis"],
        [
            ["Jasper AI", "30%", "Recurring/bulan"],
            ["Copy.ai", "45%", "Recurring/bulan"],
            ["Canva Pro", "20-30%", "Per sale"],
            ["Hostinger", "40-60%", "Per sale"],
            ["Notion AI", "20%", "Per sale"],
            ["Midjourney", "Varies", "Per referral"],
        ],
        [60, 50, 60]
    )

    pdf.sub_title("5.3 Sponsored Post")
    pdf.body_text("Setelah traffic 10,000+/bulan, rate $200-1,000 per artikel.")
    pdf.ln(2)

    pdf.sub_title("5.4 Digital Products (Opsional)")
    pdf.bullet("eBook: Panduan AI untuk Pemula")
    pdf.bullet("Template prompt AI")
    pdf.bullet("Mini course online")

    # ============ PAGE 5: Tech Stack ============
    pdf.add_page()
    pdf.section_title("6. Tech Stack")
    pdf.add_table(
        ["Layer", "Tool"],
        [
            ["Blog Platform", "Astro / Next.js / Hugo / WordPress"],
            ["Hosting", "Cloudflare Pages / Vercel (gratis)"],
            ["AI Engine", "Gemini API / GPT API"],
            ["Automation", "Node.js / Python script"],
            ["SEO Tools", "Google Search Console (gratis)"],
            ["Analytics", "Google Analytics (gratis)"],
            ["Social Share", "Buffer API / auto-post script"],
        ],
        [55, 120]
    )

    pdf.ln(2)
    pdf.section_title("7. Strategi Bilingual")
    pdf.add_table(
        ["Aspek", "Indonesia", "English"],
        [
            ["Market", "280 juta orang", "2+ miliar orang"],
            ["Kompetisi", "Rendah (peluang!)", "Sedang-Tinggi"],
            ["CPC Iklan", "$0.5-2 per klik", "$2-8 per klik"],
            ["Strategi", "Traffic cepat", "Uang lebih besar"],
        ],
        [45, 65, 65]
    )

    pdf.body_text(
        "Strategi: Artikel Indonesia untuk mendapat traffic cepat karena kompetisi rendah. "
        "Artikel English untuk penghasilan per visitor yang lebih tinggi. "
        "Kombinasi keduanya memberikan hasil optimal."
    )

    # ============ PAGE 6: Tugas Harian & Estimasi ============
    pdf.add_page()
    pdf.section_title("8. Tugas Harian (Setelah Sistem Jalan)")
    pdf.add_table(
        ["Frekuensi", "Task", "Waktu"],
        [
            ["Harian", "Review & approve artikel AI", "15-30 menit"],
            ["Mingguan", "Analisa performa & adjust keyword", "1 jam"],
            ["Bulanan", "Review pendapatan & update artikel lama", "2 jam"],
        ],
        [40, 90, 45]
    )

    pdf.body_text(
        "Bulan 1-2: 1-2 jam/hari (masa setup & konten awal)\n"
        "Bulan 3-6: 30 menit/hari (monitoring & review)\n"
        "Bulan 6+: 15 menit/hari (maintenance mode)"
    )

    pdf.ln(4)
    pdf.section_title("9. Estimasi Pendapatan")
    pdf.add_table(
        ["Visitors/bulan", "AdSense", "Affiliate", "Total Estimasi"],
        [
            ["5,000", "$25-75", "$0-50", "$25-125/bulan"],
            ["20,000", "$100-300", "$50-200", "$150-500/bulan"],
            ["50,000", "$300-1,000", "$200-500", "$500-1,500/bulan"],
            ["100,000+", "$1,000-3,000", "$500-2,000", "$1,500-5,000/bulan"],
        ],
        [42, 42, 42, 50]
    )

    # ============ PAGE 7: Struktur Folder ============
    pdf.add_page()
    pdf.section_title("10. Struktur Folder Project")
    pdf.set_font("Courier", "", 10)
    pdf.set_text_color(40, 40, 40)
    folder_structure = (
        "AI-Blog-Otomatis/\n"
        "  README.md               <- Konsep & rencana\n"
        "  blog/                   <- Source code blog\n"
        "  scripts/                <- Script AI generator\n"
        "    keyword-research.py\n"
        "    article-generator.py\n"
        "    seo-optimizer.py\n"
        "    auto-publish.py\n"
        "  content/                <- Artikel yang di-generate\n"
        "    id/                   <- Bahasa Indonesia\n"
        "    en/                   <- Bahasa English\n"
        "  config/                 <- Konfigurasi\n"
        "    keywords.json\n"
        "    schedule.json\n"
    )
    pdf.multi_cell(0, 6, folder_structure)

    pdf.ln(6)
    pdf.section_title("11. Alur Kerja Otomatis")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(40, 40, 40)
    flow = (
        "1. AI riset keyword trending\n"
        "2. AI generate artikel (1500-3000 kata)\n"
        "3. AI optimasi SEO (title, meta, heading, internal link)\n"
        "4. AI generate/cari gambar\n"
        "5. Auto publish ke blog sesuai jadwal\n"
        "6. Auto submit ke Google Search Console\n"
        "7. Auto share ke social media\n"
        "8. Kamu review & approve (15-30 menit/hari)\n"
        "9. Repeat!"
    )
    pdf.multi_cell(0, 6, flow)

    pdf.ln(8)
    pdf.section_title("Catatan Penting")
    pdf.body_text("1. Jangan 100% copy-paste AI - Google bisa detect dan derank")
    pdf.body_text("2. Perlu review & tambah sentuhan manusia agar kualitas bagus")
    pdf.body_text("3. SEO butuh waktu 3-6 bulan untuk traffic signifikan")
    pdf.body_text("4. Pilih niche spesifik, jangan terlalu umum")
    pdf.body_text("5. Konsisten publish adalah kunci sukses!")

    pdf.ln(10)
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(30, 100, 200)
    pdf.cell(0, 10, 'Next Step: Setelah quota reset, bilang "gas" dan kita mulai build!', align="C")

    # Save
    output_path = r"G:\My_Project\AI-Blog-Otomatis\AI-Blog-Otomatis-Project-Plan.pdf"
    pdf.output(output_path)
    print(f"PDF berhasil dibuat: {output_path}")

if __name__ == "__main__":
    create_pdf()
