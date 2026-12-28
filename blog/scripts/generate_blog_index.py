#!/usr/bin/env python3
from pathlib import Path
from html.parser import HTMLParser
import json, re, html

ROOT = Path(__file__).resolve().parents[1]
BLOG = ROOT / "blog"
INDEX = BLOG / "index.html"
SITE = "https://www.globifytrade.com"

class Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta, self.h1, self.p, self.ld = {}, {}, {}, []
        self.tag, self.lang, self.script, self.buf = None, None, False, []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            k = a.get("property") or a.get("name")
            if k and a.get("content"): self.meta[k] = a["content"]
        if tag in ("h1", "p"):
            self.tag, self.lang = tag, (a.get("data-lang") or "en")
            dest = self.h1 if tag == "h1" else self.p
            for key in ("mr", "en"):
                if a.get("data-" + key): dest[key] = a["data-" + key]
        if tag == "script" and a.get("type") == "application/ld+json":
            self.script, self.buf = True, []
    def handle_endtag(self, tag):
        if tag == self.tag: self.tag, self.lang = None, None
        if tag == "script" and self.script:
            self.ld.append("".join(self.buf)); self.script = False
    def handle_data(self, data):
        if self.tag and self.lang:
            dest = self.h1 if self.tag == "h1" else self.p
            dest[self.lang] = dest.get(self.lang, "") + data
        if self.script: self.buf.append(data)

def clean(x):
    return re.sub(r"\s+", " ", html.unescape(x or "")).strip()

def get_schema(p):
    for raw in p.ld:
        try: obj = json.loads(raw)
        except Exception: continue
        for item in (obj if isinstance(obj, list) else [obj]):
            if isinstance(item, dict) and item.get("@type") in ("Article", "BlogPosting", "NewsArticle"):
                return item
    return {}

def main():
    if not INDEX.exists(): raise SystemExit("blog/index.html missing")
    articles = []
    for path in BLOG.glob("*.html"):
        if path.name.lower() in {"index.html", "about.html", "contact.html"}: continue
        parser = Parser()
        try: parser.feed(path.read_text(encoding="utf-8", errors="replace"))
        except Exception: continue
        schema = get_schema(parser)
        if not schema and not (parser.h1.get("mr") or parser.h1.get("en")): continue
        en = clean(parser.h1.get("en") or schema.get("headline") or parser.meta.get("og:title") or path.stem.replace("-", " ").title())
        mr = clean(parser.h1.get("mr") or en)
        de = clean(parser.p.get("en") or parser.meta.get("description") or en)
        dm = clean(parser.p.get("mr") or de)
        img = parser.meta.get("og:image") or parser.meta.get("twitter:image") or "images/export-trade-blog-hero.webp"
        if img.startswith("/"): img = SITE + img
        date = clean(schema.get("datePublished") or "2026-12-28")[:10]
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", date): date = "2026-12-28"
        articles.append(dict(file=path.name, en=en, mr=mr, de=de, dm=dm, img=img, date=date))
    articles.sort(key=lambda x: (x["date"], x["file"]), reverse=True)

    cards = []
    for n, a in enumerate(articles):
        cards.append(f'''            <div class="col-md-6" data-aos="fade-up" data-aos-delay="{min(n*80,400)}">
              <article class="blog-card">
                <div class="blog-image-wrap">
                  <img src="{html.escape(a['img'], quote=True)}" alt="{html.escape(a['en'], quote=True)}" width="900" height="600" loading="lazy">
                </div>
                <div class="blog-content">
                  <div class="blog-meta"><i class="fa-regular fa-calendar"></i><span>{html.escape(a['date'])}</span></div>
                  <h3 data-mr="{html.escape(a['mr'], quote=True)}" data-en="{html.escape(a['en'], quote=True)}">{html.escape(a['mr'])}</h3>
                  <p data-mr="{html.escape(a['dm'], quote=True)}" data-en="{html.escape(a['de'], quote=True)}">{html.escape(a['dm'])}</p>
                  <a href="{html.escape(a['file'], quote=True)}" class="blog-read-more"><span data-mr="अधिक वाचा" data-en="Read More">अधिक वाचा</span> <i class="fa-solid fa-arrow-right"></i></a>
                </div>
              </article>
            </div>''')
    card_html = chr(10).join(cards) if cards else '<div class="col-12"><p>No articles published yet.</p></div>'
    schema_items = []
    for a in articles:
        schema_items.append({"@type":"BlogPosting","headline":a["en"],"url":f"{SITE}/blog/{a['file']}",
            "datePublished":a["date"],"inLanguage":["mr-IN","en-IN"],"description":a["de"],"image":a["img"],
            "author":{"@type":"Organization","name":"GlobifyTrade International"}})
    schema_html = ("," + chr(10) + "      ").join(json.dumps(x, ensure_ascii=False, separators=(",",":")) for x in schema_items)
    data = INDEX.read_text(encoding="utf-8")
    nl = chr(10)
    data = re.sub(r"<!-- AUTO-BLOG-CARDS:START -->.*?<!-- AUTO-BLOG-CARDS:END -->",
        '<!-- AUTO-BLOG-CARDS:START -->' + nl + '          <div class="row g-4" id="auto-blog-cards">' + nl + card_html +
        nl + '          </div>' + nl + '          <!-- AUTO-BLOG-CARDS:END -->', data, flags=re.S)
    data = data.replace('"__AUTO_BLOG_SCHEMA__"', schema_html)
    INDEX.write_text(data, encoding="utf-8")
    print(f"Generated {len(articles)} blog cards.")
if __name__ == "__main__": main()
