"""Inspect nested structures before implementing a schema-specific adapter."""
from pathlib import Path
from collections import Counter
import gzip
import json

ROOT = Path(__file__).resolve().parents[1]


def schema(value, depth=0):
    if depth >= 8:
        return {'type':type(value).__name__}
    if isinstance(value, dict):
        return {'type':'object','fields':{k:schema(v,depth+1) for k,v in value.items()}}
    if isinstance(value,list):
        return {'type':'array','length':len(value),'item_types':dict(Counter(type(x).__name__ for x in value)),
                'first_item':schema(value[0],depth+1) if value else None}
    return {'type':type(value).__name__}


def profile(data):
    if not isinstance(data,dict):
        raise ValueError('Expected JSON object')
    routes = data.get('routes',[])
    if not isinstance(routes,list):
        raise ValueError('Expected routes array')
    groups = {}
    for route in routes:
        if not isinstance(route,dict):
            continue
        key = str(route.get('type','missing'))
        group = groups.setdefault(key,{'count':0,'examples':[]})
        group['count'] += 1
        if len(group['examples']) < 2:
            # Preserve actual field types and compact nested examples for adapter design.
            sample = dict(route)
            if isinstance(sample.get('patterns'),list):
                sample['patterns'] = sample['patterns'][:1]
            group['examples'].append(sample)
    return {'schema':schema(data),'route_types':groups,
            'stop_examples':data.get('stops',[])[:3], 'walk_examples':data.get('walks',[])[:3],
            'updated':data.get('updated')}


def main():
    with gzip.open(ROOT/'data/raw/hanoi-transit.json.gz','rt',encoding='utf-8') as f:
        report = profile(json.load(f))
    output = ROOT/'outputs/toidi_profile.json'
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Route types:', {k:v['count'] for k,v in report['route_types'].items()})
    print('Report:',output)

if __name__ == '__main__':
    main()
