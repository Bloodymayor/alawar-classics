"""Compile reviewed downloads into a Hydra source, without fetching executables."""
import argparse
import datetime as dt
import json
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import re
from urllib.request import Request, urlopen
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[1]
HOSTS = {'gofile.io', 'pixeldrain.com', 'www.mediafire.com', 'fuckingfast.co',
         'www.rootz.so', 'archive.org', 'datanodes.to', 'vikingfile.com', '1fichier.com'}


def supported(uri):
    p = urlsplit(uri)
    if p.scheme == 'magnet':
        return any(re.fullmatch(r'urn:btih:(?:[0-9a-fA-F]{40}|[A-Z2-7a-z]{32})', v)
                   for v in parse_qs(p.query).get('xt', []))
    return (p.scheme == 'https' and p.netloc in HOSTS and bool(p.path.strip('/'))
            and (p.netloc != 'archive.org' or p.path.startswith('/download/')))


def compile_source(rows):
    result = []
    seen = set()
    for row in rows:
        if row.get('approved') is not True:
            continue
        for key in ('title', 'fileSize', 'uploadDate', 'rightsEvidence'):
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError(f'Отсутствует {key}: {row.get("title")}')
        if urlsplit(row['rightsEvidence']).scheme != 'https' or not urlsplit(row['rightsEvidence']).netloc:
            raise ValueError('Нужна HTTPS-ссылка на основание распространения')
        date = dt.datetime.fromisoformat(row['uploadDate'].replace('Z', '+00:00'))
        if date.tzinfo is None:
            raise ValueError('Дата должна содержать часовой пояс')
        uris = row.get('uris')
        if not isinstance(uris, list) or not uris or not all(isinstance(u, str) and supported(u) for u in uris):
            raise ValueError(f'Неподдерживаемые ссылки: {row["title"]}')
        if len(set(uris)) != len(uris):
            raise ValueError(f'Дубли ссылок: {row["title"]}')
        key = (row['title'].strip().casefold(), tuple(uris))
        if key in seen:
            continue
        seen.add(key)
        result.append({k: row[k] for k in ('title', 'fileSize', 'uris', 'uploadDate')})
    result.sort(key=lambda r: (r['title'].casefold(), r['uploadDate'], r['uris']))
    return {'name': 'Alawar Classics', 'downloads': result}


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    contents = json.dumps(value, ensure_ascii=False, indent=2) + '\n'
    if path.exists() and path.read_text(encoding='utf-8') == contents:
        return
    temp = path.with_suffix('.tmp')
    temp.write_text(contents, encoding='utf-8')
    temp.replace(path)


def probe(uri):
    if uri.startswith('magnet:'):
        return {'uri': uri, 'status': 'not_checked', 'note': 'Наличие раздающих не проверяется'}
    try:
        with urlopen(Request(uri, method='HEAD', headers={'User-Agent': 'AlawarClassicsLinkCheck/1.0'}), timeout=15) as response:
            return {'uri': uri, 'status': 'http_response', 'code': response.status}
    except Exception as exc:
        return {'uri': uri, 'status': 'unconfirmed', 'note': str(exc)}


def merge_catalog(manual, discovered):
    result = {}
    for row in manual + discovered:
        key = ' '.join(row['title'].split()).casefold()
        if key not in result:
            result[key] = dict(row)
        elif row.get('titleRu') and not result[key].get('titleRu'):
            result[key]['titleRu'] = row['titleRu']
    return sorted(result.values(), key=lambda row: row['title'].casefold())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check-links', action='store_true')
    args = parser.parse_args()
    rows = json.loads((ROOT / 'data/approved.json').read_text(encoding='utf-8'))
    source = compile_source(rows)
    candidates = json.loads((ROOT / 'data/catalog.json').read_text(encoding='utf-8'))
    discovered = json.loads((ROOT / 'data/discovered.json').read_text(encoding='utf-8'))
    candidates = merge_catalog(candidates, discovered)
    write_json(ROOT / 'alawar.json', source)
    write_json(ROOT / 'docs/alawar.json', source)
    write_json(ROOT / 'docs/catalog.json', candidates)
    report = {'candidates': len(candidates), 'downloads': len(source['downloads'])}
    if args.check_links:
        links = sorted({u for row in source['downloads'] for u in row['uris']})
        with ThreadPoolExecutor(max_workers=4) as executor:
            report['checks'] = list(executor.map(probe, links))
    write_json(ROOT / 'docs/status.json', report)
    print(f'Каталог: {len(candidates)}; подтверждено: {len(source["downloads"])}')


if __name__ == '__main__':
    main()
