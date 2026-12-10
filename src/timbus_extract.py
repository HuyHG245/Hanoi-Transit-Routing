"""Extract Timbus route metadata from the supplied Chrome PDF snapshot.
Do not interpret street names as stops, or zero fares as verified free travel.
"""
from pathlib import Path
import re
import csv
import json
from collections import Counter
import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
HEADER = re.compile(r'^TUYẾN\s*\[([^\]]+)\]\s*(.*)$', re.I | re.M)
FARE = re.compile(r'Giá\s+vé\s+([\d., ]+)\s*đ\s*/\s*lượt', re.I)
HEADWAY = re.compile(r'(?<!\d)(\d+(?:\s*[-–]\s*\d+)*)\s*[-–]?\s*phút\s*/\s*(?:chuyến|lượt)', re.I)


def extract(path):
    pages = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            # The snapshot's body is Arial 9.75pt; overlapping footer is 9pt.
            # Retain body even at the bottom of the page.
            body = page.filter(lambda obj: obj.get('object_type') != 'char' or abs(obj.get('size', 0) - 9.75) < .05)
            pages.append(body.extract_text() or '')
    text = '\n\f\n'.join(pages)
    matches = list(HEADER.finditer(text))
    rows = []
    for i, m in enumerate(matches):
        block = text[m.end():matches[i+1].start() if i+1 < len(matches) else len(text)]
        code, name = m.group(1).strip().upper(), m.group(2).strip()
        # Restrict metadata parsing to the text preceding route descriptions.
        meta = re.split(r'Lộ trình chiều (?:đi|về)', block, maxsplit=1, flags=re.I)[0]
        # A long multi-line route description can precede its vertically centered label;
        # only explicitly labeled fares and minute/chuyen patterns are accepted.
        fares = FARE.findall(meta)
        fare = int(re.sub(r'\D', '', fares[0])) if len(fares) == 1 else None
        # In the PDF, multi-line intervals may contain the label 'Xí nghiệp ... cách'.
        # Find the interval using the right-hand column separately below if needed.
        head_text = re.sub(r"(?m)^Xí nghiệp[^\n]*cách\s*$", "", meta)
        heads = HEADWAY.findall(head_text)
        vals = [int(x) for x in re.findall(r'\d+', heads[0])] if len(heads) == 1 else []
        hours = re.findall(r'\b\d{1,2}h\d{2}\s*[-–]\s*\d{1,2}h\d{2}\b', meta, re.I)
        flags = []
        if not hours: flags.append('service_hours_missing')
        if fare is None: flags.append('fare_missing_or_ambiguous')
        if fare == 0: flags.append('zero_fare_needs_review')
        if not vals: flags.append('headway_missing_or_ambiguous')
        if code == '6969' or re.search(r'\bBA Test\b', meta, re.I) or 'TUYẾN TEST' in name.upper(): flags.append('test_record_exclude')
        rows.append(dict(route_code=code, route_name=name, fare_reported_vnd=fare,
                         fare_usable_vnd=fare if fare is not None and fare > 0 and 'test_record_exclude' not in flags else None,
                         headway_min_minutes=min(vals) if vals else None,
                         headway_max_minutes=max(vals) if vals else None,
                         headway_raw='-'.join(map(str, vals)),
                         service_hours_raw='; '.join(hours),
                         source_page=text[:m.start()].count('\f')+1,
                         review_flags=';'.join(flags), source='timbus_pdf'))
    return rows


def main():
    rows = extract(ROOT / 'data/raw/timbus.pdf')
    if not rows: raise ValueError('No route headers found; verify the PDF layout.')
    out = ROOT / 'data/processed/timbus_routes.csv'
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    report = {'records': len(rows), 'unique_codes': len({r['route_code'] for r in rows}),
              'flags': dict(Counter(flag for r in rows for flag in r['review_flags'].split(';') if flag))}
    print(json.dumps(report, ensure_ascii=False, indent=2)); print(out)

if __name__ == '__main__': main()
