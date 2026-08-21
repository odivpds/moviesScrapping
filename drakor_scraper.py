import time
import cloudscraper
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import os
import json
import re
import logging
import config

# Atur custom logger jika perlu
logger = logging.getLogger(__name__)

def clean_text(text):
    if not text:
        return ""
    # Mengganti karakter tidak standar
    text = text.replace('\u00a0', ' ')
    text = text.replace('', '')
    return " ".join(text.split()).strip()

class DrakorScraper:
    def __init__(self):
        # Cloudscraper digunakan untuk mem-bypass anti-bot (Cloudflare, dll)
        self.scraper = cloudscraper.create_scraper(
            browser={
                'browser': 'chrome',
                'platform': 'windows',
                'desktop': True
            }
        )
        self.logger = logging.getLogger('DrakorScraper')
        
        # Inisialisasi set untuk menyimpan URL yang sudah discrape agar tidak duplikat
        self.scraped_urls = set()
        
        # Load JSON
        drakor_json = os.path.join(config.OUTPUT_DIR, "drakors.json")
        if os.path.exists(drakor_json):
            try:
                with open(drakor_json, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for item in data:
                        if 'source_url' in item:
                            self.scraped_urls.add(item['source_url'])
                self.logger.info(f"Berhasil memuat {len(self.scraped_urls)} histori URL Drakor dari eksekusi sebelumnya.")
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

    def extract_drakor_urls(self, page_url):
        """Mengambil daftar URL detail drakor dari halaman katalog."""
        self.logger.info(f"Mengekstrak URL dari halaman: {page_url}")
        html = self.get_html(page_url)
        if not html:
            return [], 0
            
        soup = BeautifulSoup(html, 'html.parser')
        urls = []
        
        links = soup.select(config.DRAKOR_SELECTORS.get('list_items', 'ul.list-episode-item li a.img'))
        for link in links:
            href = link.get('href')
            if href:
                full_url = urljoin(page_url, href)
                if full_url not in self.scraped_urls:
                    urls.append(full_url)
                    self.scraped_urls.add(full_url)
                    
        return urls, len(links)

    def scrape_drakor_detail(self, url):
        """Mengekstrak metadata beserta daftar episode dari halaman detail Drakor."""
        self.logger.info(f"Scraping detail drakor: {url}")
        html = self.get_html(url)
        if not html:
            return None
        
        soup = BeautifulSoup(html, 'html.parser')
        sels = config.DRAKOR_SELECTORS

        title_elem = soup.select_one(sels.get('title', 'h1'))
        title = clean_text(title_elem.text) if title_elem else "N/A"
        
        poster_elem = soup.select_one(sels.get('poster', '.img img'))
        poster_url = poster_elem.get('src') if poster_elem else "N/A"
        if poster_url.startswith('//'):
            poster_url = 'https:' + poster_url
            
        info_paragraphs = soup.select(sels.get('info_p', '.info p'))
        
        synopsis = ""
        genres = []
        year = 2026
        rating = "0.0" 
        
        for i, p in enumerate(info_paragraphs):
            text = clean_text(p.text)
            if "Description:" in text:
                if len(text) > 15:
                    synopsis = text.replace("Description:", "").strip()
                elif i + 1 < len(info_paragraphs):
                    synopsis = clean_text(info_paragraphs[i+1].text)
            elif "Genre:" in text or "Genre :" in text:
                g_str = text.split("Genre:")[-1].strip()
                if g_str.startswith(":"): g_str = g_str[1:].strip()
                genres = [g.strip() for g in g_str.split(';')]
            elif "Released:" in text or "Released :" in text:
                y_str = text.split("Released:")[-1].strip()
                if y_str.startswith(":"): y_str = y_str[1:].strip()
                y_str = re.sub(r'[^0-9]', '', y_str)
                if y_str: year = int(y_str)

        episodes = []
        episode_elems = soup.select(sels.get('episode_list', 'ul.all-episode li a'))
        
        for ep in episode_elems:
            ep_url = ep.get('href', '')
            if ep_url.startswith('//'):
                ep_url = 'https:' + ep_url
                
            title_elem_ep = ep.select_one('h3')
            ep_title = clean_text(title_elem_ep.text) if title_elem_ep else "N/A"
            
            time_elem = ep.select_one('span.time')
            ep_date = clean_text(time_elem.text) if time_elem else "N/A"
            
            ep_number = "N/A"
            if "Episode" in ep_title:
                ep_number = ep_title.split("Episode")[-1].strip()
            
            if ep_url:
                episodes.append({
                    "episode_number": ep_number,
                    "title": ep_title,
                    "date": ep_date,
                    "source_url": ep_url
                })
        
        episodes.reverse()

        drakor_data = {
            'title': title if title != "N/A" else "",
            'type': 'series',
            'media_format': 'Drama Korea',  
            'synopsis': synopsis if synopsis != "N/A" else "",
            'year': year,
            'rating': rating,
            'poster_url': poster_url if poster_url != "N/A" else "",
            'banner_url': "",
            'genres': genres,
            'source_url': url,
            'total_episodes': len(episodes),
            'episodes': episodes
        }
        
        return drakor_data

    def run(self, start_url=None, max_pages=getattr(config, 'MAX_DRAKOR_PAGES_TO_SCRAPE', 1)):
        """Menjalankan proses scraping khusus untuk drakor."""
        self.logger.info("Memulai proses scraping Drakor (Dramacool)...")
        current_page_url = start_url or config.DRAKOR_START_PAGE
        all_drakors = []
        
        try:
            drakor_urls = []
            
            if start_url == "TEST_FILE":
                drakor_urls = ["https://dramacool.co.at/drama-detail/a-bona-fide-killer-2026/"]
            else:
                for page in range(1, max_pages + 1):
                    page_url = current_page_url if page == 1 else f"{current_page_url}/?page={page}"
                    
                    urls, total_links = self.extract_drakor_urls(page_url)
                    self.logger.info(f"Ditemukan {len(urls)} drakor baru di halaman {page}")
                    
                    if total_links == 0:
                        self.logger.warning("Tidak ada URL drakor ditemukan di halaman ini, menghentikan scraping katalog.")
                        break
                    
                    if not urls:
                        self.logger.info("Semua drakor di halaman ini sudah pernah di-scrape, lanjut ke halaman berikutnya...")
                        continue
                        
                    drakor_urls.extend(urls)
                    
            if not drakor_urls:
                self.logger.warning("Tidak ada data URL baru yang bisa di-scrape.")
                return all_drakors
                
            for idx, d_url in enumerate(drakor_urls, 1):
                self.logger.info(f"Mengeksekusi ({idx}/{len(drakor_urls)})...")
                drakor_data = self.scrape_drakor_detail(d_url)
                if drakor_data:
                    all_drakors.append(drakor_data)
                    self.logger.info(f"Berhasil scrape: {drakor_data['title']} dengan {len(drakor_data['episodes'])} episode.")
                
                time.sleep(config.DELAY_BETWEEN_REQUESTS)
                
        except KeyboardInterrupt:
            self.logger.warning("Scraping dihentikan secara manual (CTRL+C).")
            
        return all_drakors
