import os

# Base Configuration
# TODO: Sesuaikan BASE_URL dengan URL target Anda (misal target scraping Lk21)
BASE_URL = "https://z2.idlixku.com"
START_PAGE_URL = f"{BASE_URL}/movie"

# Output Configuration
OUTPUT_DIR = "output"
JSON_OUTPUT = os.path.join(OUTPUT_DIR, "movies.json")
CSV_OUTPUT = os.path.join(OUTPUT_DIR, "movies.csv")

# Scraping Configuration
TIMEOUT = 10
DELAY_BETWEEN_REQUESTS = 2  # dalam detik
MAX_PAGES_TO_SCRAPE = 1  # Batasi jumlah halaman jika menggunakan page katalog biasa
USE_SITEMAP = True # Set True untuk mengambil URL dari Sitemap (bisa dapat ribuan data)
SITEMAP_URL = "https://z2.idlixku.com/sitemap/1.xml" 
MAX_MOVIES_TO_SCRAPE = 100 # Batas maksimal movie yang di-scrape saat menggunakan sitemap

# Konfigurasi Tambahan untuk Anime
ANIME_BASE_URL = "https://v2.samehadaku.how"
ANIME_START_PAGE = f"{ANIME_BASE_URL}/anime"
MAX_ANIME_PAGES_TO_SCRAPE = 50

# Logging Configuration
LOG_FILE = "scraper.log"

# CSS Selectors (SANGAT PENTING: Sesuaikan dengan struktur HTML target web)
SELECTORS = {
    'movie_list_items': 'a[href^="/movie/"]',  # Selector link detail film dari halaman list
    'title': 'h2.font-heading, h1.font-heading, h1',
    'year': 'div.text-text-secondary span', # Will be parsed by clean_year
    'rating': 'span.text-accent-gold',
    'synopsis': 'p.text-text-secondary.leading-relaxed',
    'genres': 'div.text-text-secondary span', # Contains text like "Comedy, Fantasy"
    'thumbnail': 'img.backdrop-img',
    'video_link': 'a[href*="/watch-party"], iframe'  # Selector link tombol Play atau Iframe
}

ANIME_SELECTORS = {
    'list_items': 'div.animepost div.animposx a', # Contoh untuk halaman katalog (harus dicek di target url)
    'title': 'h1.entry-title',
    'rating': 'span[itemprop="ratingValue"]',
    'synopsis': 'div.entry-content.entry-content-single p',
    'genres': 'div.genre-info a',
    'poster': 'img.anmsa',
    'episode_list': 'div.lstepsiode.listeps ul li'
}

# Konfigurasi Tambahan untuk Drakor (Dramacool)
DRAKOR_BASE_URL = "https://dramacool.co.at"
DRAKOR_START_PAGE = f"{DRAKOR_BASE_URL}/country/korean-drama"
MAX_DRAKOR_PAGES_TO_SCRAPE = 5

DRAKOR_SELECTORS = {
    'list_items': 'ul.list-episode-item li a.img',
    'title': 'h1',
    'poster': '.img img',
    'info_p': '.info p', # Selector khusus untuk mengambil semua paragraph info
    'episode_list': 'ul.all-episode li a'
}

# Konfigurasi Tambahan untuk Drachin (Dramacool)
DRACHIN_BASE_URL = "https://dramacool.co.at"
DRACHIN_START_PAGE = f"{DRACHIN_BASE_URL}/country/chinese-drama"
MAX_DRACHIN_PAGES_TO_SCRAPE = 5

DRACHIN_SELECTORS = {
    'list_items': 'ul.list-episode-item li a.img',
    'title': 'h1',
    'poster': '.img img',
    'info_p': '.info p', 
    'episode_list': 'ul.all-episode li a'
}
