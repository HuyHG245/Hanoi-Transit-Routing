"""Step 2: read-only data audit. No cleaning or merging yet."""
from pathlib import Path, PurePosixPath
import gzip
import json
import zipfile
import hashlib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = {
    'routes.txt': ['route_id'],
    'trips.txt': ['trip_id', 'route_id'],
    'stops.txt': ['stop_id', 'stop_lat', 'stop_lon'],
    'stop_times.txt': ['trip_id', 'stop_id', 'stop_sequence', 'arrival_time'],
}

def gtfs_seconds(value):
    parts = str(value).split(':')
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        return None
    h, m, s = map(int, parts)
    return h*3600 + m*60 + s if m < 60 and s < 60 else None

def audit_gtfs(path):
    tables = {}
    with zipfile.ZipFile(path) as z:
        for name, cols in REQUIRED.items():
            matches = [p for p in z.namelist() if PurePosixPath(p).name == name]
            if len(matches) != 1:
                raise ValueError(f'Expected one {name}, found {len(matches)}')
            with z.open(matches[0]) as f:
                df = pd.read_csv(f, dtype=str, keep_default_na=False, encoding='utf-8-sig')
            missing = set(cols) - set(df.columns)
            if missing:
                raise ValueError(f'{name}: missing {sorted(missing)}')
            tables[name] = df
    routes, trips, stops, times = (tables[n] for n in REQUIRED)
    lat = pd.to_numeric(stops.stop_lat, errors='coerce')
    lon = pd.to_numeric(stops.stop_lon, errors='coerce')
    invalid_coords = ~(lat.between(-90,90) & lon.between(-180,180))
    trip_map = trips.drop_duplicates('trip_id').set_index('trip_id').route_id
    mapped_routes = times.trip_id.map(trip_map)
    # Feed-specific diagnostic; not a general GTFS requirement.
    prefixes = times.stop_id.str.extract(r'^(.+)_S[0-9]+$', expand=False)
    comparable = prefixes.notna() & mapped_routes.notna()
    mismatch = comparable & prefixes.ne(mapped_routes)
    arrival = pd.to_numeric(times.arrival_time.map(gtfs_seconds), errors='coerce')
    sequence = pd.to_numeric(times.stop_sequence, errors='coerce')
    ordered = pd.DataFrame({'trip': times.trip_id, 'sequence': sequence, 'arrival': arrival}).sort_values(['trip','sequence'])
    return {
        'tables': {name: {'rows':len(df), 'columns':list(df.columns), 'blank_counts':{c:int(df[c].str.strip().eq('').sum()) for c in df}, 'unique_counts':{c:int(df[c].nunique()) for c in df}} for name,df in tables.items()},
        'duplicate_route_ids': int(routes.route_id.duplicated().sum()),
        'duplicate_trip_ids': int(trips.trip_id.duplicated().sum()),
        'duplicate_stop_ids': int(stops.stop_id.duplicated().sum()),
        'trips_unknown_route': int((~trips.route_id.isin(routes.route_id)).sum()),
        'stop_times_unknown_trip': int((~times.trip_id.isin(trips.trip_id)).sum()),
        'stop_times_unknown_stop': int((~times.stop_id.isin(stops.stop_id)).sum()),
        'unused_stops': int((~stops.stop_id.isin(times.stop_id)).sum()),
        'invalid_coordinates': int(invalid_coords.sum()),
        'unique_valid_coordinates': int(pd.DataFrame({'lat':lat,'lon':lon})[~invalid_coords].drop_duplicates().shape[0]),
        'prefix_comparable_rows': int(comparable.sum()),
        'prefix_mismatch_rows': int(mismatch.sum()),
        'prefix_mismatch_rate_pct_all_rows': round(100*int(mismatch.sum())/len(times),4) if len(times) else None,
        'prefix_mismatch_routes': sorted(mapped_routes[mismatch].dropna().unique().tolist()),
        'invalid_arrival_time': int(arrival.isna().sum()),
        'invalid_stop_sequence': int((sequence.isna() | (sequence<0) | (sequence%1!=0)).sum()),
        'duplicate_trip_sequences': int(times.duplicated(['trip_id','stop_sequence']).sum()),
        'negative_arrival_deltas': int((ordered.groupby('trip').arrival.diff()<0).sum()),
    }

def json_shape(obj):
    if isinstance(obj, dict):
        return {'type':'object', 'fields':{k:{'type':type(v).__name__, **({'length':len(v)} if isinstance(v,(list,dict)) else {}), **({'first_item_keys':list(v[0])} if isinstance(v,list) and v and isinstance(v[0],dict) else {})} for k,v in obj.items()}}
    return {'type':type(obj).__name__, 'length':len(obj) if isinstance(obj,list) else None, 'first_item_keys':list(obj[0]) if isinstance(obj,list) and obj and isinstance(obj[0],dict) else None}

def audit_all(raw):
    report = {}
    for name in ('hanoi_gtfs_am.zip','hanoi_gtfs_md.zip','hanoi_gtfs_pm.zip','hanoi-transit.json.gz','manifest.json','timbus.pdf'):
        path = raw / name
        if not path.is_file():
            report[name] = {'status':'missing'}
            continue
        try:
            if name.endswith('.zip'):
                details = audit_gtfs(path)
            elif name.endswith('.gz'):
                with gzip.open(path,'rt',encoding='utf-8') as f:
                    details = json_shape(json.load(f))
            elif name.endswith('.json'):
                details = json_shape(json.loads(path.read_text(encoding='utf-8')))
            else:
                import pdfplumber
                with pdfplumber.open(path) as pdf:
                    details = {'pages':len(pdf.pages),'pages_with_text':sum(bool((p.extract_text() or '').strip()) for p in pdf.pages)}
            report[name] = {'status':'inspected','sha256':hashlib.sha256(path.read_bytes()).hexdigest(), **details}
        except Exception as exc:
            report[name] = {'status':'error','error':str(exc)}
    return report

def main():
    report = audit_all(ROOT/'data'/'raw')
    output = ROOT/'outputs'/'data_audit.json'
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    for name, info in report.items():
        print(name, info['status'], info.get('error',''))
    print('Report:', output)
    return int(any(x['status']!='inspected' for x in report.values()))

if __name__ == '__main__':
    raise SystemExit(main())
