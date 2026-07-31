"""Download the official FY2025 DOL LCA disclosure workbook."""

from pathlib import Path
from urllib.request import urlretrieve


BASE_URL = "https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs"
FILENAMES = [f"LCA_Disclosure_Data_FY2025_Q{quarter}.xlsx" for quarter in range(1, 5)]
SOURCE_DIR = Path(__file__).resolve().parents[1] / "data" / "source"


def main() -> None:
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    for filename in FILENAMES:
        destination = SOURCE_DIR / filename
        if destination.exists():
            print(f"Source already exists: {destination}")
            continue
        url = f"{BASE_URL}/{filename}"
        print(f"Downloading {url}")
        urlretrieve(url, destination)
        print(f"Saved {destination} ({destination.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
