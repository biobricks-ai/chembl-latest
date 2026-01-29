import requests
import re
import os
from urllib.parse import urljoin
import sys

def download_file(url, dest_path):
    print(f"Downloading {url} to {dest_path}")
    with requests.get(url, stream=True) as r:
        r.raise_for_status()
        with open(dest_path, 'wb') as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)
    print("Download complete")

def main():
    base_url = "https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb/latest/"
    print(f"Fetching file list from {base_url}")
    
    response = requests.get(base_url)
    response.raise_for_status()
    content = response.text
    
    # Find the sqlite tar.gz file
    # Pattern: chembl_[version]_sqlite.tar.gz
    match = re.search(r'href="(chembl_\d+_sqlite\.tar\.gz)"', content)
    
    if not match:
        print("Could not find sqlite tar.gz file in the file list.")
        sys.exit(1)
        
    filename = match.group(1)
    file_url = urljoin(base_url, filename)
    
    os.makedirs("download", exist_ok=True)
    dest_path = os.path.join("download", filename)
    
    if os.path.exists(dest_path):
        print(f"File {dest_path} already exists. Skipping download.")
    else:
        download_file(file_url, dest_path)

if __name__ == "__main__":
    main()
