import os
import json
import csv
import logging
import re

def setup_logger(log_file):
    """Konfigurasi logging ke file dan console."""
    logger = logging.getLogger("MovieScraper")
    logger.setLevel(logging.INFO)
    
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setFormatter(formatter)
    
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    
    if not logger.handlers:
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
    return logger

def clean_text(text):
    """Membersihkan whitespace berlebih dari teks."""
    if not text:
        return "N/A"
    cleaned = re.sub(r'\s+', ' ', text).strip()
    return cleaned if cleaned else "N/A"

def clean_rating(text):
    """Mengekstrak angka rating dari teks (contoh: 'Rating: 7.5' -> 7.5)."""
    if not text:
        return "N/A"
    match = re.search(r'\d+(\.\d+)?', text)
    if match:
        return float(match.group())
    return "N/A"

def clean_year(text):
    """Mengekstrak tahun rilis dari teks."""
    if not text:
        return "N/A"
    match = re.search(r'\b(19|20)\d{2}\b', text)
    if match:
        return int(match.group())
    return "N/A"

def save_to_json(data, filename):
    """Menyimpan data ke file JSON secara incremental."""
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    
    existing_data = []
    if os.path.exists(filename):
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                existing_data = json.load(f)
        except json.JSONDecodeError:
            pass
            
    existing_data.extend(data)
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(existing_data, f, ensure_ascii=False, indent=4)

def save_to_csv(data, filename):
    """Menyimpan data ke file CSV (incremental append)."""
    if not data:
        return
        
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    file_exists = os.path.isfile(filename)
    
    keys = data[0].keys()
    
    with open(filename, 'a' if file_exists else 'w', newline='', encoding='utf-8') as f:
        dict_writer = csv.DictWriter(f, fieldnames=keys)
        if not file_exists:
            dict_writer.writeheader()
        dict_writer.writerows(data)
