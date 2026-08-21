# IDLIX & Dramacool Movie/Series Scraper

Movie Scraper adalah aplikasi berbasis Python yang dirancang untuk mengambil (scrape) metadata film dan serial secara otomatis. Aplikasi ini mendukung beberapa mode untuk berbagai sumber, mulai dari situs Next.js (`idlixku.com` untuk film) hingga situs `samehadaku.how` (Anime) dan `dramacool.co.at` (Drakor & Drachin).

Aplikasi ini mampu menangani injeksi data *client-side* Next.js, melakukan _parsing_ HTML dinamis, mem-bypass sistem anti-bot (Cloudflare), dan telah dilengkapi sistem resume data untuk mencegah duplikasi.

## Fitur Utama

1. **Multi-Mode Scraping:** Mendukung mode `movie`, `anime`, `drakor`, dan `drachin` yang dapat dijalankan sesuai kebutuhan.
2. **Anti-Bot Bypass:** Menggunakan pustaka `cloudscraper` untuk menembus proteksi standar Cloudflare dengan efisien tanpa *overhead* simulasi browser yang berat.
3. **Incremental Saving:** Secara otomatis mengingat URL mana saja yang sudah berhasil di-scrape di eksekusi sebelumnya (membaca dari file JSON). Jika program dihentikan dan dijalankan kembali, proses akan berlanjut ke antrean yang baru tanpa duplikasi.
4. **Sitemap Extraction (Mode Movie):** Membaca langsung berkas `sitemap.xml` untuk mendeteksi ribuan URL film sekaligus pada situs berbasis Next.js.
5. **Output Multi-format:** Menyimpan hasil ekstraksi secara simultan ke dalam format `.json` dan `.csv`.
6. **Logging Interaktif:** Menampilkan status progress secara *real-time* ke konsol terminal dan menyimpannya ke `scraper.log`.

## Struktur Direktori

```text
📁 lk21 scrapping/
├── 📄 main.py               # Entry point aplikasi utama dengan CLI argument.
├── 📄 config.py             # Pengaturan URL target, CSS selector, limit, dan delay.
├── 📄 scraper.py            # Logika scraper khusus untuk mode 'movie' (Next.js).
├── 📄 anime_scraper.py      # Logika scraper khusus untuk mode 'anime'.
├── 📄 drakor_scraper.py     # Logika scraper khusus untuk mode 'drakor'.
├── 📄 drachin_scraper.py    # Logika scraper khusus untuk mode 'drachin'.
├── 📄 utils.py              # Fungsi pembantu (logging, clean text, & export).
├── 📄 scraper.log           # Catatan log aktivitas & error.
└── 📁 output/               # Direktori penyimpanan hasil scrape.
    ├── 📄 movies.json / .csv
    ├── 📄 animes.json / .csv
    ├── 📄 drakors.json / .csv
    └── 📄 drachins.json / .csv
```

## Prasyarat & Instalasi

Pastikan Python 3.x telah terinstal di komputer/server Anda. Lalu, instal _library_ yang dibutuhkan:

```bash
# Opsional: Buat dan aktifkan virtual environment (sangat direkomendasikan)
python -m venv venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
# source venv/bin/activate

# Install dependencies
pip install beautifulsoup4 cloudscraper requests
```

## Cara Penggunaan

1. Buka terminal atau Command Prompt dan pastikan berada di folder proyek.
2. Anda dapat menjalankan _script_ utama `main.py` dengan parameter `--mode`.

### Daftar Perintah Eksekusi:

**1. Scraping Film (Movie)**
Scrape metadata film dari target web Next.js:
```bash
python main.py --mode movie
```
*(Atau cukup `python main.py` karena default modenya adalah movie)*

**2. Scraping Anime**
Scrape daftar dan detail anime:
```bash
python main.py --mode anime
```

**3. Scraping Drama Korea (Drakor)**
Scrape daftar dan detail Drama Korea (Dramacool):
```bash
python main.py --mode drakor
```

**4. Scraping Drama China (Drachin)**
Scrape daftar dan detail Drama China (Dramacool):
```bash
python main.py --mode drachin
```

### Mode Testing
Jika Anda hanya ingin mencoba scraper pada 1 URL statis (tanpa menelusuri ratusan halaman katalog) untuk memverifikasi apakah selector/logic berfungsi, gunakan *flag* `--test`:
```bash
python main.py --mode anime --test
python main.py --mode drakor --test
python main.py --mode drachin --test
```

### Menghentikan Proses
Anda dapat menghentikan proses kapan saja dengan menekan `CTRL+C` di terminal. Data yang telah terambil akan langsung tersimpan dengan aman saat itu juga.

## Konfigurasi (`config.py`)

Sebelum menjalankan aplikasi, Anda dapat menyesuaikan beberapa parameter di `config.py`:
- `DELAY_BETWEEN_REQUESTS`: Waktu tunda antar-_request_ (dalam detik) untuk menghindari pemblokiran IP. Disarankan minimal 2 detik.
- `MAX_PAGES_TO_SCRAPE`: Batasan limit penelusuran halaman (berlaku untuk katalog Anime/Drakor/Drachin).
- `USE_SITEMAP` & `SITEMAP_URL`: (Khusus Movie) Ekstrak melalui XML.

## Skema Data Output

Data JSON yang dihasilkan memiliki bentuk yang terstandarisasi untuk mudah diintegrasikan (_bulk inject_) ke sistem _database_ Anda.
(Format `movie` menghasilkan field khusus single-movie, sedangkan format serial menghasilkan array `episodes`).

## Tips untuk Tim Pengembang (_Developer Notes_)
- **Perubahan Struktur Web:** Karena situs sering mengganti struktur HTML, jika Anda menemukan data menjadi *Null* atau tidak utuh, cukup update dictionary `*_SELECTORS` di dalam `config.py`.
- **Tidak Membutuhkan Headless Browser:** Seluruh proses berjalan ringan di level network (HTTP requests) + bypass ringan dari *Cloudscraper*. Jika mengalami macet/hang di awal *startup*, jangan tambahkan argumen `browser` ke dalam inisialisasi `cloudscraper` di Windows.
