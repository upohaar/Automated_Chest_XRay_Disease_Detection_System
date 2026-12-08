
import urllib.request
from urllib.parse import urljoin, urlparse
from html.parser import HTMLParser
from pathlib import Path
import time

# Official NLM dataset URLs
BASE_URL = (
    "https://data.lhncbc.nlm.nih.gov/public/"
    "Tuberculosis-Chest-X-ray-Datasets/"
    "Shenzhen-Hospital-CXR-Set/"
)

IMAGE_URL = BASE_URL + "CXR_png/"
READING_URL = BASE_URL + "ClinicalReadings/"

# Project folders
PROJECT_DIR = Path(__file__).resolve().parents[1]

IMAGE_DIR = PROJECT_DIR / "data" / "raw" / "Shenzhen" / "images"
READING_DIR = PROJECT_DIR / "data" / "raw" / "Shenzhen" / "clinical_readings"
DOC_DIR = PROJECT_DIR / "data" / "raw" / "Shenzhen" / "documentation"

for folder in [IMAGE_DIR, READING_DIR, DOC_DIR]:
    folder.mkdir(parents=True, exist_ok=True)


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            for key, value in attrs:
                if key == "href":
                    self.links.append(value)


def get_files(folder_url, extension):
    request = urllib.request.Request(
        folder_url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(request, timeout=60) as response:
        html = response.read().decode("utf-8", errors="ignore")

    parser = LinkParser()
    parser.feed(html)

    return [
        urljoin(folder_url, link)
        for link in parser.links
        if link.lower().endswith(extension)
    ]


def download_files(urls, destination):
    total = len(urls)
    successful = 0
    failed = []

    print(f"\nFound {total} files.")

    for index, url in enumerate(urls, start=1):
        filename = Path(urlparse(url).path).name
        filepath = destination / filename

        if filepath.exists() and filepath.stat().st_size > 0:
            successful += 1
            continue

        for attempt in range(3):
            try:
                request = urllib.request.Request(
                    url,
                    headers={"User-Agent": "Mozilla/5.0"}
                )

                with urllib.request.urlopen(
                    request, timeout=90
                ) as response:
                    data = response.read()

                with open(filepath, "wb") as file:
                    file.write(data)

                successful += 1
                break

            except Exception as error:
                if attempt == 2:
                    failed.append(filename)
                    print(f"\nFailed: {filename} - {error}")
                else:
                    time.sleep(3)

        if index % 20 == 0 or index == total:
            print(
                f"Progress: {index}/{total} | "
                f"Successful: {successful} | "
                f"Failed: {len(failed)}"
            )

    return successful, failed


def main():
    print("Starting Shenzhen Dataset Download...")

    print("\nDownloading X-ray images...")
    image_files = get_files(IMAGE_URL, ".png")
    image_success, image_failed = download_files(
        image_files, IMAGE_DIR
    )

    print("\nDownloading clinical readings...")
    reading_files = get_files(READING_URL, ".txt")
    reading_success, reading_failed = download_files(
        reading_files, READING_DIR
    )

    print("\nDownloading documentation...")
    documentation_files = [
        BASE_URL + "NLM-ChinaCXRSet-ReadMe.docx"
    ]

    doc_success, doc_failed = download_files(
        documentation_files, DOC_DIR
    )

    print("\n========== DOWNLOAD SUMMARY ==========")
    print(f"Images: {image_success}/{len(image_files)}")
    print(f"Clinical readings: {reading_success}/{len(reading_files)}")
    print(f"Documentation: {doc_success}/1")
    print(f"Failed files: {len(image_failed) + len(reading_failed) + len(doc_failed)}")

    print("\nDownload process finished.")


if __name__ == "__main__":
    main()
