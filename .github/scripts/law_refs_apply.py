"""칼럼 본문 끝에 '이 글의 근거 법령' 상자를 넣고, Article 구조화 데이터에 citation 을 단다.
여러 번 돌려도 안전(기존 상자·citation 교체). law_refs.py 에 없는 칼럼이 있으면 이름을 알려 주고 멈춘다.

사용: python3 .github/scripts/law_refs_apply.py [사이트 루트]
"""
import glob, html, json, os, re, sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(__file__))
from law_refs import LAW, TITLE, REFS

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CSS = ('<style id="lawref-css">.lawref{margin-top:30px;background:#FFF9EE;border:1px solid #F5DDAE;border-radius:14px;padding:18px 20px}'
       '.lawref b{display:block;font-size:15px;color:#404040;margin-bottom:8px}.lawref ul{margin:0;padding-left:18px}'
       '.lawref li{font-size:15px;line-height:1.7;margin:3px 0;word-break:keep-all}.lawref a{color:#8F5A00}'
       '.lawref small{display:block;margin-top:8px;font-size:13px;color:#6B7280}</style>')


def url(law, art):
    return 'https://www.law.go.kr/법령/' + quote(LAW[law].replace(' ', '')) + '/' + quote(art)


def apply(path, refs):
    s = open(path, encoding='utf-8').read()
    s = re.sub(r'<style id="lawref-css">.*?</style>', '', s, flags=re.S)
    s = re.sub(r'<!--LAW-REFS-->.*?<!--/LAW-REFS-->', '', s, flags=re.S)
    items = []
    cites = []
    for law, art in refs:
        title = TITLE[(law, art)]
        name = f'{LAW[law]} {art}({title})'
        items.append(f'<li><a href="{url(law, art)}" target="_blank" rel="noopener">{html.escape(name)}</a></li>')
        cites.append({"@type": "Legislation", "name": name, "url": url(law, art)})
    box = ('<!--LAW-REFS--><aside class="lawref"><b>이 글의 근거 법령</b><ul>' + ''.join(items) +
           '</ul><small>2026년 12월 현행 법령 기준 · 국가법령정보센터 원문으로 연결돼요. 개정되면 내용이 달라질 수 있어요.</small></aside><!--/LAW-REFS-->')
    assert s.count('</article>') == 1, path
    s = s.replace('</article>', box + '</article>', 1)
    s = s.replace('</head>', CSS + '</head>', 1)

    def add_cite(m):
        d = json.loads(m.group(1))
        if d.get('@type') == 'Article':
            d['citation'] = cites
            return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + '</script>'
        return m.group(0)
    s = re.sub(r'<script type="application/ld\+json">(.*?)</script>', add_cite, s, flags=re.S)

    # 경로 표시(홈 > 칼럼 > 제목)를 이 페이지 기준으로 다시 만든다(다른 칼럼을 복사해 만든 경우 대비)
    head = re.search(r'"headline": "([^"]*)"', s).group(1)
    crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "홈", "item": "https://solartax.kr/"},
        {"@type": "ListItem", "position": 2, "name": "칼럼", "item": "https://solartax.kr/columns/"},
        {"@type": "ListItem", "position": 3, "name": head,
         "item": "https://solartax.kr/columns/" + os.path.basename(path)}]}
    s = re.sub(r'<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "BreadcrumbList".*?</script>', '', s, flags=re.S)
    s = s.replace('</head>', '<script type="application/ld+json">' + json.dumps(crumb, ensure_ascii=False) + '</script></head>', 1)
    # 저자 연결은 대표 세무사 소개 페이지로
    s = s.replace('"url": "https://solartax.kr/#about"', '"url": "https://solartax.kr/profile/"')
    open(path, 'w', encoding='utf-8').write(s)


files = {os.path.basename(f)[:-5]: f for f in glob.glob(f'{ROOT}/columns/*.html') if not f.endswith('index.html')}
missing = sorted(set(files) - set(REFS))
if missing:
    sys.exit('law_refs.py 에 근거 조문이 없는 칼럼: ' + ', '.join(missing))
for slug, f in sorted(files.items()):
    apply(f, REFS[slug])
print(len(files), '편 적용')
