import cloudscraper

scraper = cloudscraper.create_scraper()
url = "https://z2.idlixku.com/movie/alien-romulus-2024"
response = scraper.get(url)
with open("sample_detail_page.html", "w", encoding="utf-8") as f:
    f.write(response.text)
print("Saved to sample_detail_page.html")
