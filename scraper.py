import time
# pyrefly: ignore [missing-import]
import cloudscraper
# pyrefly: ignore [missing-import]
import json
import re
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import config
from utils import setup_logger, clean_text, clean_rating, clean_year

class MovieScraper:
    def __init__(self):
        self.logger = setup_logger(config.LOG_FILE)
        # Menggunakan cloudscraper untuk bypass basic Cloudflare protection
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
        if os.path.exists(config.JSON_OUTPUT):
            try:
                with open(config.JSON_OUTPUT, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for item in data:
                        if 'source_url' in item:
                            self.scraped_urls.add(item['source_url'])
                self.logger.info(f"Berhasil memuat {len(self.scraped_urls)} histori URL dari eksekusi sebelumnya.")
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

    def extract_movie_urls(self, page_url):
        """Mengambil daftar URL detail film dari halaman katalog."""
        self.logger.info(f"Mengekstrak URL dari halaman: {page_url}")
        html = self.get_html(page_url)
        if not html:
            return []
            
        soup = BeautifulSoup(html, 'html.parser')
        urls = []
        
        links = soup.select(config.SELECTORS['movie_list_items'])
        for link in links:
            href = link.get('href')
            if href:
                full_url = urljoin(page_url, href)
                # Filter agar tidak duplicate dan bukan halaman catalog itu sendiri
                if full_url not in self.scraped_urls and href.strip('/') != 'movie':
                    urls.append(full_url)
                    self.scraped_urls.add(full_url)
                    
        return urls

    def extract_urls_from_sitemap(self, sitemap_url):
        """Mengambil daftar URL detail film langsung dari sitemap XML."""
        self.logger.info(f"Mengambil URL film dari Sitemap: {sitemap_url}")
        urls = []
        try:
            response = self.scraper.get(sitemap_url, timeout=15)
            response.raise_for_status()
            root = ET.fromstring(response.content)
            all_locs = [elem.text for elem in root.iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
            
            for u in all_locs:
                if '/movie/' in u and u not in self.scraped_urls:
                    urls.append(u)
                    self.scraped_urls.add(u)
                    
            self.logger.info(f"Ditemukan {len(urls)} URL film baru di sitemap.")
        except Exception as e:
            self.logger.error(f"Gagal mem-parsing sitemap {sitemap_url}: {str(e)}")
            
        return urls

    def scrape_movie_detail(self, url):
        """Mengekstrak metadata dari halaman detail film secara defensif."""
        self.logger.info(f"Scraping detail film: {url}")
        html = self.get_html(url)
        if not html:
            return None
        
        soup = BeautifulSoup(html, 'html.parser')
        import re

        # Ekstrak data dari Meta Tags (Paling akurat untuk SSR)
        og_title = soup.find('meta', property='og:title')
        raw_title = og_title['content'].split(' / ')[0].strip() if og_title else "N/A"

        release_date = soup.find('meta', property='video:release_date')
        raw_year = release_date['content'].split('-')[0] if release_date else "N/A"

        # Ekstrak Poster dan Banner dari NextJS Payload JSON-LD block
        raw_poster = "N/A"
        raw_banner = "N/A"
        img_pattern = r'\\"image\\":\[\\"(.*?)\\",\\"(.*?)\\"\]'
        match_img = re.search(img_pattern, html)
        if match_img:
            raw_poster = match_img.group(1)
            raw_banner = match_img.group(2)
        else:
            # Fallback jika tidak berupa array atau ter-escape berbeda
            img_pattern2 = r'"image":\["(.*?)","(.*?)"\]'
            match_img2 = re.search(img_pattern2, html)
            if match_img2:
                raw_poster = match_img2.group(1)
                raw_banner = match_img2.group(2)
            else:
                # Fallback ke meta tag untuk banner
                og_image = soup.find('meta', property='og:image')
                if og_image:
                    raw_banner = og_image['content']

        # Ekstrak data dari NextJS JSON payload menggunakan Regex
        match_rating = re.search(r'\\"Rating\\".*?\\"children\\":\[\\"([0-9\.]+)\\"', html)
        if not match_rating:
            match_rating = re.search(r'\\"Rating\\".*?\\"children\\":\\"([0-9\.]+)\\"', html)
        raw_rating = match_rating.group(1) if match_rating else "N/A"

        raw_genres = re.findall(r'\\"href\\":\\"/genre/[^\\"]+\\",\\"children\\":\\"([^\\"]+)\\"', html)

        # Synopsis panjang bisa didapat dari NextJS payload 
        raw_synopsis = "N/A"
        matches_synopsis = re.findall(r'\\"p\\",null,\{\\"children\\":\\"(.*?)\\"', html)
        for m in matches_synopsis:
            if len(m) > 50:
                raw_synopsis = m
                break
        
        # Link video untuk situs ini di-load dinamis oleh client / API
        # Sehingga tidak ada di HTML static. Kita kembalikan link halaman movie.
        raw_video_link = url

        movie_data = {
            'title': raw_title if raw_title else "",
            'type': 'film',
            'year': clean_year(raw_year) if clean_year(raw_year) != "N/A" else 2026,
            'rating': clean_rating(raw_rating) if clean_rating(raw_rating) != "N/A" else 0.0,
            'synopsis': raw_synopsis if raw_synopsis else "",
            'genres': raw_genres if raw_genres else [],
            'poster_url': raw_poster if raw_poster != "N/A" else "",
            'banner_url': raw_banner if raw_banner != "N/A" else "",
            'video_link': raw_video_link,
            'source_url': url
        }
        
        return movie_data

    def run(self, start_url, max_pages=config.MAX_PAGES_TO_SCRAPE):
        """Menjalankan proses scraping utama."""
        self.logger.info("Memulai proses scraping...")
        current_page_url = start_url
        all_movies = []
        
        try:
            movie_urls = []
            
            # Cek apakah menggunakan mode Sitemap atau mode Page HTML biasa
            if getattr(config, 'USE_SITEMAP', False):
                sitemap_url = getattr(config, 'SITEMAP_URL', "https://z2.idlixku.com/sitemap/1.xml")
                movie_urls = self.extract_urls_from_sitemap(sitemap_url)
                
                # Batasi jumlah scrape berdasarkan konfigurasi MAX_MOVIES_TO_SCRAPE
                max_movies = getattr(config, 'MAX_MOVIES_TO_SCRAPE', 50)
                if len(movie_urls) > max_movies:
                    self.logger.info(f"Membatasi scrape hanya ke {max_movies} film dari sitemap.")
                    movie_urls = movie_urls[:max_movies]
            else:
                for page in range(1, max_pages + 1):
                    # Ekstrak URL dari halaman katalog
                    new_urls = self.extract_movie_urls(current_page_url)
                    self.logger.info(f"Ditemukan {len(new_urls)} film baru di halaman {page}")
                    
                    if not new_urls:
                        self.logger.warning("Tidak ada URL film ditemukan, menghentikan scraping katalog.")
                        break
                    
                    movie_urls.extend(new_urls)
                    # break karena kita belum punya parameter query page yang valid dari html
                    break
            
            if not movie_urls:
                self.logger.warning("Tidak ada data URL baru yang bisa di-scrape.")
                return all_movies
                
            # Iterasi dan scrape setiap halaman detail
            for idx, movie_url in enumerate(movie_urls, 1):
                self.logger.info(f"Mengeksekusi ({idx}/{len(movie_urls)})...")
                movie_data = self.scrape_movie_detail(movie_url)
                if movie_data:
                    all_movies.append(movie_data)
                    self.logger.info(f"Berhasil scrape: {movie_data['title']}")
                
                # Delay agar tidak terkena rate limit
                time.sleep(config.DELAY_BETWEEN_REQUESTS)
                
        except KeyboardInterrupt:
            self.logger.warning("Scraping dihentikan secara manual (CTRL+C). Menyimpan data yang sudah didapat...")
            
        return all_movies
