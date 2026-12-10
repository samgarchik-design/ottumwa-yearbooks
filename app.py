# @title
# 1. Install PDF search tools in the cloud session
!pip install pymupdf beautifulsoup4 requests pandas -q

import os, re, time, requests, fitz, pandas as pd
from bs4 import BeautifulSoup
from google.colab import widgets

BASE_URL = "https://www.iowaheritage.org"
COLLECTION_URL = f"{BASE_URL}/items/browse?collection=110&sort_field=Dublin+Core%2CTitle"
SAVE_DIR = "./yearbooks"
os.makedirs(SAVE_DIR, exist_ok=True)

# 2. Download all yearbooks from the collection directly to the cloud
print("Fetching yearbook catalog...")
session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0 Archive Research"})

items = []
page = 1
while True:
    resp = session.get(f"{COLLECTION_URL}&page={page}")
    if resp.status_code != 200: break
    soup = BeautifulSoup(resp.text, "html.parser")
    links = soup.select('div.item h2 a, h2 a[href*="/items/show/"]')
    if not links: break
    for a in links:
        items.append((a.get_text(strip=True), a['href'] if a['href'].startswith('http') else BASE_URL + a['href']))
    if not soup.find('a', string=re.compile(r'Next', re.I)): break
    page += 1

print(f"Found {len(items)} volumes. Downloading to cloud...")
for title, url in items:
    clean_title = re.sub(r'[\\/*?:"<>|]', "", title).strip() + ".pdf"
    dest = os.path.join(SAVE_DIR, clean_title)
    if os.path.exists(dest): continue

    item_page = session.get(url)
    item_soup = BeautifulSoup(item_page.text, "html.parser")
    pdf_tag = item_soup.find('a', href=lambda h: h and ('.pdf' in h.lower() or '/files/original/' in h))

    if pdf_tag:
        pdf_url = pdf_tag['href'] if pdf_tag['href'].startswith('http') else BASE_URL + pdf_tag['href']
        with open(dest, "wb") as f:
            f.write(session.get(pdf_url).content)
        print(f"Downloaded: {clean_title}")

print("\n✅ All yearbooks ready for searching!")

from google.colab import drive
drive.mount('/content/drive')

import os

# 1. Check if files are in temporary Colab storage
temp_files = os.listdir('./yearbooks') if os.path.exists('./yearbooks') else []
print(f"📁 Files in temporary storage: {len(temp_files)} PDFs")

# 2. Check if Google Drive is mounted
drive_mounted = os.path.exists('/content/drive/MyDrive')
print(f"☁️ Is Google Drive connected: {drive_mounted}")

# 3. Check if folder exists in Google Drive
drive_path = '/content/drive/MyDrive/Ottumwa_Yearbooks'
drive_files = os.listdir(drive_path) if os.path.exists(drive_path) else []
print(f"📂 Files inside Google Drive 'Ottumwa_Yearbooks': {len(drive_files)} PDFs")

import shutil

# Make the folder and copy everything
os.makedirs('/content/drive/MyDrive/Ottumwa_Yearbooks', exist_ok=True)
!cp -r ./yearbooks/* /content/drive/MyDrive/Ottumwa_Yearbooks/

print("Done copying to Google Drive!")
