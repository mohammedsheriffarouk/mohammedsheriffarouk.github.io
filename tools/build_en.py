#!/usr/bin/env python3
"""Pre-render the English version of every bilingual page into /en/<page>/.

Why: the site used to switch language in the browser on the same URL, so Google
saw one URL with two languages. Now each language has its own URL:

    Arabic   https://mohamed-sherif.com/<page>/      (the hand-written HTML)
    English  https://mohamed-sherif.com/en/<page>/   (generated here from content-en.js)

Both versions carry hreflang links to each other, their own canonical URL and a
data-page-lang attribute; the sitemap lists both with xhtml:link alternates.

Run after the other builds:
    python3 tools/build_service_pages.py && python3 tools/build_blog.py && python3 tools/build_en.py
"""
import json, os, re, subprocess, urllib.parse, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://mohamed-sherif.com"
BOT = "bot|crawl|spider|slurp|bingpreview|facebookexternalhit|embedly|whatsapp|telegram|lighthouse|headless|preview"

# pages ("" = home) that have an English dictionary next to them
PAGES = sorted(p for p in [""] + [d + "/" for d in os.listdir(ROOT)
               if os.path.isfile(os.path.join(ROOT, d, "content-en.js")) and os.path.isfile(os.path.join(ROOT, d, "index.html"))])
EN_SET = set(PAGES)

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


def load_en(page):
    path = os.path.join(ROOT, page, "content-en.js")
    out = subprocess.run(["node", "-e", "const fs=require('fs');eval(fs.readFileSync(process.argv[1],'utf8')+';process.stdout.write(JSON.stringify(EN))')", path],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def inner_span(s, start_tag_end, name):
    """Return the index of the matching </name> for an element whose start tag ends at start_tag_end."""
    depth, i = 1, start_tag_end
    pat = re.compile(r"<(/?)" + name + r"\b[^>]*?(/?)>", re.I)
    while True:
        m = pat.search(s, i)
        if not m:
            raise ValueError("unclosed <%s>" % name)
        if m.group(1):
            depth -= 1
            if depth == 0:
                return m.start(), m.end()
        elif not m.group(2):
            depth += 1
        i = m.end()


def translate(s, en):
    # data-i18n inner HTML (process from the end so earlier offsets stay valid)
    hits = list(re.finditer(r'<([a-zA-Z][\w-]*)\b[^>]*?\sdata-i18n="([^"]+)"[^>]*>', s))
    for m in reversed(hits):
        name, key = m.group(1).lower(), m.group(2)
        if name in VOID or key not in en:
            continue
        a, _ = inner_span(s, m.end(), name)
        s = s[:m.end()] + en[key] + s[a:]

    # data-i18n-attr="attr:key;attr:key"
    def fix_attrs(m):
        tag = m.group(0)
        for pair in re.search(r'data-i18n-attr="([^"]+)"', tag).group(1).split(";"):
            if ":" not in pair:
                continue
            attr, key = [x.strip() for x in pair.split(":", 1)]
            if key not in en:
                continue
            val = en[key].replace("&", "&amp;").replace('"', "&quot;")
            if re.search(r'\s' + re.escape(attr) + r'="', tag):
                tag = re.sub(r'(\s' + re.escape(attr) + r'=")[^"]*(")', lambda mm: mm.group(1) + val + mm.group(2), tag, count=1)
            else:
                tag = tag[:-1].rstrip("/") + f' {attr}="{val}">'
        return tag
    s = re.sub(r'<[a-zA-Z][^>]*\sdata-i18n-attr="[^"]+"[^>]*>', fix_attrs, s)
    return s


def set_meta(s, en):
    t, d = en.get("meta.title"), en.get("meta.desc")
    q = lambda v: v.replace("&", "&amp;").replace('"', "&quot;")
    if t:
        s = re.sub(r"<title>.*?</title>", "<title>" + t.replace("&", "&amp;").replace("<", "&lt;") + "</title>", s, count=1, flags=re.S)
        for prop in ('property="og:title"', 'name="twitter:title"'):
            s = re.sub(r'(<meta ' + prop + r' content=")[^"]*(")', lambda m: m.group(1) + q(t) + m.group(2), s, count=1)
    if d:
        for prop in ('name="description"', 'property="og:description"', 'name="twitter:description"'):
            s = re.sub(r'(<meta ' + prop + r' content=")[^"]*(")', lambda m: m.group(1) + q(d) + m.group(2), s, count=1)
    s = s.replace('<meta property="og:locale" content="ar_EG">', '<meta property="og:locale" content="en_US">')
    s = s.replace('<meta property="og:locale:alternate" content="en_US">', '<meta property="og:locale:alternate" content="ar_EG">')
    return s


def rewrite_urls(s, page):
    """Relative links in the English copy: pages that have English stay in /en/, everything else becomes root-absolute."""
    base = f"{SITE}/{page}"

    def fix(u):
        u0 = u.strip()
        if not u0 or u0.startswith(("#", "/", "http:", "https:", "mailto:", "tel:", "data:", "javascript:", "{", "//")):
            return u
        full = urllib.parse.urljoin(base, u0)
        parts = urllib.parse.urlsplit(full)
        path = parts.path
        rel = path.lstrip("/")
        if rel.endswith("index.html"):
            rel = rel[: -len("index.html")]
        is_page = path.endswith("/") or path.endswith("index.html")
        if is_page and rel in EN_SET:
            path = "/en/" + rel
        tail = ("?" + parts.query if parts.query else "") + ("#" + parts.fragment if parts.fragment else "")
        return path + tail

    def attr(m):
        name, q, val = m.group(1), m.group(2), m.group(3)
        if name.lower() == "srcset":
            val = ", ".join(" ".join([fix(x.strip().split(" ")[0])] + x.strip().split(" ")[1:]) for x in val.split(","))
        else:
            val = fix(val)
        return f" {name}={q}{val}{q}"
    s = re.sub(r'\s(href|src|srcset|poster|data-src|action)=(["\'])(.*?)\2', attr, s)
    s = re.sub(r"url\((['\"]?)(?!data:|https?:|/|#)([^)'\"]+)\1\)", lambda m: f"url({m.group(1)}{fix(m.group(2))}{m.group(1)})", s)
    return s


def alt_links(page):
    ar, en = f"{SITE}/{page}", f"{SITE}/en/{page}"
    return (f'\n  <link rel="alternate" hreflang="ar" href="{ar}">'
            f'\n  <link rel="alternate" hreflang="en" href="{en}">'
            f'\n  <link rel="alternate" hreflang="x-default" href="{ar}">')


HEAD_SCRIPT = re.compile(r"\n?\s*<script>\s*/\*\s*set language before first paint[^<]*?</script>|\n?\s*<script>(?:(?!</script>).)*?ms-lang(?:(?!</script>).)*?</script>", re.S)


def ar_head_script(page):
    en = f"/en/{page}"
    return ("\n  <script>/* Arabic page. English lives at " + en + ". Humans with an English preference are sent there; crawlers are not. */"
            "(function(){var q=new URLSearchParams(location.search).get(\"lang\"),s=null;try{s=localStorage.getItem(\"ms-lang\")}catch(e){}"
            "if(q===\"ar\"){try{localStorage.setItem(\"ms-lang\",\"ar\")}catch(e){}return}"
            "var bot=/" + BOT + "/i.test(navigator.userAgent),dev=String(navigator.language||\"\").toLowerCase().indexOf(\"ar\")!==0;"
            "if(q===\"en\"||s===\"en\"||(!s&&!bot&&dev)){location.replace(\"" + en + "\"+location.hash)}})();</script>")


def en_head_script(page):
    ar = f"/{page}"
    return ("\n  <script>/* English page. Arabic lives at " + ar + ". */"
            "(function(){var q=new URLSearchParams(location.search).get(\"lang\"),s=null;try{s=localStorage.getItem(\"ms-lang\")}catch(e){}"
            "if(q===\"en\"){try{localStorage.setItem(\"ms-lang\",\"en\")}catch(e){}return}"
            "if(q===\"ar\"||s===\"ar\"){location.replace(\"" + ar + "\"+location.hash)}})();</script>")


def plain_head_script():
    # pages without an English copy: switch in place only on an explicit choice, never by device language
    return ("\n  <script>/* set language before first paint (explicit choice only, so crawlers always get Arabic) */"
            "(function(){var l=new URLSearchParams(location.search).get(\"lang\");if(l!==\"en\"&&l!==\"ar\"){try{l=localStorage.getItem(\"ms-lang\")}catch(e){}}"
            "if(l===\"en\"){document.documentElement.lang=\"en\";document.documentElement.dir=\"ltr\"}})();</script>")


def strip_alt(s):
    return re.sub(r'\n?\s*<link rel="alternate" hreflang="[^"]+" href="[^"]*">', "", s)


def mark_html(s, lang):
    def fix(m):
        tag = re.sub(r'\s(lang|dir|data-page-lang)="[^"]*"', "", m.group(0))
        return tag[:-1] + f' lang="{lang}" dir="{"ltr" if lang == "en" else "rtl"}" data-page-lang="{lang}">'
    return re.sub(r"<html\b[^>]*>", fix, s, count=1)


def build():
    os.makedirs(os.path.join(ROOT, "en"), exist_ok=True)
    built = []
    for page in PAGES:
        src_path = os.path.join(ROOT, page, "index.html")
        s = open(src_path, encoding="utf-8").read()
        s = strip_alt(s)
        # ---- Arabic page: canonical stays, add hreflang + redirect script
        ar = HEAD_SCRIPT.sub("", s, count=1)
        ar = mark_html(ar, "ar")
        ar = re.sub(r'(<link rel="canonical" href="[^"]*">)', lambda m: m.group(1) + alt_links(page), ar, count=1)
        ar = ar.replace("</title>", "</title>" + ar_head_script(page), 1) if "<title>" in ar else ar
        open(src_path, "w", encoding="utf-8").write(ar)

        # ---- English page
        en = load_en(page)
        e = HEAD_SCRIPT.sub("", s, count=1)
        e = mark_html(e, "en")
        e = translate(e, en)
        e = set_meta(e, en)
        e = re.sub(r'(<link rel="canonical" href=")[^"]*(">)', lambda m: m.group(1) + f"{SITE}/en/{page}" + m.group(2), e, count=1)
        e = re.sub(r'(<meta property="og:url" content=")[^"]*(")', lambda m: m.group(1) + f"{SITE}/en/{page}" + m.group(2), e, count=1)
        e = re.sub(r'(<link rel="canonical" href="[^"]*">)', lambda m: m.group(1) + alt_links(page), e, count=1)
        e = e.replace("</title>", "</title>" + en_head_script(page)
                      + f'\n  <meta name="ms-en-pages" content="{",".join(PAGES)}">', 1)
        e = rewrite_urls(e, page)
        out_dir = os.path.join(ROOT, "en", page)
        os.makedirs(out_dir, exist_ok=True)
        open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8").write(e)
        built.append(page)

    # pages with no English copy: Arabic always for crawlers
    for dirpath, _, files in os.walk(ROOT):
        rel = os.path.relpath(dirpath, ROOT).replace(os.sep, "/")
        rel = "" if rel == "." else rel + "/"
        if "index.html" not in files or rel.startswith(("en/", ".git", "tools/", "assets/")) or rel in EN_SET:
            continue
        p = os.path.join(dirpath, "index.html")
        t = open(p, encoding="utf-8").read()
        if 'navigator.language' in t.split("</head>")[0]:
            t2 = HEAD_SCRIPT.sub(plain_head_script(), t, count=1)
            if t2 != t:
                open(p, "w", encoding="utf-8").write(t2)

    sitemap(built)
    print("built English pages:", ", ".join("/en/" + p for p in built))


def sitemap(built):
    path = os.path.join(ROOT, "sitemap.xml")
    old = open(path, encoding="utf-8").read()
    urls = re.findall(r"<loc>([^<]+)</loc>(?:<lastmod>([^<]+)</lastmod>)?", old)
    urls = [(u, m) for u, m in urls if "/en/" not in u]
    today = datetime.date.today().isoformat()
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for u, m in urls:
        page = u[len(SITE) + 1:]
        mod = f"<lastmod>{m or today}</lastmod>"
        if page in built:
            alts = (f'\n    <xhtml:link rel="alternate" hreflang="ar" href="{SITE}/{page}"/>'
                    f'\n    <xhtml:link rel="alternate" hreflang="en" href="{SITE}/en/{page}"/>'
                    f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{SITE}/{page}"/>')
            lines.append(f"  <url><loc>{u}</loc>{mod}{alts}\n  </url>")
            lines.append(f"  <url><loc>{SITE}/en/{page}</loc>{mod}{alts}\n  </url>")
        else:
            lines.append(f"  <url><loc>{u}</loc>{mod}</url>")
    lines.append("</urlset>\n")
    open(path, "w", encoding="utf-8").write("\n".join(lines))


if __name__ == "__main__":
    build()
