"""Step 3B: normalize the historical GTFS feeds without modifying raw data."""
from pathlib import Path
import hashlib
import json
import re
import zipfile
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = {
    'routes.txt': ['route_id', 'route_long_name', 'route_type'],
    'trips.txt': ['trip_id', 'route_id', 'service_id'],
    'stops.txt': ['stop_id', 'stop_name', 'stop_lat', 'stop_lon'],
    'stop_times.txt': ['trip_id', 'stop_id', 'stop_sequence', 'arrival_time', 'departure_time'],
}


def seconds(s):
    if not re.fullmatch(r'\d+:\d{2}:\d{2}', str(s)):
        return None
    h, m, s = map(int, s.split(':'))
    return 3600*h + 60*m + s if m < 60 and s < 60 else None


def read_feed(path):
    tables = {}
    with zipfile.ZipFile(path) as z:
        for name, columns in REQUIRED.items():
            members = [n for n in z.namelist() if n.rsplit('/', 1)[-1] == name]
            if len(members) != 1:
                raise ValueError(f'{name}: expected exactly one file')
            with z.open(members[0]) as f:
                df = pd.read_csv(f, dtype=str, keep_default_na=False, encoding='utf-8-sig')
            missing = set(columns) - set(df.columns)
            if missing:
                raise ValueError(f'{name}: missing columns {sorted(missing)}')
            tables[name] = df[columns].copy()
    return tables


def prepare(path, period):
    tables = read_feed(path)
    routes, trips, stops, times = (tables[n] for n in REQUIRED)
    for df, col in [(routes, 'route_id'), (trips, 'trip_id'), (stops, 'stop_id')]:
        if df[col].duplicated().any() or df[col].str.strip().eq('').any():
            raise ValueError(f'{col}: duplicate or empty identifier; resolve before normalization')
    routes[['route_code', 'direction']] = routes.route_id.str.extract(r'^(.+)_([12])$')
    stops['stop_lat'] = pd.to_numeric(stops.stop_lat, errors='coerce')
    stops['stop_lon'] = pd.to_numeric(stops.stop_lon, errors='coerce')
    valid_coords = stops.stop_lat.between(-90, 90) & stops.stop_lon.between(-180, 180)
    valid_stops = set(stops.loc[valid_coords, 'stop_id'])
    valid_routes = set(routes.loc[routes.route_code.notna(), 'route_id'])
    trip_info = trips.set_index('trip_id')
    times['route_id'] = times.trip_id.map(trip_info.route_id)
    times['service_id'] = times.trip_id.map(trip_info.service_id)
    times['sequence'] = pd.to_numeric(times.stop_sequence, errors='coerce')
    times['arrival_s'] = pd.to_numeric(times.arrival_time.map(seconds), errors='coerce')
    times['departure_s'] = pd.to_numeric(times.departure_time.map(seconds), errors='coerce')
    prefixes = times.stop_id.str.extract(r'^(.+)_S\d+$', expand=False)
    # Feed-specific identifier convention, not a general GTFS requirement.
    checks = {
        'unknown_trip': ~times.trip_id.isin(trips.trip_id),
        'unknown_or_unrecognized_route': ~times.route_id.isin(valid_routes),
        'invalid_stop': ~times.stop_id.isin(valid_stops),
        'prefix_mismatch': prefixes.notna() & times.route_id.notna() & prefixes.ne(times.route_id),
        'invalid_sequence': times.sequence.isna() | (times.sequence < 0) | (times.sequence % 1 != 0),
        'duplicate_sequence': times.duplicated(['trip_id', 'sequence'], keep=False),
        'invalid_time': times.arrival_s.isna() | times.departure_s.isna() | (times.departure_s < times.arrival_s),
    }
    rejected = {}
    for reason, mask in checks.items():
        for trip in times.loc[mask, 'trip_id'].unique():
            rejected.setdefault(trip, set()).add(reason)
    # Quarantine entire affected route-directions for AM, as agreed in Step 3A.
    suspect_routes = set(times.loc[checks['prefix_mismatch'], 'route_id'].dropna())
    if period == 'AM':
        for trip in trips.loc[trips.route_id.isin(suspect_routes), 'trip_id']:
            rejected.setdefault(trip, set()).add('AM_route_quarantine')
    for trip in trips.loc[~trips.trip_id.isin(times.trip_id), 'trip_id']:
        rejected.setdefault(trip, set()).add('no_stop_times')
    clean = times.loc[~times.trip_id.isin(rejected)].sort_values(['trip_id', 'sequence']).copy()
    clean['next_arrival_s'] = clean.groupby('trip_id').arrival_s.shift(-1)
    clean['next_sequence'] = clean.groupby('trip_id').sequence.shift(-1)
    # GTFS sequence need not be consecutive; only strict ascending order is required.
    for trip in clean.loc[clean.next_arrival_s.lt(clean.departure_s), 'trip_id'].unique():
        rejected.setdefault(trip, set()).add('negative_ride_time')
    for trip, count in clean.groupby('trip_id').size().items():
        if count < 2:
            rejected.setdefault(trip, set()).add('fewer_than_two_stops')
    clean = clean.loc[~clean.trip_id.isin(rejected)].copy()
    patterns, pattern_stops, ride_samples, departures = {}, [], [], []
    for trip, g in clean.groupby('trip_id', sort=True):
        route = g.route_id.iloc[0]
        ids = tuple(g.stop_id)
        key = (route, ids)
        if key not in patterns:
            pid = 'wb:' + hashlib.sha256(json.dumps(key, ensure_ascii=False).encode()).hexdigest()[:24]
            patterns[key] = pid
            pattern_stops.extend((pid, route, i, sid) for i, sid in enumerate(ids))
        pid = patterns[key]
        dep = g.departure_s.to_numpy()
        arr = g.arrival_s.to_numpy()
        departures.append((period, pid, route, g.service_id.iloc[0], trip, int(dep[0])))
        for i in range(len(ids)-1):
            ride_samples.append((period, pid, route, i, ids[i], ids[i+1], float(arr[i+1]-dep[i])))
    ps = pd.DataFrame(pattern_stops, columns=['pattern_id','route_id','position','stop_id'])
    samples = pd.DataFrame(ride_samples, columns=['period','pattern_id','route_id','from_position','from_stop_id','to_stop_id','ride_s'])
    group = ['period','pattern_id','route_id','from_position','from_stop_id','to_stop_id']
    edges = samples.groupby(group, as_index=False).ride_s.agg(ride_mean_s='mean', ride_median_s='median', sample_count='size')
    edges['source'] = 'world_bank_gtfs_historical'
    edges['zero_ride_time_review'] = edges.ride_mean_s.eq(0)
    deps = pd.DataFrame(departures, columns=['period','pattern_id','route_id','service_id','trip_id','first_departure_s'])
    deps = deps.sort_values(['pattern_id','service_id','first_departure_s'])
    deps['headway_s'] = deps.groupby(['pattern_id','service_id']).first_departure_s.diff()
    hw = deps.loc[deps.headway_s.gt(0)].groupby(['period','pattern_id','route_id','service_id'], as_index=False).headway_s.agg(headway_median_s='median', sample_count='size')
    hw['estimated_wait_s'] = hw.headway_median_s / 2
    hw['source'] = 'world_bank_gtfs_historical'
    quarantine = pd.DataFrame([(k, trip_info.route_id.get(k, ''), ';'.join(sorted(v))) for k,v in sorted(rejected.items())], columns=['trip_id','route_id','reasons'])
    used_routes = routes.loc[routes.route_id.isin(clean.route_id)].copy()
    used_stops = stops.loc[stops.stop_id.isin(clean.stop_id)].copy()
    used_routes['source'] = used_stops['source'] = 'world_bank_gtfs_historical'
    summary = {'period':period, 'input_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
               'input_trips':len(trips), 'retained_trips':int(clean.trip_id.nunique()),
               'quarantined_trip_ids':len(quarantine), 'input_stop_times':len(times),
               'retained_stop_times':len(clean), 'removed_stop_times':len(times)-len(clean),
               'prefix_mismatch_rows':int(checks['prefix_mismatch'].sum()),
               'suspect_route_directions':sorted(suspect_routes),
               'retained_route_directions':len(used_routes), 'retained_stops':len(used_stops),
               'patterns':len(patterns), 'ride_edges':len(edges), 'zero_ride_edges':int(edges.zero_ride_time_review.sum())}
    return {'routes':used_routes,'stops':used_stops,'pattern_stops':ps,'ride_edges':edges,
            'headways':hw,'trip_departures':deps,'quarantined_trips':quarantine}, summary


def main():
    raw = ROOT / 'data/raw'
    output = ROOT / 'data/processed/gtfs'
    report = {}
    for period in ('AM','MD','PM'):
        try:
            frames, summary = prepare(raw / f'hanoi_gtfs_{period.lower()}.zip', period)
            folder = output / period.lower()
            folder.mkdir(parents=True, exist_ok=True)
            for name, frame in frames.items():
                frame.to_csv(folder / (name+'.csv'), index=False, encoding='utf-8-sig')
            report[period] = {'status':'prepared', **summary}
            print(period, 'prepared:', summary['retained_trips'], 'trips,', summary['ride_edges'], 'edges')
        except Exception as exc:
            report[period] = {'status':'error','error':str(exc)}
            print(period, 'ERROR:', exc)
    target = ROOT / 'outputs/gtfs_prepare_report.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Report:', target)
    return int(any(r['status'] != 'prepared' for r in report.values()))

if __name__ == '__main__':
    raise SystemExit(main())
