#!/usr/bin/env python3
"""Build one landing page per company service from design-services/index.html.

Each page reuses the exact card copy, steps and FAQ from the main services page
(same data-i18n keys), so editing a card there and re-running this script keeps
every service page in step. Run:  python3 tools/build_service_pages.py
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "design-services", "index.html")
CARDS = os.path.join(ROOT, "tools", "service-pages-source.html")
SRC_EN = os.path.join(ROOT, "design-services", "content-en.js")
SITE = "https://mohamed-sherif.com"

SPLIT = {"remote-art-director", "design-department-setup", "team-development", "design-consultation"}  # pages using the two-column hero

PAGES = [
    {
        "slug": "remote-art-director", "scene_alt": "Illustration: empty director’s chair facing an open laptop on a low table", "card": "art-director", "h1": "Remote<br>Art Director.",
        "title_ar": "Remote Art Director — مدير فني لفريق التصميم في شركتك | محمد شريف",
        "title_en": "Remote Art Director — an Art Director for your design team | Mohamed Sherif",
        "desc_ar": "Art Director لفريق التصميم في شركتك دون تكلفة تعيين: جلسات صباحية يومين أو 4 أيام في الأسبوع، مراجعة وملاحظات مكتوبة، وملخص شهري. أونلاين لمصر والخليج.",
        "desc_en": "An Art Director for your company's design team without the cost of hiring one: morning sessions two or four days a week, written feedback and a monthly summary. Online for Egypt and the Gulf.",
        "faq": ["ds.111", "ds.220", "ds.101", "ds.109"],
    },
    {
        "slug": "design-department-setup", "scene_alt": "Illustration: half-assembled shelving unit with a red shelf and boxes", "card": "department-setup", "h1": "Design<br>Department Setup.",
        "title_ar": "Design Department Setup — تأسيس قسم التصميم في شهرين | محمد شريف",
        "title_en": "Design Department Setup — your design department running in two months | Mohamed Sherif",
        "desc_ar": "تأسيس قسم التصميم في شركتك وتسليمه جاهزًا للعمل خلال شهرين: الهيكل والأدوار، نموذج Brief موحد، الـ Workflow، وآلية مراجعة واعتماد التصميمات.",
        "desc_en": "Set up your company's design department and hand it over running in two months: structure and roles, a unified brief, workflow, and a review and approval process.",
        "faq": ["ds.220", "ds.101", "ds.109"],
    },
    {
        "slug": "team-development", "scene_alt": "Illustration: three paper steps rising to a red flag", "card": "team-development", "h1": "Team<br>Development.",
        "title_ar": "Team Development — جلسات تدريب لفريق التصميم | محمد شريف",
        "title_en": "Team Development — training sessions for your design team | Mohamed Sherif",
        "desc_ar": "جلسات تدريب عملية لفريق التصميم في شركتك: Branding Session، وDesign Principles Session، وكورس مصمم حسب احتياج الفريق. أونلاين أو في مقر الشركة.",
        "desc_en": "Practical training for your company's design team: a Branding Session, a Design Principles Session, and a custom course built around your team. Online or at your offices.",
        "faq": ["ds.222", "ds.109"],
    },
    {
        "slug": "design-consultation", "scene_alt": "Illustration: two chairs facing each other across a small table with two cups", "card": "consultation", "h1": "Design<br>Consultation.",
        "title_ar": "Design Consultation — جلسة استشارة تصميم 90 دقيقة | محمد شريف",
        "title_en": "Design Consultation — a 90-minute design consultation | Mohamed Sherif",
        "desc_ar": "جلسة أونلاين مدتها 90 دقيقة تعرف فيها هويتك وتصميماتك محتاجة إيه بالضبط: تقييم مختصر لأهم المشاكل وخطوات تالية واضحة.",
        "desc_en": "A 90-minute online session to find out exactly what your identity and designs need: a short assessment of the main problems and clear next steps.",
        "faq": ["ds.101", "ds.107", "ds.109"],
    },
]

EN_EXTRA = {
    "sp.all": "All company services",
    "sp.det.n": "<span>01 · The Service</span>",
    "sp.det.t": "What the service includes",
    "sp.proc.n": "<span>02 · How We Work</span>",
    "sp.faq.n": "<span>03 · FAQ</span>",
    "sp.fin.p": "Request a quote and you receive the scope and timeline before any work starts.",
}
AR_EXTRA = {
    "sp.all": "كل خدمات الشركات",
    "sp.det.n": "<span>01 · الخدمة</span>",
    "sp.det.t": "ما الذي تشمله الخدمة",
    "sp.proc.n": "<span>02 · خطوات العمل</span>",
    "sp.faq.n": "<span>03 · أسئلة متكررة</span>",
    "sp.fin.p": "اطلب عرض سعر، ويصلك نطاق العمل والمواعيد قبل أي بداية.",
}


def cut(s, start, end, inclusive=True):
    a = s.index(start)
    b = s.index(end, a) + (len(end) if inclusive else 0)
    return s[a:b]


def esc(t):
    return t.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")


def main():
    src = open(SRC, encoding="utf-8").read()
    en_src = open(SRC_EN, encoding="utf-8").read()
    cards_src = open(CARDS, encoding="utf-8").read()

    head = src[: src.index("</head>") + len("</head>")]
    head = re.sub(r'\s*<script type="application/ld\+json">.*?</script>', "", head, flags=re.S)
    nav = cut(src, '<body class="bs">', "</nav>")
    tail = src[src.index("</main>") + len("</main>"):]
    meta = cut(src, '<p class="ds-intro__meta"', "</p>")
    steps = cut(src, '<ol class="ds-steps">', "</ol>")
    final_kicker = re.search(r'<p class="bs-kicker caps" data-i18n="ds.113">.*?</p>', src).group(0)
    final_t = re.search(r'<h2 class="bs-final__t"[^>]*>.*?</h2>', src).group(0)

    for pg in PAGES:
        i = cards_src.index(f'id="{pg["card"]}"')
        art = cards_src[cards_src.rfind("<article", 0, i):cards_src.index("</article>", i) + len("</article>")]
        sub = re.search(r'<p class="ds-svc__sub"[^>]*>.*?</p>', art, re.S).group(0)
        fit = re.search(r'<p class="ds-svc__fit[^"]*"[^>]*>.*?</p>', art, re.S).group(0)
        btn = re.search(r'<a class="btn btn--primary"[^>]*>.*?</a>', art, re.S).group(0)
        btn_lg = btn.replace('class="btn btn--primary"', 'class="btn btn--primary btn--lg"', 1)
        btn_lg = re.sub(r'data-cta="[^"]*"', f'data-cta="sp_{pg["slug"].replace("-", "_")}_hero"', btn_lg, count=1)
        btn_fin = re.sub(r'data-cta="[^"]*"', f'data-cta="sp_{pg["slug"].replace("-", "_")}_final"', btn_lg, count=1)
        card = art.replace('<article class="ds-wide"', '<article', 1).replace("<article ", '<article class="ds-wide" ', 1)
        card = re.sub(r'data-cta="([^"]*)"', lambda m: f'data-cta="sp_{m.group(1)}"', card)
        faqs = "".join(re.search(rf'<details><summary><span data-i18n="{k}">.*?</details>', cards_src, re.S).group(0) + "\n" for k in pg["faq"])
        fin_p = '<p class="bs-final__p" data-i18n="ds.115">ابدأ بجلسة استشارة مدتها 90 دقيقة، واعرف بالضبط ما تحتاجه شركتك.</p>' if pg["slug"] == "design-consultation" else f'<p class="bs-final__p" data-i18n="sp.fin.p">{AR_EXTRA["sp.fin.p"]}</p>'
        all_link = f'<a class="txtlink" href="../design-services/" data-cta="sp_all_services"><span data-i18n="sp.all">{AR_EXTRA["sp.all"]}</span><span class="arrow" aria-hidden="true"><i class="ms ms--arrow-left ms--flip-ltr" aria-hidden="true"></i></span></a>'
        name = re.sub(r"<br>", " ", pg["h1"]).rstrip(".")

        h = head
        h = h.replace('data-content="Design Services"', f'data-content="{name}"')
        h = re.sub(r"<title>.*?</title>", f"<title>{pg['title_ar']}</title>", h)
        h = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + esc(pg["desc_ar"]), h)
        h = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + esc(pg["title_ar"]), h)
        h = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda m: m.group(1) + esc(pg["desc_ar"]), h)
        h = h.replace(f"{SITE}/design-services/", f"{SITE}/{pg['slug']}/")
        ld = {"@context": "https://schema.org", "@type": "Service", "name": name, "description": pg["desc_en"],
              "provider": {"@type": "Person", "name": "Mohamed Sherif", "url": SITE + "/"},
              "areaServed": ["EG", "SA", "AE", "OM", "KW", "QA", "BH"], "url": f"{SITE}/{pg['slug']}/"}
        h = h.replace("</head>", f'  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n</head>')

        n = nav.replace('href="../design-consultation/"', 'href="#details"') if pg["slug"] == "design-consultation" else nav

        split = " ds-hero--split" if pg["slug"] in SPLIT else ""
        body = f'''<main id="main">
<header class="bs-hero ds-hero{split}" id="top">
<div class="bs-wrap bs-hero__grid">
<p class="bs-kicker caps" lang="en" dir="ltr">Design Services · For Companies</p>
<h1 class="bs-hero__name bs-hero__name--wrap" lang="en" dir="ltr">{pg["h1"]}</h1>
{sub.replace('class="ds-svc__sub"', 'class="bs-hero__promise ds-hero__q"', 1)}
{fit.replace('class="ds-svc__fit', 'class="bs-hero__lead ds-svc__fit', 1)}
<div class="ds-intro__cta">
{btn_lg}
{all_link}
</div>
{meta}
</div>
<figure class="bs-wrap scene"><img src="../assets/scenes/{pg["slug"]}.webp?v=2" srcset="../assets/scenes/{pg["slug"]}-640.webp?v=2 640w, ../assets/scenes/{pg["slug"]}.webp?v=2 1280w" sizes="(max-width: 1100px) 100vw, 1040px" width="1280" height="720" alt="{pg["scene_alt"]}" fetchpriority="high" decoding="async"></figure>
</header>
<section aria-labelledby="det-title" class="bs-sec bs-sec--soft ds-sec" id="details">
<div class="bs-wrap">
<header class="bs-head">
<p class="bs-head__n" data-i18n="sp.det.n">{AR_EXTRA["sp.det.n"]}</p>
<h2 class="bs-head__t" data-i18n="sp.det.t" id="det-title">{AR_EXTRA["sp.det.t"]}</h2>
</header>
<div class="ds-svc">
{card}
</div>
</div>
</section>
<section aria-labelledby="proc-title" class="bs-sec ds-sec" id="process">
<div class="bs-wrap">
<header class="bs-head">
<p class="bs-head__n" data-i18n="sp.proc.n">{AR_EXTRA["sp.proc.n"]}</p>
<h2 class="bs-head__t" data-i18n="ds.81" id="proc-title">كيف نبدأ</h2>
</header>
{steps}
</div>
</section>
<section aria-labelledby="faq-title" class="bs-sec bs-sec--soft ds-sec" id="faq">
<div class="bs-wrap bs-faq">
<header class="bs-head">
<p class="bs-head__n" data-i18n="sp.faq.n">{AR_EXTRA["sp.faq.n"]}</p>
<h2 class="bs-head__t" data-i18n="ds.100" id="faq-title">أسئلة متكررة</h2>
</header>
<div class="faq bs-faq__list">
{faqs}</div>
</div>
</section>
<section aria-labelledby="final-title" class="bs-final">
<div class="bs-wrap bs-final__grid">
<div>
{final_kicker}
{final_t}
{fin_p}
</div>
<div class="bs-final__buy">
{btn_fin}
</div>
</div>
</section>
</main>'''
        out = h + "\n" + n + "\n\n" + body + tail
        d = os.path.join(ROOT, pg["slug"])
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(out)

        en = en_src.rstrip()
        assert en.endswith("};")
        en = re.sub(r'"meta\.title": "[^"]*"', lambda m: '"meta.title": ' + json.dumps(pg["title_en"], ensure_ascii=False), en)
        en = re.sub(r'"meta\.desc": "[^"]*"', lambda m: '"meta.desc": ' + json.dumps(pg["desc_en"], ensure_ascii=False), en)
        en = en[:-2].rstrip() + "".join(f",\n  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in EN_EXTRA.items()) + "\n};\n"
        en = en.replace("design-services — ENGLISH COPY", f"{pg['slug']} — ENGLISH COPY (generated by tools/build_service_pages.py)")
        open(os.path.join(d, "content-en.js"), "w", encoding="utf-8").write(en)
        print("built", pg["slug"])


if __name__ == "__main__":
    main()
