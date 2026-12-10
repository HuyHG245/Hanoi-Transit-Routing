"""Schedule-based arrivals and itinerary re-evaluation (not observed vehicle GPS)."""
from datetime import datetime, timedelta
from .vehicle_schedule import Timetable, local_clock, period_for, VN
from .route import _point


def nearby_arrivals(network, point, radius=700, mode='all', now=None):
    point = _point(point)
    if not 100 <= radius <= 1500 or mode not in ('all','bus','metro'):
        raise ValueError('Bán kính hoặc phương tiện không hợp lệ')
    now = (now or datetime.now(VN)).astimezone(VN)
    day, clock = local_clock(now)
    period = period_for(clock)
    tables, rows = {}, []
    active = {i for i, boards in network.board.items() if any(mode=='all' or network.routes[network.patterns[k]['route']]['mode']==mode for k,_ in boards)}
    for distance, index in network.nearby(point, radius, limit=15, active=active):
        lines = []
        for k, position in network.board.get(index, []):
            pattern = network.patterns[k]
            route = network.routes[pattern['route']]
            if mode != 'all' and route['mode'] != mode:
                continue
            if k not in tables:
                tables[k] = Timetable(pattern, period, day)
            arrivals = tables[k].next_arrivals(position, clock, 3, horizon=21600)
            lines.append({'pattern': k, 'position': position, 'code': route['code'],
                          'mode': route['mode'], 'headsign': pattern['headsign'],
                          'arrivals': [{'in_seconds': round(a-clock),
                                        'at': (now+timedelta(seconds=a-clock)).isoformat()}
                                       for _, a in arrivals]})
        if not lines:
            continue
        lines.sort(key=lambda x: (x['arrivals'][0]['in_seconds'] if x['arrivals'] else float('inf'), x['code']))
        rows.append({'stop': network.stops[index], 'distance_m': round(distance), 'lines': lines})
    return {'stops': rows, 'checked_at': now.isoformat(), 'source': 'schedule_model',
            'observed': False, 'note': 'Theo lịch tần suất, chưa hiệu chỉnh giao thông; không phải GPS xe thật. Khoảng cách đường chim bay.'}


def retime_segments(segments, network, period, day, clock):
    """Re-evaluate a candidate in one fixed timetable snapshot, including transfers."""
    elapsed = 0
    planned = []
    for segment in segments:
        s = dict(segment)
        if s['pattern'] is None:
            elapsed += s['walk_s']
        else:
            table = Timetable(network.patterns[s['pattern']], period, day)
            a, b = s['start_index'], s['end_index']
            arrivals = table.next_arrivals(a, clock+elapsed, 1, horizon=max(0, 21600-elapsed))
            if not arrivals:
                return None
            s['wait_s'] = max(0, arrivals[0][1]-clock-elapsed)
            s['ride_s'] = table.offsets[b]-table.offsets[a]
            elapsed += s['wait_s'] + s['ride_s']
        if elapsed > 21600:
            return None
        planned.append(s)
    return planned
