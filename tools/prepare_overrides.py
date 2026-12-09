"""Preserve newer authored pages when rebuilding the frozen WordPress migration."""
from pathlib import Path
from urllib.parse import urlsplit
import json
from bs4 import BeautifulSoup as Soup

ROOT = Path(__file__).resolve().parents[1]
MEDIA = json.loads((ROOT / 'audit/media-map.json').read_text())
R2 = 'https://pub-6509346c2fdc47328b748c024f30f006.r2.dev'

for source in (ROOT / 'content/overrides').rglob('*.html'):
    relative = source.relative_to(ROOT / 'content/overrides')
    soup = Soup(source.read_text(), 'lxml')
    for anchor in list(soup.select('a[href]')):
        url = urlsplit(anchor['href'])
        if url.hostname in {'freaklab.org', 'www.freaklab.org'}:
            if url.path.startswith(('/wp-admin', '/wp-login')):
                (anchor.find_parent('li') or anchor).decompose()
                continue
            anchor['href'] = url.path or '/'
            if url.query:
                anchor['href'] += '?' + url.query
            if url.fragment:
                anchor['href'] += '#' + url.fragment
    for image in soup.select('img[src]'):
        original = image['src']
        if original in MEDIA:
            image['src'] = MEDIA[original]['url']
        elif original.startswith('https://freaklab.org/wp-content/uploads/'):
            image['src'] = R2 + '/images/' + original.split('/uploads/', 1)[1]
        image['decoding'] = 'async'
    # A later base rule in the authored page hid the burger at every width.
    style = soup.new_tag('style')
    style.string = '@media(max-width:1023px){#topnav .burger{display:inline-flex}}'
    soup.head.append(style)
    burger = soup.select_one('#burgerBtn')
    if burger:
        burger['aria-controls'] = 'mobileMenu'
        burger['aria-expanded'] = 'false'
    for script in soup.select('script'):
        if script.string and "getElementById('burgerBtn')" in script.string:
            script.string = """(() => {
  const button = document.getElementById('burgerBtn');
  const menu = document.getElementById('mobileMenu');
  const close = () => { menu.style.display = ''; button.setAttribute('aria-expanded', 'false'); };
  button.addEventListener('click', event => {
    event.preventDefault();
    const open = button.getAttribute('aria-expanded') !== 'true';
    menu.style.display = open ? 'block' : '';
    button.setAttribute('aria-expanded', String(open));
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && button.getAttribute('aria-expanded') === 'true') { close(); button.focus(); }
  });
  menu.addEventListener('click', event => { if (event.target.closest('a')) close(); });
  window.addEventListener('resize', () => { if (innerWidth > 1023) close(); });
})();"""
    # A single canonical route avoids maintaining a second stale symposium copy.
    target = ROOT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('<!DOCTYPE html>\n' + str(soup.html) + '\n')

(ROOT / 'symposium-scroll.html').write_text('''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Symposium – FREAK lab</title><meta http-equiv="refresh" content="0;url=/symposium/">
<link rel="canonical" href="https://freaklab.org/symposium/"></head>
<body><main><h1>Symposium</h1><p><a href="/symposium/">Continue to Intimacy with Nature</a></p></main></body></html>
''')
print('Applied authored page overrides and symposium alias.')
