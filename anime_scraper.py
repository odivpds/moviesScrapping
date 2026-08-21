import time
import cloudscraper
import json
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import config
from utils import setup_logger, clean_text

class AnimeScraper:
    def __init__(self):
        self.logger = setup_logger(config.LOG_FILE)
        self.scraper = cloudscraper.create_scraper(
            browser={
                'browser': 'chrome',
                'platform': 'windows',
                'desktop': True
            }
        )
        self.scraped_urls = set()
        self._load_existing_urls()
        
    def _load_existing_urls(self):
        """Memuat URL yang sudah pernah di-scrape dari file output agar tidak duplikat di run berikutnya."""
        import os, json
        # Untuk anime, kita bisa membuat file json khusus agar tidak tercampur, misal animes.json
        # Namun sementara kita muat dari JSON_OUTPUT jika itu yang dipakai
        anime_json = os.path.join(config.OUTPUT_DIR, "animes.json")
        if os.path.exists(anime_json):
            try:
                with open(anime_json, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for item in data:
                        if 'source_url' in item:
                            self.scraped_urls.add(item['source_url'])
                self.logger.info(f"Berhasil memuat {len(self.scraped_urls)} histori URL Anime dari eksekusi sebelumnya.")
            except Exception as e:
                self.logger.warning(f"Tidak dapat memuat histori dari JSON: {e}")
        
    def get_html(self, url):
        """Mengambil HTML dari URL dengan error handling dan timeout."""
        try:
            response = self.scraper.get(url, timeout=config.TIMEOUT)
            response.raise_for_status()
            return response.text
        except Exception as e:
            self.logger.error(f"Gagal mengakses URL {url}: {str(e)}")
            return None

    def extract_anime_urls(self, page_url):
        """Mengambil daftar URL detail anime dari halaman katalog."""
        self.logger.info(f"Mengekstrak URL dari halaman: {page_url}")
        html = self.get_html(page_url)
        if not html:
            return []
            
        soup = BeautifulSoup(html, 'html.parser')
        urls = []
        
        # Contoh sederhana dari Samehadaku biasanya menggunakan div.animepost div.animposx a
        # Jika belum tau pastinya, pastikan SELECTORS disesuaikan
        links = soup.select(config.ANIME_SELECTORS.get('list_items', 'div.animepost div.animposx a'))
        for link in links:
            href = link.get('href')
            if href:
                full_url = urljoin(page_url, href)
                if full_url not in self.scraped_urls:
                    urls.append(full_url)
                    self.scraped_urls.add(full_url)
                    
        return urls, len(links)

    def scrape_anime_detail(self, url):
        """Mengekstrak metadata beserta daftar episode dari halaman detail Anime."""
        self.logger.info(f"Scraping detail anime: {url}")
        html = self.get_html(url)
        if not html:
            return None
        
        soup = BeautifulSoup(html, 'html.parser')

        # Fallback dictionary for selector
        sels = config.ANIME_SELECTORS

        title_elem = soup.select_one(sels.get('title', 'h1.entry-title'))
        title = clean_text(title_elem.text) if title_elem else "N/A"
        
        # Terkadang title kosong jika menggunakan h1 lain, fallback ke property og:title
        if title == "N/A":
            og_title = soup.find('meta', property='og:title')
            title = og_title['content'].split('–')[0].strip() if og_title else "N/A"

        synopsis_elem = soup.select_one(sels.get('synopsis', 'div.entry-content p'))
        synopsis = clean_text(synopsis_elem.text) if synopsis_elem else "N/A"
        
        rating_elem = soup.select_one(sels.get('rating', 'span[itemprop="ratingValue"]'))
        rating = clean_text(rating_elem.text) if rating_elem else "N/A"
        
        poster_elem = soup.select_one(sels.get('poster', 'img.anmsa'))
        poster_url = poster_elem.get('src') if poster_elem else "N/A"
        
        genre_elems = soup.select(sels.get('genres', 'div.genre-info a'))
        genres = [clean_text(g.text) for g in genre_elems]
        
        episodes = []
        episode_elems = soup.select(sels.get('episode_list', 'div.lstepsiode.listeps ul li'))
        
        for ep in episode_elems:
            eps_right = ep.select_one('div.epsright span.eps a')
            ep_number = clean_text(eps_right.text) if eps_right else "N/A"
            
            eps_left = ep.select_one('div.epsleft span.lchx a')
            ep_title = clean_text(eps_left.text) if eps_left else "N/A"
            ep_url = eps_left.get('href') if eps_left else "N/A"
            
            date_elem = ep.select_one('div.epsleft span.date')
            ep_date = clean_text(date_elem.text) if date_elem else "N/A"
            
            if ep_title != "N/A":
                episodes.append({
                    "episode_number": ep_number,
                    "title": ep_title,
                    "date": ep_date,
                    "source_url": ep_url
                })
        
        # Biasakan reverse karena struktur html yang ada dari terbaru ke terlama (eps 1174 ke 1)
        # Jadi kita reverse agar eps 1 berada di array index ke-0
        episodes.reverse()

        anime_data = {
            'title': title if title != "N/A" else "",
            'type': 'series',
            'media_format': 'Anime',
            'synopsis': synopsis if synopsis != "N/A" else "",
            'year': int(episodes[-1]['date'][-4:]) if episodes and episodes[-1]['date'][-4:].isdigit() else 2026,
            'rating': rating if rating != "N/A" else 0.0,
            'poster_url': poster_url if poster_url != "N/A" else "",
            'banner_url': "",  # Bisa diisi manual atau fallback lain jika ada image banner
            'genres': genres,
            'source_url': url,
            'total_episodes': len(episodes),
            'episodes': episodes
        }
        
        return anime_data

    def run(self, start_url=None, max_pages=getattr(config, 'MAX_ANIME_PAGES_TO_SCRAPE', 1)):
        """Menjalankan proses scraping khusus untuk anime."""
        self.logger.info("Memulai proses scraping Anime...")
        current_page_url = start_url or config.ANIME_START_PAGE
        all_animes = []
        
        try:
            anime_urls = []
            
            # Khusus untuk test dengan data hardcoded:
            if start_url == "TEST_FILE":
                # Only used to test the scraper bypassing catalog extraction
                anime_urls = ["https://v2.samehadaku.how/anime/one-piece/"]
            else:
                for page in range(1, max_pages + 1):
                    # Pada samehadaku, format halamannya biasanya /anime/page/2/
                    page_url = current_page_url if page == 1 else f"{current_page_url}/page/{page}/"
                    
                    urls, total_links = self.extract_anime_urls(page_url)
                    self.logger.info(f"Ditemukan {len(urls)} anime baru di halaman {page}")
                    
                    if total_links == 0:
                        self.logger.warning("Tidak ada URL anime ditemukan di halaman ini, menghentikan scraping katalog (mungkin sudah mencapai halaman terakhir).")
                        break
                    
                    if not urls:
                        self.logger.info("Semua anime di halaman ini sudah pernah di-scrape, lanjut ke halaman berikutnya...")
                        continue
                        
                    anime_urls.extend(urls)
                    
            if not anime_urls:
                self.logger.warning("Tidak ada data URL baru yang bisa di-scrape.")
                return all_animes
                
            for idx, anime_url in enumerate(anime_urls, 1):
                self.logger.info(f"Mengeksekusi ({idx}/{len(anime_urls)})...")
                anime_data = self.scrape_anime_detail(anime_url)
                if anime_data:
                    all_animes.append(anime_data)
                    self.logger.info(f"Berhasil scrape: {anime_data['title']} dengan {len(anime_data['episodes'])} episode.")
                
                time.sleep(config.DELAY_BETWEEN_REQUESTS)
                
        except KeyboardInterrupt:
            self.logger.warning("Scraping dihentikan secara manual (CTRL+C).")
            
        return all_animes
