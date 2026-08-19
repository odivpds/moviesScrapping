import os
import config
from scraper import MovieScraper
from utils import save_to_json, save_to_csv, setup_logger

def main():
    logger = setup_logger(config.LOG_FILE)
    logger.info("=== Aplikasi Movie Scraper Dimulai ===")
    
    # Pastikan folder output ada
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    
    scraper = MovieScraper()
    
    try:
        # Jalankan scraping berdasarkan URL target (Halaman 1)
        results = scraper.run(config.START_PAGE_URL)
        
        if results:
            logger.info(f"Scraping selesai. Total film berhasil di-scrape: {len(results)}")
            
            # Simpan data ke JSON dan CSV secara incremental/append
            save_to_json(results, config.JSON_OUTPUT)
            logger.info(f"Data disimpan ke {config.JSON_OUTPUT}")
            
            save_to_csv(results, config.CSV_OUTPUT)
            logger.info(f"Data disimpan ke {config.CSV_OUTPUT}")
        else:
            logger.warning("Tidak ada data yang berhasil diekstrak.")
            
    except KeyboardInterrupt:
        logger.warning("Proses dihentikan secara manual (KeyboardInterrupt).")
    except Exception as e:
        logger.error(f"Terjadi error fatal: {str(e)}")
    finally:
        logger.info("=== Aplikasi Movie Scraper Selesai ===")

if __name__ == "__main__":
    main()
