import os
import argparse
import config
from scraper import MovieScraper
from anime_scraper import AnimeScraper
from drakor_scraper import DrakorScraper
from drachin_scraper import DrachinScraper
from utils import save_to_json, save_to_csv, setup_logger

def main():
    parser = argparse.ArgumentParser(description="Movie, Anime, Drakor & Drachin Scraper")
    parser.add_argument('--mode', choices=['movie', 'anime', 'drakor', 'drachin'], default='movie', 
                        help="Pilih mode scraper: 'movie' untuk situs film, 'anime' untuk situs anime, 'drakor' untuk situs drakor, 'drachin' untuk situs drachin")
    parser.add_argument('--test', action='store_true', help="Gunakan mode TEST")
    args = parser.parse_args()

    logger = setup_logger(config.LOG_FILE)
    logger.info(f"=== Aplikasi Scraper Dimulai (Mode: {args.mode}) ===")
    
    # Pastikan folder output ada
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    
    if args.mode == 'anime':
        scraper = AnimeScraper()
        start_url = "TEST_FILE" if args.test else config.ANIME_START_PAGE
        json_out = os.path.join(config.OUTPUT_DIR, "animes.json")
        csv_out = os.path.join(config.OUTPUT_DIR, "animes.csv")
    elif args.mode == 'drakor':
        scraper = DrakorScraper()
        start_url = "TEST_FILE" if args.test else config.DRAKOR_START_PAGE
        json_out = os.path.join(config.OUTPUT_DIR, "drakors.json")
        csv_out = os.path.join(config.OUTPUT_DIR, "drakors.csv")
    elif args.mode == 'drachin':
        scraper = DrachinScraper()
        start_url = "TEST_FILE" if args.test else config.DRACHIN_START_PAGE
        json_out = os.path.join(config.OUTPUT_DIR, "drachins.json")
        csv_out = os.path.join(config.OUTPUT_DIR, "drachins.csv")
    else:
        scraper = MovieScraper()
        start_url = config.START_PAGE_URL
        json_out = config.JSON_OUTPUT
        csv_out = config.CSV_OUTPUT
    
    try:
        # Jalankan scraping
        results = scraper.run(start_url)
        
        if results:
            logger.info(f"Scraping selesai. Total data berhasil di-scrape: {len(results)}")
            
            # Simpan data ke JSON dan CSV secara incremental/append
            save_to_json(results, json_out)
            logger.info(f"Data disimpan ke {json_out}")
            
            save_to_csv(results, csv_out)
            logger.info(f"Data disimpan ke {csv_out}")
        else:
            logger.warning("Tidak ada data yang berhasil diekstrak.")
            
    except KeyboardInterrupt:
        logger.warning("Proses dihentikan secara manual (KeyboardInterrupt).")
    except Exception as e:
        logger.error(f"Terjadi error fatal: {str(e)}")
    finally:
        logger.info("=== Aplikasi Scraper Selesai ===")

if __name__ == "__main__":
    main()
