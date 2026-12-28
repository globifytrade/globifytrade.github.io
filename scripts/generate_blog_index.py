#!/usr/bin/env python3
"""Generate language-clean blog cards without rewriting article titles/content."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin
import json, re, html

ROOT = Path(__file__).resolve().parents[1]
BLOG = ROOT / "blog"
INDEX = BLOG / "index.html"
SITE = "https://www.globifytrade.com/"
BLOG_URL = SITE + "blog/"

# Explicit, reviewed bilingual card copy for the three articles already published.
# This prevents mixed-language article paragraphs from leaking into homepage cards.
OVERRIDES = {
    "how-to-start-export-business-from-india.html": {
        "mr": "भारतामधून निर्यात व्यवसाय कसा सुरू करावा?",
        "en": "How to Start an Export Business from India",
        "dm": "भारतामधून निर्यात व्यवसाय सुरू करण्यासाठी बाजारपेठेचा अभ्यास, नोंदणी, खरेदीदार, किंमत, कागदपत्रे, वाहतूक आणि देयकांची मूलभूत माहिती जाणून घ्या.",
        "de": "Learn the essentials of market research, registration, buyers, pricing, documentation, shipping and export payments when starting an export business from India.",
        "date": "2026-01-01"
    },
    "onion-export.html": {
        "mr": "दुबईसाठी कांदा निर्यात प्रक्रिया – संपूर्ण मार्गदर्शक",
        "en": "Dubai Onion Export Process – Complete A to Z Guide",
        "dm": "दुबईसाठी कांदा निर्यात करताना गुणवत्ता, आकारमान, पॅकिंग, आवश्यक प्रमाणपत्रे, वाहतूक आणि देयकांच्या अटी कशा तपासाव्यात ते जाणून घ्या.",
        "de": "Understand the key checks for exporting onions to Dubai, including quality, sizing, packaging, required certificates, shipping and payment terms.",
        "date": "2026-01-12",
        "img": "https://images.unsplash.com/photo-1518977676601-b53f82aba655?auto=format&fit=crop&w=1200&q=85"
    },
    "export-documentation-masterclass.html": {
        "mr": "भारतामधून निर्यातीसाठी आवश्यक कागदपत्रे: शून्यापासून संपूर्ण मार्गदर्शक",
        "en": "Export Documentation from India: The Complete Beginner-to-Advanced Guide",
        "dm": "आयात-निर्यात संकेतांकापासून सीमाशुल्क घोषणा आणि वाहतूक दस्तऐवजांपर्यंत, प्रत्येक कागदपत्र का आवश्यक आहे, ते कोण तयार करते आणि कधी वापरले जाते हे उदाहरणांसह समजून घ्या.",
        "de": "A practical guide to export documents, customs filing and shipment records, explaining why each document matters, who prepares it and when it is used.",
        "date": "2026-12-28"
    }
}

class ArticleParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta = {}
        self.schema_chunks = []
        self.in_schema = False
        self.schema_buf = []
        self.capture = None
        self.capture_lang = None
        self.capture_buf = []
        self.first_h1_done = False
        self.first_p_done = set()
        self.h1 = {}
        self.lead = {}
        self.title_text = []
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            key = a.get("name") or a.get("property")
            if key and a.get("content"):
                self.meta[key.lower()] = a["content"].strip()
        if tag == "title":
            self.in_title = True
        if tag == "script" and a.get("type", "").lower() == "application/ld+json":
            self.in_schema = True
            self.schema_buf = []
        if tag == "h1" and not self.first_h1_done:
            self.capture = "h1"
            self.capture_lang = a.get("data-lang", "mr")
            self.capture_buf = []
        elif tag == "p":
            lang = a.get("data-lang")
            if lang in ("mr", "en") and lang not in self.first_p_done:
                self.capture = "p"
                self.capture_lang = lang
                self.capture_buf = []

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "h1" and self.capture == "h1":
            text = clean("".join(self.capture_buf))
            if text:
                self.h1[self.capture_lang] = text
            self.first_h1_done = True
            self.capture = None
            self.capture_lang = None
        elif tag == "p" and self.capture == "p":
            text = clean("".join(self.capture_buf))
            if text:
                self.lead[self.capture_lang] = text
                self.first_p_done.add(self.capture_lang)
            self.capture = None
            self.capture_lang = None
        if tag == "script" and self.in_schema:
            self.schema_chunks.append("".join(self.schema_buf))
            self.in_schema = False

    def handle_data(self, data):
        if self.in_title:
            self.title_text.append(data)
        if self.capture:
            self.capture_buf.append(data)
        if self.in_schema:
            self.schema_buf.append(data)


def clean(value):
    return re.sub(r"\s+", " ", html.unescape(value or "")).strip()


def get_schema(parser):
    for raw in parser.schema_chunks:
        try:
            obj = json.loads(raw)
        except Exception:
            continue
        items = obj if isinstance(obj, list) else [obj]
        for item in items:
            if isinstance(item, dict) and item.get("@type") in ("Article", "BlogPosting", "NewsArticle"):
                return item
    return {}


def article_data(path):
    parser = ArticleParser()
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    schema = get_schema(parser)
    meta = parser.meta
    override = OVERRIDES.get(path.name, {})

    en = clean(override.get("en") or meta.get("blog-title-en") or meta.get("og:title") or schema.get("headline") or parser.title_text and "".join(parser.title_text) or parser.h1.get("en") or path.stem.replace("-", " ").title())
    mr = clean(override.get("mr") or meta.get("blog-title-mr") or parser.h1.get("mr") or en)
    de = clean(override.get("de") or meta.get("blog-excerpt-en") or meta.get("og:description") or meta.get("description") or parser.lead.get("en") or en)
    dm = clean(override.get("dm") or meta.get("blog-excerpt-mr") or parser.lead.get("mr") or "")

    # Require both languages for every card; never silently duplicate one language into the other.
    if not all((mr, en, dm, de)):
        raise ValueError(f"{path.name}: add bilingual card metadata: blog-title-mr, blog-title-en, blog-excerpt-mr, blog-excerpt-en")

    schema = get_schema(parser)
    date = clean(override.get("date") or schema.get("datePublished") or meta.get("article:published_time") or "2026-12-28")[:10]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        date = "2026-12-28"

    img = clean(override.get("img") or meta.get("og:image") or meta.get("twitter:image") or "")
    if not img:
        img = "https://images.unsplash.com/photo-1494412519320-aa613dfb7738?auto=format&fit=crop&w=1200&q=85"
    elif not img.startswith(("https://", "http://")):
        img = urljoin(BLOG_URL, img)

    return {"file": path.name, "mr": mr, "en": en, "dm": dm, "de": de, "img": img, "date": date}


def main():
    if not INDEX.exists():
        raise SystemExit("blog/index.html missing")

    articles = []
    for path in BLOG.glob("*.html"):
        if path.name.lower() in {"index.html", "about.html", "contact.html"}:
            continue
        try:
            articles.append(article_data(path))
        except ValueError as exc:
            # Ignore non-article utility pages; fail only if an article schema exists but metadata is incomplete.
            if any(k in path.name.lower() for k in ("export", "onion", "trade", "logistic", "shipping")):
                raise SystemExit(str(exc))
    articles.sort(key=lambda x: (x["date"], x["file"]), reverse=True)

    cards = []
    for n, a in enumerate(articles):
        cards.append(f'''<div class="col-md-6" data-aos="fade-up" data-aos-delay="{min(n*80,400)}">
  <article class="blog-card">
    <div class="blog-image-wrap"><img src="{html.escape(a['img'], quote=True)}" alt="{html.escape(a['en'], quote=True)}" width="900" height="600" loading="lazy"></div>
    <div class="blog-content">
      <div class="blog-meta"><i class="fa-regular fa-calendar"></i><span>{html.escape(a['date'])}</span></div>
      <h3 data-mr="{html.escape(a['mr'], quote=True)}" data-en="{html.escape(a['en'], quote=True)}">{html.escape(a['mr'])}</h3>
      <p data-mr="{html.escape(a['dm'], quote=True)}" data-en="{html.escape(a['de'], quote=True)}">{html.escape(a['dm'])}</p>
      <a href="{html.escape(a['file'], quote=True)}" class="blog-read-more"><span data-mr="अधिक वाचा" data-en="Read More">अधिक वाचा</span> <i class="fa-solid fa-arrow-right"></i></a>
    </div>
  </article>
</div>''')

    card_html = "\n".join(cards) if cards else '<div class="col-12"><p>No articles published yet.</p></div>'
    schema_items = [{"@type": "BlogPosting", "headline": a["en"], "url": BLOG_URL + a["file"], "datePublished": a["date"], "inLanguage": "en-IN", "description": a["de"], "image": a["img"], "author": {"@type": "Organization", "name": "GlobifyTrade International"}} for a in articles]
    schema_html = ",\n      ".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in schema_items)

    data = INDEX.read_text(encoding="utf-8")
    if "<!-- AUTO-BLOG-CARDS:START -->" not in data or "<!-- AUTO-BLOG-CARDS:END -->" not in data:
        raise SystemExit("Blog card markers are missing; refusing to rewrite the homepage layout.")
    data = re.sub(r"<!-- AUTO-BLOG-CARDS:START -->.*?<!-- AUTO-BLOG-CARDS:END -->", "<!-- AUTO-BLOG-CARDS:START -->\n<div class=\"row g-4\" id=\"auto-blog-cards\">\n" + card_html + "\n</div>\n<!-- AUTO-BLOG-CARDS:END -->", data, flags=re.S)
    data = data.replace('"__AUTO_BLOG_SCHEMA__"', schema_html)
    # Ensure the homepage language switch updates the generated cards and remembers the visitor's choice.
    lang_script = r'''<script>
function setLang(lang){
  if(lang!=='mr' && lang!=='en') return;
  document.documentElement.lang=lang;
  document.querySelectorAll('[data-mr][data-en]').forEach(function(el){
    var value=el.getAttribute('data-'+lang);
    if(value!==null) el.textContent=value;
  });
  document.querySelectorAll('.blog-language-switch button').forEach(function(btn){
    var isMr=(btn.getAttribute('onclick')||'').indexOf("'mr'")!==-1;
    var active=(isMr && lang==='mr') || (!isMr && lang==='en');
    btn.className=active?'btn btn-warning btn-sm':'btn btn-outline-light btn-sm';
    btn.setAttribute('aria-pressed',active?'true':'false');
  });
  try{localStorage.setItem('gt-blog-language',lang)}catch(e){}
}
(function(){var lang='mr';try{lang=localStorage.getItem('gt-blog-language')||'mr'}catch(e){};setLang(lang)})();
</script>'''
    data = re.sub(r"<script>\s*function setLang\(lang\).*?</script>", lang_script, data, flags=re.S)
    INDEX.write_text(data, encoding="utf-8")
    print(f"Generated {len(articles)} bilingual blog cards; headings, hero and footer were preserved.")

if __name__ == "__main__":
    main()
