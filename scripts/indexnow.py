import argparse
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.etree import ElementTree
from urllib.error import URLError

HOST = 'webberzone.github.io'
ROOT = 'https://' + HOST + '/'
STATE = Path('.indexnow/state.json')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonical = []
        self.blocked = False

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == 'link' and 'canonical' in (fields.get('rel') or '').lower().split():
            self.canonical.append(fields.get('href'))
        if tag == 'meta' and (fields.get('name') or '').lower() in ('robots', 'bingbot', 'googlebot'):
            self.blocked |= blocked(fields.get('content') or '')


def blocked(value):
    return bool(re.search(r'\b(noindex|none)\b', value, re.I))


def fetch(url):
    if not url.startswith(ROOT) or not re.fullmatch(r'[A-Za-z0-9._/-]*', url[len(ROOT):]) or '..' in url:
        raise ValueError(url)
    with build_opener(NoRedirect).open(url, timeout=20) as response:
        if response.status != 200 or any(blocked(h) for h in response.headers.get_all('X-Robots-Tag', [])):
            raise ValueError(url)
        return response.read(), response.headers.get_content_type()


def locations(url, kind):
    xml = ElementTree.fromstring(fetch(url)[0])
    if xml.tag != '{http://www.sitemaps.org/schemas/sitemap/0.9}' + kind:
        raise ValueError(url)
    urls = [node.text for node in xml.findall('./*/{*}loc')]
    if not urls:
        raise ValueError('Empty sitemap ' + url)
    return urls


def inspect(url):
    data, mime = fetch(url)
    page = Page()
    page.feed(data.decode())
    if mime != 'text/html' or page.blocked or page.canonical != [url] or '/404' in url:
        raise ValueError('Not indexable: ' + url)
    return url, hashlib.sha256(data).hexdigest()


def submit(changed):
    key, = [p.stem for p in Path('.').glob('*.txt') if re.fullmatch('[a-f0-9]{32}', p.stem)]
    if fetch(ROOT + key + '.txt')[0].decode().strip() != key:
        raise ValueError('IndexNow ownership file mismatch')
    body = json.dumps(dict(host=HOST, key=key, urlList=changed)).encode()
    request = Request('https://api.indexnow.org/indexnow', body, {'Content-Type': 'application/json'})
    with build_opener(NoRedirect).open(request, timeout=30) as response:
        if response.status not in (200, 202):
            raise ValueError(response.status)
        print('IndexNow', response.status, len(changed))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--submit', action='store_true')
    args = parser.parse_args()
    maps = locations(ROOT + 'sitemap-index.xml', 'sitemapindex')
    previous = json.loads(STATE.read_text()) if STATE.exists() else {}
    current = previous.copy()
    urls = set()
    for child in maps:
        try:
            urls.update(locations(child, 'urlset'))
        except (OSError, URLError, ValueError, ElementTree.ParseError) as error:
            print('::warning::Skipping sitemap', child, error)
    successful = set()
    with ThreadPoolExecutor(5) as pool:
        tasks = {pool.submit(inspect, url): url for url in sorted(urls)}
        for task, url in tasks.items():
            try:
                _, current[url] = task.result()
                successful.add(url)
            except (OSError, URLError, ValueError) as error:
                print('::warning::Skipping page', url, error)
    if not successful:
        raise ValueError('No indexable pages found')
    changed = sorted(url for url in successful if previous.get(url) != current[url])
    print(len(maps), 'sitemaps,', len(successful), 'pages,', len(changed), 'new or updated')
    if args.submit:
        if changed:
            submit(changed)
        STATE.parent.mkdir(exist_ok=True)
        STATE.write_text(json.dumps(current, sort_keys=True))


if __name__ == '__main__':
    main()
