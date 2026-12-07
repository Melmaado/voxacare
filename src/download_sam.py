import sys
import urllib.request
import zipfile
from pathlib import Path

RAW_DIR = Path(__file__).parent.parent / "data" / "raw"
URL = ("https://www.vas.ehealth.fgov.be/websamcivics/samcivics/download/"
       "samv2-download?type=FULL&xsd={xsd}&version={version}")

def download(version: int, xsd: int = 6) -> Path:
    "Downloads and unzips one SAM v2 full export. The version is explicit, so the same export can be fetched again."
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    archive = RAW_DIR / f"sam_full_xsd{xsd}_v{version}.zip"
    folder = RAW_DIR / f"sam_full_xsd{xsd}_v{version}"
    if not archive.exists():
        urllib.request.urlretrieve(URL.format(xsd=xsd, version=version), archive)
    print(f"archive: {archive} ({archive.stat().st_size / 1e6:.1f} MB)")
    if not zipfile.is_zipfile(archive):
        raise ValueError(f"{archive} is not a zip: check the version number on the SAM Civics page")
    with zipfile.ZipFile(archive) as z:
        z.extractall(folder)
    for f in sorted(folder.iterdir()):
        print(f"  {f.name} ({f.stat().st_size / 1e6:.1f} MB)")
    return folder

if __name__ == "__main__":
    # Usage: python src/download_sam.py <version> [xsd]   (version: Export ID on the SAM Civics page)
    version = int(sys.argv[1])
    xsd = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    download(version, xsd)