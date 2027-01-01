"""Check navigation, release parity and local assets for each landing page."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.downloads = []
        self.languages = {}
        self.source = None
        self.feed(path.read_text(encoding='utf-8'))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'html':
            self.lang = a['lang']
            self.direction = a['dir']
        if 'hreflang' in a and tag == 'a':
            self.languages[a['hreflang']] = a['href']
        if 'download' in a:
            self.downloads.append((a['href'], a.get('data-sha256'), a.get('data-bytes')))
        if a.get('class') == 'source-link':
            self.source = a['href']
        for key in ('href', 'src', 'poster'):
            if key in a:
                self.links.append(urlsplit(a[key]))


for base in ('index', 'dorost', 'spelling', 'guide'):
    variants = {'fa': f'{base}.html', 'en': f'{base}-en.html', 'ar': f'{base}-ar.html'}
    original = Page(ROOT / variants['fa'])
    for lang, name in variants.items():
        page = Page(ROOT / name)
        assert page.lang == lang and page.direction == ('ltr' if lang == 'en' else 'rtl'), name
        assert page.languages == variants, name
        assert page.source == 'https://github.com/artlesshand/dorost-font/tree/main/compiler', name
        assert page.downloads == original.downloads, name
        for link in page.links:
            if link.scheme or link.netloc:
                continue
            target = ROOT / (link.path or name)
            assert target.is_file(), (name, link)
            if link.fragment:
                assert f'id="{link.fragment}"' in target.read_text(encoding='utf-8'), (name, link)
        print(name, len(page.downloads), 'downloads OK')
