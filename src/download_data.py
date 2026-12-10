"""Download pinned sources without modifying existing raw data."""
from pathlib import Path
from urllib.request import Request, urlopen
import gzip
import hashlib
import json
import shutil
import zipfile

RAW = Path(__file__).resolve().parents[1] / 'data' / 'raw'
WB = 'https://datacatalogfiles.worldbank.org/ddh-published/0038236/1/'
TD = 'https://github.com/mittohoa/toidi-data/releases/download/data-20260927-2251/'
SOURCES = {
    'hanoi_gtfs_am.zip': (WB + 'DR0046582/hanoi_gtfs_am.zip', None),
    'hanoi_gtfs_md.zip': (WB + 'DR0046583/hanoi_gtfs_md.zip', None),
    'hanoi_gtfs_pm.zip': (WB + 'DR0046584/hanoi_gtfs_pm.zip', None),
    'hanoi-transit.json.gz': (TD + 'hanoi-transit.json.gz', '363da80ab04b2a672e6dac7a0a49e059043f20158d12c123a78903d6630de541'),
    'manifest.json': (TD + 'manifest.json', '14ce7e1dc8cf881f5c9ea1d00f0e75a3ffeafc27906bf57b5f223d84a7b01684'),
}

def validate(path, name, digest):
    if digest and hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError('SHA-256 mismatch')
    if name.endswith('.zip'):
        with zipfile.ZipFile(path) as z:
            if z.testzip() is not None:
                raise ValueError('Corrupt ZIP')
    elif name.endswith('.gz'):
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            json.load(f)
    elif name.endswith('.json'):
        json.loads(path.read_text(encoding='utf-8'))

def main():
    RAW.mkdir(parents=True, exist_ok=True)
    failed = False
    for name, (url, digest) in SOURCES.items():
        target, temp = RAW / name, RAW / (name + '.part')
        try:
            if target.exists():
                validate(target, name, digest)
                print('[EXISTS]', name)
                continue
            with urlopen(Request(url, headers={'User-Agent': 'HanoiTransitAcademic/1.0'}), timeout=60) as response, temp.open('wb') as out:
                shutil.copyfileobj(response, out)
            validate(temp, name, digest)
            temp.replace(target)
            print('[OK]', name)
        except Exception as exc:
            failed = True
            print('[FAILED]', name, exc)
            temp.unlink(missing_ok=True)
    if not (RAW / 'timbus.pdf').exists():
        print('[MANUAL] Save Timbus fleets.aspx as data/raw/timbus.pdf')
    return int(failed)

if __name__ == '__main__':
    raise SystemExit(main())
