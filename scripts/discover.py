"""Discover game metadata from Wikidata's CC0 public API. Never approve downloads."""
import json
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from scripts.build import ROOT, write_json

QUERY = '''SELECT DISTINCT ?game ?gameLabel ?ru WHERE {
  { ?game wdt:P123 wd:Q4033676. } UNION { ?game wdt:P178 wd:Q4033676. }
  ?game wdt:P31/wdt:P279* wd:Q7889.
  OPTIONAL { ?game rdfs:label ?ru. FILTER(LANG(?ru) = "ru") }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en,ru". }
} ORDER BY ?game LIMIT 1000'''


def parse_results(payload):
    found = {}
    for row in payload['results']['bindings']:
        ident = row.get('game', {}).get('value', '').rsplit('/', 1)[-1]
        title = row.get('gameLabel', {}).get('value', '').strip()
        if not re.fullmatch(r'Q[1-9][0-9]*', ident) or not title or re.fullmatch(r'Q\d+', title):
            continue
        entry = {'title': title, 'catalogUrl': 'https://www.wikidata.org/wiki/' + ident,
                 'status': 'candidate', 'source': 'wikidata', 'wikidataId': ident}
        ru = row.get('ru', {}).get('value', '').strip()
        if ru:
            entry['titleRu'] = ru
        found[ident] = entry
    return sorted(found.values(), key=lambda x: (x['title'].casefold(), x['wikidataId']))


def main():
    path = ROOT / 'data/discovered.json'
    req = Request('https://query.wikidata.org/sparql?' + urlencode({'query': QUERY, 'format': 'json'}),
                  headers={'User-Agent': 'AlawarClassics/0.3 (https://github.com/Bloodymayor/alawar-classics)',
                           'Accept': 'application/sparql-results+json'})
    try:
        with urlopen(req, timeout=30) as response:
            rows = parse_results(json.load(response))
        if not rows:
            raise ValueError('empty discovery result')
        write_json(path, rows)
        print(f'Wikidata: {len(rows)} candidates')
    except Exception as exc:
        print(f'::warning::Wikidata discovery failed; retaining previous snapshot: {exc}')
        if not path.exists():
            write_json(path, [])


if __name__ == '__main__':
    main()
