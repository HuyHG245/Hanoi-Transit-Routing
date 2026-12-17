"""Search quality guard and small, source-attributed offline place catalogue."""
import re
import unicodedata
from difflib import SequenceMatcher


def tokens(text):
    text = unicodedata.normalize('NFD', str(text).casefold().replace('đ', 'd'))
    return re.findall(r'[a-z0-9]+', ''.join(c for c in text if unicodedata.category(c) != 'Mn'))


# Coordinates: OSM node 11943714035 (https://mapcarta.com/N11943714035).
# Name/address: https://vju.ac.vn/en/contact-us/ . No invented Hoa Lac pin.
CATALOGUE = ({'id':'vju-my-dinh','name':'Trường Đại học Việt Nhật (VJU) – Mỹ Đình',
              'address':'Phố Lưu Hữu Phước, Mỹ Đình 1, Hà Nội',
              'lat':21.03287,'lon':105.76241,'kind':'place','place_type':'POI',
              'source':'OpenStreetMap / VJU','aliases':['Đại học Việt Nhật','Vietnam Japan University','VNU VJU','VJU Mỹ Đình']},)


def relevance(query, row):
    """Every meaningful query token must match; only final token can be a prefix."""
    q = tokens(query)
    if not q:
        return 0
    names = [tokens(row.get('name','')), *(tokens(a) for a in row.get('aliases',[]))]
    address = tokens(row.get('address',''))
    def match(words):
        return all(t in words or (i == len(q)-1 and len(t)>=3 and any(w.startswith(t) for w in words)) for i,t in enumerate(q))
    for name in names:
        if q == name:
            return 100
    for name in names:
        if ' '.join(q) in ' '.join(name) and match(name):
            return 90
    if any(match(name) for name in names):
        return 75
    # Address-qualified POI or street address; not a single coincidental word.
    if any(match(name+address) for name in names):
        return 45
    # Conservative typo fallback for curated offline POIs; avoid short or numeric guesses.
    if len(' '.join(q)) >= 6 and not any(t.isdigit() for t in q):
        query_text=' '.join(q)
        if any(len(' '.join(name)) >= 6 and SequenceMatcher(None,query_text,' '.join(name)).ratio() >= 0.84 for name in names):
            return 35
    return 0


def catalog_places(query):
    return [{k:v for k,v in row.items() if k!='aliases'} for row in CATALOGUE if relevance(query,row)>=35]


def provider_query(query):
    """Use the known English name as a provider alias, keeping campus qualifier."""
    words = tokens(query)
    for phrase in (['truong','dai','hoc','viet','nhat'], ['dai','hoc','viet','nhat'], ['vju']):
        if words[:len(phrase)] == phrase:
            return 'Vietnam Japan University ' + ' '.join(words[len(phrase):])
    return query


def ranked_places(query, rows):
    """Re-rank provider results against the query; never show unrelated POIs."""
    alternate = provider_query(query)
    ranked=[]
    for row in rows:
        score=max(relevance(query,row),relevance(alternate,row))
        if score:
            ranked.append((score,row))
    ranked.sort(key=lambda x:-x[0])
    result=[]; seen=set()
    for row in catalog_places(query)+[r for _,r in ranked]:
        # Merge near-identical pins for the same known VJU campus, not distinct campuses.
        if any(x['id']=='vju-my-dinh' and abs(x['lat']-row['lat'])<.0015 and abs(x['lon']-row['lon'])<.0015 for x in result):
            continue
        key=(tuple(tokens(row['name'])),round(row['lat'],5),round(row['lon'],5))
        if key not in seen:
            seen.add(key);result.append(row)
    return result[:8]
