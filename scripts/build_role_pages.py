#!/usr/bin/env python3
"""Build NorthPoint's "positions we place" pages (POSITIONS_WE_PLACE_v1).

    python scripts/build_role_pages.py

Writes, from scripts/np_roles.py:
  - one page per position:   controller-recruiters.html, plant-manager-recruiters.html, ...
  - the new category pages:  finance-, administrative-, operations-, manufacturing-recruiters.html
  - the role links inside the hand-written hr/sales/marketing pages (between ROLES markers)
  - the Positions We Place grid on the home page (between POSITIONS markers)
  - the positions list in llms.txt (between POSITIONS markers)
  - the shared footer on every inner page, and the old "accounting and finance goes to
    Staff Financial" lines, which said NorthPoint does not place finance roles. It does now
    (controllers, bookkeepers, staff accountants); CFO searches still go to Staff Financial.

Safe to run again: every step rewrites its own output, nothing appends.
sitemap.xml needs no edit; app.py lists every .html file it finds.
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from np_roles import CATEGORIES, HUBS, ROLES, SITE  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BY_SLUG = {r["slug"]: r for r in ROLES}
JOB_BOARD = "https://host.pcrecruiter.net/pcrbin/jobboard.aspx?uid=Staff%20Financial.npsg"

# The order categories appear in on the home page, footer and llms.txt.
CAT_ORDER = ["hr", "finance", "admin", "ops", "sales", "marketing", "mfg", "legal"]

# CITY_PAGES_v1: a few city pages linked from every role page (the hub lists all 43).
CITY_LINKS = " · ".join(
    f'<a href="/recruiters/{slug}.html">{name}</a>' for slug, name in (
        ("downtown-atlanta-ga", "Downtown Atlanta"), ("buckhead-ga", "Buckhead"), ("alpharetta-ga", "Alpharetta"),
        ("marietta-ga", "Marietta"), ("norcross-ga", "Norcross"), ("lawrenceville-ga", "Lawrenceville"),
        ("mcdonough-ga", "McDonough"), ("gainesville-ga", "Gainesville"), ("remote", "Remote"),
    )) + ' · <a href="/recruiters/">All locations</a>'

EXEC_LINKS = [
    ("alpharetta-ga", "Alpharetta, GA"), ("buckhead-ga", "Buckhead, Atlanta"),
    ("midtown-ga", "Midtown, Atlanta"), ("sandy-springs-ga", "Sandy Springs, GA"),
    ("cumberland-ga", "Cumberland, GA"), ("norcross-ga", "Norcross, GA"),
    ("remote", "Remote (U.S.)"),
]


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def plain(s: str) -> str:
    """HTML copy as plain text, for structured data and meta tags."""
    return html.unescape(re.sub(r"<[^>]+>", "", s))


def page_file(slug: str) -> str:
    return f"{slug}-recruiters.html"


def role_url(slug: str) -> str:
    return f"/{page_file(slug)}"


def place(cat: str) -> str:
    return "Atlanta & Georgia" if cat == "mfg" else "Atlanta"


def search_link(r: dict) -> str:
    from urllib.parse import quote
    return "/hire-talent/results?title=" + quote(r.get("search", r["title"]))


# ---------------------------------------------------------------- shared chrome

NAV = f"""<nav id="navbar">
  <div class="nav-inner">
    <a href="/" class="logo brand" aria-label="NorthPoint Search Group home">
      <img src="/img/np-mark.png" alt="" class="brand-mark" width="38" height="45">
      <span class="brand-text">
        <span class="brand-name">NorthPoint</span>
        <span class="brand-group">Search Group</span>
        <span class="brand-tag">Recruiting Services</span>
      </span>
    </a>
    <ul class="nav-links">
      <li><a href="/hire-talent">Hire Talent</a></li>
      <li><a href="/#services">Services</a></li>
      <li><a href="/executive-search/">Executive Search</a></li>
      <li><a href="/#brands">Our Brands</a></li>
      <li><a href="/#divisions">Specialties</a></li>
      <li><a href="/#process">How We Work</a></li>
      <li class="nav-drop" id="insightsItem">
        <button type="button" class="nav-drop-btn" id="insightsBtn" aria-expanded="false" aria-controls="insightsMenu">Hiring Insights</button>
        <div class="insights-menu" id="insightsMenu">
          <div class="insights-inner">
            <div class="insights-promo">
              <img src="https://100xworkforce.com/static/marketing/guides/100x-workforce-cover.png" alt="" width="88" height="114">
              <p>Make smarter decisions with the latest hiring trends and salary data.</p>
              <a class="btn btn-primary" href="https://100xworkforce.com/salary-guide" target="_blank" rel="noopener">Get the Salary Guide</a>
            </div>
            <ul class="insights-links">
              <li><a href="https://100xworkforce.com/salary-guide" target="_blank" rel="noopener">2026 Salary Guide</a></li>
              <li><a href="https://100xworkforce.com/salary-guide" target="_blank" rel="noopener">Accounting &amp; Finance</a></li>
              <li><a href="https://100xworkforce.com/salary-guide/legal" target="_blank" rel="noopener">Legal</a></li>
              <li><a href="https://100xworkforce.com/salary-guide/marketing" target="_blank" rel="noopener">Marketing</a></li>
              <li><a href="https://100xworkforce.com/salary-guide/hr-recruiting" target="_blank" rel="noopener">HR &amp; Recruiting</a></li>
              <li><a href="https://100xworkforce.com/salary-guide/operations-admin" target="_blank" rel="noopener">Operations &amp; Admin</a></li>
              <li><a href="https://100xworkforce.com/salary-guide/engineering" target="_blank" rel="noopener">Engineering</a></li>
              <li><a href="https://100xworkforce.com/salary-guide/it" target="_blank" rel="noopener">IT</a></li>
            </ul>
          </div>
        </div>
      </li>
      <li><a href="{JOB_BOARD}" target="_blank" rel="noopener">Find a Job</a></li>
    </ul>
    <div class="nav-ctas">
      <a href="tel:6787775627" class="btn btn-outline">678.777.5627</a>
      <a href="#get-started" class="btn btn-primary">Get Started</a>
    </div>
    <button class="hamburger" id="hamburger" aria-label="Menu"><span></span><span></span><span></span></button>
  </div>
</nav>
<div class="mob-nav" id="mobNav">
  <a href="/hire-talent">Hire Talent</a>
  <a href="/#services">Services</a>
  <a href="/executive-search/">Executive Search</a>
  <a href="/#brands">Our Brands</a>
  <a href="/#divisions">Specialties</a>
  <a href="/#process">How We Work</a>
  <div class="mob-insights">
    <button type="button" class="mob-insights-btn" id="mobInsightsBtn" aria-expanded="false" aria-controls="mobInsightsPanel">Hiring Insights</button>
    <div class="mob-insights-panel" id="mobInsightsPanel" hidden>
      <img src="https://100xworkforce.com/static/marketing/guides/100x-workforce-cover.png" alt="" width="72" height="93">
      <p>Make smarter decisions with the latest hiring trends and salary data.</p>
      <a class="btn btn-primary" href="https://100xworkforce.com/salary-guide" target="_blank" rel="noopener">Get the Salary Guide</a>
      <div class="insights-links">
        <a href="https://100xworkforce.com/salary-guide" target="_blank" rel="noopener">2026 Salary Guide</a>
        <a href="https://100xworkforce.com/salary-guide" target="_blank" rel="noopener">Accounting &amp; Finance</a>
        <a href="https://100xworkforce.com/salary-guide/legal" target="_blank" rel="noopener">Legal</a>
        <a href="https://100xworkforce.com/salary-guide/marketing" target="_blank" rel="noopener">Marketing</a>
        <a href="https://100xworkforce.com/salary-guide/hr-recruiting" target="_blank" rel="noopener">HR &amp; Recruiting</a>
        <a href="https://100xworkforce.com/salary-guide/operations-admin" target="_blank" rel="noopener">Operations &amp; Admin</a>
        <a href="https://100xworkforce.com/salary-guide/engineering" target="_blank" rel="noopener">Engineering</a>
        <a href="https://100xworkforce.com/salary-guide/it" target="_blank" rel="noopener">IT</a>
      </div>
    </div>
  </div>
  <a href="{JOB_BOARD}" target="_blank" rel="noopener">Find a Job</a>
  <a href="tel:6787775627">678.777.5627</a>
  <a href="#get-started" class="mob-cta">Get Started →</a>
</div>"""

FOOTER_BRAND_P = ("<p>NorthPoint places HR, finance and accounting, administrative, operations, sales, "
                  "marketing, paralegal, production and manufacturing talent across metro Atlanta and "
                  "nationwide. Building teams that last since 2003.</p>")


def footer_positions_col(indent: str = "      ") -> str:
    items = []
    for cat in CAT_ORDER:
        c = CATEGORIES[cat]
        href = f"/{c['file']}" if c["file"] else role_url("paralegal")
        items.append(f'{indent}    <li><a href="{href}">{esc(c["long"])}</a></li>')
    items.append(f'{indent}    <li><a href="/executive-search/">Executive Search</a></li>')
    items.append(f'{indent}    <li><a href="/recruiters/">Recruiters by City</a></li>')   # CITY_PAGES_v1
    return (f'<div class="footer-col">\n{indent}  <h4>Positions We Place</h4>\n{indent}  <ul>\n'
            + "\n".join(items) + f"\n{indent}  </ul>\n{indent}</div>")


FOOTER = f"""<footer>
  <div class="footer-inner">
    <div class="footer-top">
      <div class="footer-brand">
        <div class="brand brand--light">
          <img src="/img/np-mark.png" alt="" class="brand-mark" width="38" height="45">
          <span class="brand-text"><span class="brand-name">NorthPoint</span><span class="brand-group">Search Group</span><span class="brand-tag">Recruiting Services</span></span>
        </div>
        {FOOTER_BRAND_P}
      </div>
      {footer_positions_col()}
      <div class="footer-col">
        <h4>Our Brands</h4>
        <ul>
          <li><a href="https://www.stafffinancial.com/">Staff Financial Group: Accounting &amp; Finance</a></li>
          <li><a href="https://www.lawstaffgroup.net/">LawStaff Group: Legal</a></li>
          <li><a href="https://www.medpointpartners.com/">MedPoint Partners: Healthcare</a></li>
          <li><a href="https://www.iepstaff.com/">IEP Staff: K-12 School Therapy</a></li>
          <li>NorthPoint VAs: Virtual Assistants</li>
          <li><a href="https://www.hiremilitarytalent.com/">Hire Military Talent: Veterans</a></li>
          <li><a href="https://100xrecruiting.com/">100X Recruiting</a></li>
          <li><a href="https://100xjobs.com/">100X Jobs</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h4>Company</h4>
        <ul>
          <li><a href="/#about">About Us</a></li>
          <li><a href="/#process">How We Work</a></li>
          <li><a href="/#contact">Contact</a></li>
          <li><a href="tel:6787775627">678.777.5627</a></li>
          <li><a href="tel:4042500790">404.250.0790</a></li>
        </ul>
      </div>
    </div>
    <div class="footer-bottom">
      <p>© 2026 NorthPoint Search Group. All rights reserved.</p>
      <div class="footer-socials"><a href="https://www.linkedin.com/company/northpointsearchgroup/" target="_blank" rel="noopener" class="social-btn" aria-label="LinkedIn">in</a></div>
    </div>
  </div>
<p class="social-li" style="text-align:center;margin:14px 0 0;"><a href="https://www.linkedin.com/company/northpointsearchgroup/" target="_blank" rel="noopener" style="color:inherit;text-decoration:underline;">LinkedIn</a></p></footer>"""


def form(inquiry: str) -> str:
    return f"""<section class="cta-wrap" id="get-started">
  <div class="contact-form">
    <h3>Get Started</h3>
    <p class="form-sub">Tell us about the role. We respond within one business day.</p>
    <form id="getStartedForm" data-location="Atlanta, GA" data-inquiry="{esc(inquiry)}" novalidate>
      <div class="form-row">
        <div class="form-group"><label for="firstName">First Name *</label><input type="text" id="firstName" name="firstName" required></div>
        <div class="form-group"><label for="lastName">Last Name *</label><input type="text" id="lastName" name="lastName" required></div>
      </div>
      <div class="form-group"><label for="company">Company *</label><input type="text" id="company" name="company" required></div>
      <div class="form-group"><label for="email">Work Email *</label><input type="email" id="email" name="email" required></div>
      <div class="form-group"><label for="phone">Phone</label><input type="tel" id="phone" name="phone"></div>
      <div class="form-group"><label for="role">Role to fill</label><input type="text" id="role" name="role"></div>
      <div class="form-group"><label for="message">Anything else?</label><textarea id="message" name="message"></textarea></div>
      <button type="submit" class="form-submit" id="submitBtn">Get Started</button>
      <div id="form-msg"></div>
    </form>
  </div>
</section>"""


def head(title: str, desc: str, url: str, graph: list) -> str:
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, indent=2, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}">
  <link rel="canonical" href="{url}">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="NorthPoint Search Group">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(desc)}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{SITE}/img/favicon-512.png">
  <meta name="twitter:card" content="summary">
  <link rel="icon" type="image/png" sizes="32x32" href="/img/favicon-32.png">
  <link rel="apple-touch-icon" sizes="180x180" href="/img/favicon-180.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700&family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/css/np.css?v=hi1">
  <link rel="stylesheet" href="/css/np-pages.css">
  <script type="application/ld+json">
{ld}
  </script>
</head>"""


def tail() -> str:
    return f"""{FOOTER}
<script src="/js/human-check.js"></script>
<script src="/js/np-pages.js?v=hi1"></script>
</body>
</html>
"""


def graph(url: str, title: str, desc: str, service_name: str, service_type: str,
          crumbs: list, faq: list, areas: list, occupations: list | None = None) -> list:
    g = [
        {
            "@type": "WebPage", "@id": f"{url}#webpage", "url": url, "name": title,
            "description": desc, "isPartOf": {"@id": f"{SITE}/#website"},
            "about": {"@id": f"{url}#service"}, "breadcrumb": {"@id": f"{url}#breadcrumb"},
            "inLanguage": "en-US",
        },
        {
            "@type": "Service", "@id": f"{url}#service", "name": service_name,
            "serviceType": service_type, "provider": {"@id": f"{SITE}/#organization"},
            "areaServed": areas,
            "hasOfferCatalog": {
                "@type": "OfferCatalog", "name": "Search options",
                "itemListElement": [
                    {"@type": "Offer", "itemOffered": {"@type": "Service", "name": n}}
                    for n in ("Direct Hire search", "Retained search", "Contract and temporary staffing")
                ],
            },
        },
        {
            "@type": "BreadcrumbList", "@id": f"{url}#breadcrumb",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": n, "item": u}
                for i, (n, u) in enumerate(crumbs)
            ],
        },
        {
            "@type": "FAQPage", "@id": f"{url}#faq",
            "mainEntity": [
                {"@type": "Question", "name": plain(q),
                 "acceptedAnswer": {"@type": "Answer", "text": plain(a)}}
                for q, a in faq
            ],
        },
    ]
    if occupations:
        g[1]["audience"] = {"@type": "BusinessAudience", "audienceType": "Employers hiring " + ", ".join(occupations)}
    return g


def areas_for(cat: str) -> list:
    a = [{"@type": "City", "name": "Atlanta, Georgia"}]
    if cat == "mfg":
        a.append({"@type": "State", "name": "Georgia"})
    a.append({"@type": "Country", "name": "United States"})
    return a


def faq_html(faq: list) -> str:
    return "\n".join(
        f'    <details class="faq-item"><summary><h3>{q}</h3></summary><p>{a}</p></details>'
        for q, a in faq)


def crumb_html(crumbs: list) -> str:
    parts = []
    for i, (name, url) in enumerate(crumbs):
        if i == len(crumbs) - 1:
            parts.append(esc(name))
        else:
            parts.append(f'<a href="{url.replace(SITE, "") or "/"}">{esc(name)}</a>')
    return "<span>/</span>".join(parts)


# ---------------------------------------------------------------- role pages

def build_role(r: dict) -> str:
    cat = CATEGORIES[r["cat"]]
    url = f"{SITE}{role_url(r['slug'])}"
    h1 = f"{r['title']} Recruiters in {place(r['cat'])}"
    title = f"{r['title']} Recruiters in {'Atlanta, GA' if r['cat'] != 'mfg' else 'Atlanta & Georgia'} | NorthPoint Search Group"
    crumbs = [("Home", f"{SITE}/")]
    if cat["file"]:
        crumbs.append((cat["crumb"], f"{SITE}/{cat['file']}"))
    crumbs.append((h1, url))
    g = graph(url, title, r["desc"], h1, f"{r['title']} recruiting", crumbs, r["faq"],
              areas_for(r["cat"]), [r["plural"]])

    related = [f'      <li><a href="{role_url(s)}">{esc(BY_SLUG[s]["title"])} Recruiters</a></li>'
               for s in r["related"]]
    if cat["file"]:
        related.append(f'      <li><a href="/{cat["file"]}">All {esc(cat["long"])} Positions</a></li>')
    related.append('      <li><a href="/#divisions">Every Position We Place</a></li>')

    senior = ""
    if r.get("senior"):
        links = "\n".join(f'      <li><a href="/executive-search/{s}.html">Executive search in {esc(n)}</a></li>'
                          for s, n in EXEC_LINKS)
        senior = f"""    <h2>Leadership Searches by Location</h2>
    <ul class="link-list">
{links}
    </ul>
"""
    terms_h = "Direct Hire, Retained or Interim" if r.get("senior") else "Direct Hire, Contract or Temp"
    family = f"    <p>{cat['family']}</p>\n" if cat["family"] else ""
    see = search_link(r)
    body = f"""<body>
{NAV}

<section class="page-hero">
  <div class="section-inner">
    <div class="crumbs">{crumb_html(crumbs)}</div>
    <h1>{esc(h1)}</h1>
    <p>{r['lead']}</p>
    <div class="hero-actions">
      <a href="#get-started" class="btn btn-primary">Get Started</a>
      <a href="{see}" class="btn btn-ghost">See {esc(r['title'])} candidates</a>
    </div>
  </div>
</section>
<main class="article">
  <div class="section-inner">
    <p class="places-note"><strong>NorthPoint places {esc(r['plural'])}.</strong> Direct Hire, contract and temporary, for employers in metro Atlanta and nationwide.</p>
    <h2>What {"an" if r['title'][0] in "AEIOU" else "a"} {esc(r['title'])} Does</h2>
    <p>{r['work']}</p>
    <h2>How We Screen {esc(r['title'])} Candidates</h2>
    <p>{r['screen']}</p>
    <h2>Questions We Ask Before {"an" if r['title'][0] in "AEIOU" else "a"} {esc(r['title'])} Search</h2>
    <p>{r['scope']}</p>
    <h2>{terms_h}</h2>
    <p>{r['terms']}</p>
    <h2>Where We Recruit {esc(r['plural'])}</h2>
    <p>{cat['where']}</p>
    <p class="city-links">Recruiters by city: {CITY_LINKS}</p>
    <h2>Preview {esc(r['title'])} Candidates</h2>
    <p>See {esc(r['title'])} profiles in the NorthPoint network and narrow them by location, skills and years of experience. Profiles stay confidential. Tell us who you want to meet and we set up the conversation. <a href="{see}">See {esc(r['title'])} candidates</a>.</p>
    <h2>Other Positions We Place</h2>
    <ul class="link-list">
{chr(10).join(related)}
    </ul>
{senior}    <h2>{esc(r['title'])} Recruiting FAQ</h2>
{faq_html(r['faq'])}
{family}  </div>
</main>
{form(cat['inquiry'])}
"""
    return head(title, r["desc"], url, g) + "\n" + body + tail()


# ---------------------------------------------------------------- category hubs

def role_cards(cat_key: str) -> str:
    cards = []
    for r in ROLES:
        if r["cat"] != cat_key:
            continue
        cards.append(f'      <li><a href="{role_url(r["slug"])}"><strong>{esc(r["title"])} Recruiters</strong>'
                     f'<span>{esc(r["card"])}</span></a></li>')
    return '    <ul class="role-cards">\n' + "\n".join(cards) + "\n    </ul>"


def build_hub(cat_key: str) -> str:
    cat, hub = CATEGORIES[cat_key], HUBS[cat_key]
    url = f"{SITE}/{cat['file']}"
    title = f"{hub['h1'].replace(' in Atlanta', '')} in Atlanta, GA | NorthPoint Search Group"
    crumbs = [("Home", f"{SITE}/"), (hub["h1"], url)]
    plurals = [r["plural"] for r in ROLES if r["cat"] == cat_key]
    g = graph(url, title, hub["desc"], hub["h1"], f"{cat['long']} recruiting", crumbs, hub["faq"],
              areas_for(cat_key), plurals)
    g[0]["hasPart"] = [{"@type": "WebPage", "url": f"{SITE}{role_url(r['slug'])}", "name": f"{r['title']} Recruiters"}
                       for r in ROLES if r["cat"] == cat_key]
    sections = "\n".join(f"    <h2>{h}</h2>\n    <p>{p}</p>" for h, p in hub["sections"])
    others = [f'      <li><a href="/{CATEGORIES[k]["file"] or page_file("paralegal")}">{esc(CATEGORIES[k]["long"])} Recruiters</a></li>'
              for k in CAT_ORDER if k != cat_key]
    family = f"    <p>{cat['family']}</p>\n" if cat["family"] else ""
    body = f"""<body>
{NAV}

<section class="page-hero">
  <div class="section-inner">
    <div class="crumbs">{crumb_html(crumbs)}</div>
    <h1>{esc(hub['h1'])}</h1>
    <p>{hub['lead']}</p>
    <div class="hero-actions">
      <a href="#get-started" class="btn btn-primary">Get Started</a>
      <a href="/hire-talent" class="btn btn-ghost">Preview candidates</a>
    </div>
  </div>
</section>
<main class="article">
  <div class="section-inner">
    <h2>{esc(cat['long'])} Positions We Place</h2>
{role_cards(cat_key)}
{sections}
    <h2>Where We Recruit</h2>
    <p>{cat['where']}</p>
    <h2>Other Positions We Place</h2>
    <ul class="link-list">
{chr(10).join(others)}
      <li><a href="/#divisions">Every Position We Place</a></li>
    </ul>
    <h2>{esc(cat['long'])} Recruiting FAQ</h2>
{faq_html(hub['faq'])}
{family}  </div>
</main>
{form(cat['inquiry'])}
"""
    return head(title, hub["desc"], url, g) + "\n" + body + tail()


# ---------------------------------------------------------------- blocks inside hand-written files

def replace_block(text: str, name: str, inner: str, path: Path) -> str:
    pat = re.compile(rf"(<!-- {name}:START[^>]*-->)(.*?)(<!-- {name}:END -->)", re.S)
    if not pat.search(text):
        raise SystemExit(f"{path.name}: missing <!-- {name}:START --> / <!-- {name}:END --> markers")
    return pat.sub(lambda m: m.group(1) + inner + m.group(3), text, count=1)


def home_grid() -> str:
    cols = []
    for cat in CAT_ORDER:
        c = CATEGORIES[cat]
        roles = [r for r in ROLES if r["cat"] == cat]
        head_href = f"/{c['file']}" if c["file"] else role_url("paralegal")
        items = [f'            <li><a href="{role_url(r["slug"])}">{esc(r.get("short", r["title"]))}</a></li>' for r in roles]
        if cat == "legal":
            items.append('            <li>Legal Assistant</li>')
        heading = "Paralegal &amp; Legal Support" if cat == "legal" else esc(c["label"])
        cols.append(f"""        <div class="pos-col">
          <h3><a href="{head_href}">{heading}</a></h3>
          <ul>
{chr(10).join(items)}
          </ul>
        </div>""")
    cols.append("""        <div class="pos-col">
          <h3>Construction</h3>
          <ul>
            <li>Project Manager</li>
            <li>Superintendent</li>
            <li>Estimator</li>
            <li>Field Service Technician</li>
          </ul>
        </div>""")
    return "\n      <div class=\"pos-grid\">\n" + "\n".join(cols) + "\n      </div>\n      "


def hub_roles_block(cat_key: str) -> str:
    c = CATEGORIES[cat_key]
    return f"\n    <h2>{esc(c['long'])} Positions We Place</h2>\n{role_cards(cat_key)}\n    "


def llms_block() -> str:
    lines = ["", "NorthPoint places these positions directly (Direct Hire, contract and temporary):"]
    for cat in CAT_ORDER:
        c = CATEGORIES[cat]
        roles = [r for r in ROLES if r["cat"] == cat]
        hub = f" ({SITE}/{c['file']})" if c["file"] else ""
        lines.append(f"- **{c['long']}**{hub}: " + ", ".join(
            f"[{r['title']}]({SITE}{role_url(r['slug'])})" for r in roles))
    lines.append("- **Construction:** project managers, superintendents, estimators and field service technicians")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- sitewide wording

FINANCE_FAQ_NEW = ("NorthPoint places controllers, bookkeepers and staff accountants directly. "
                   "CFO searches go to Staff Financial Group, our accounting and finance brand.")
FINANCE_FAQ_OLD = [
    "Staff Financial Group, our finance and accounting brand, handles those roles.",
    "Our finance and accounting brand, Staff Financial Group, leads those searches.",
    "Staff Financial Group, our finance and accounting brand.",
]
CITY_FINANCE_RE = re.compile(
    r"For (remote )?accounting and finance roles(?: in ([^,<]+))?, <a href=\"([^\"]+)\">Staff Financial Group</a>, "
    r"NorthPoint's accounting and finance brand, leads the search, including CFO and controller\.")
HUB_FINANCE_OLD = ('<p>Hiring for accounting or finance? <a href="https://www.stafffinancial.com/accounting-recruiters/">'
                   "Staff Financial Group</a>, NorthPoint's accounting and finance brand, handles every level, "
                   "including CFO and controller.</p>")
HUB_FINANCE_NEW = ('<p>NorthPoint also places <a href="/finance-recruiters.html">controllers, bookkeepers and staff accountants</a>, '
                   '<a href="/administrative-recruiters.html">administrative staff</a>, '
                   '<a href="/operations-recruiters.html">operations leaders</a>, '
                   '<a href="/paralegal-recruiters.html">paralegals</a> and '
                   '<a href="/manufacturing-recruiters.html">production and manufacturing talent</a>. '
                   'See every <a href="/#divisions">position we place</a>.</p>')
EXEC_HUB_OLD = ('Accounting and finance searches, including CFO and controller roles at every level, are led by '
                '<a href="https://www.stafffinancial.com/accounting-recruiters/">Staff Financial Group</a>, '
                "NorthPoint's accounting and finance brand.")
EXEC_HUB_NEW = ('NorthPoint places <a href="/controller-recruiters.html">controllers</a>, '
                '<a href="/director-of-operations-recruiters.html">directors of operations</a> and '
                '<a href="/plant-manager-recruiters.html">plant managers</a> directly. CFO searches are led by '
                '<a href="https://www.stafffinancial.com/accounting-recruiters/">Staff Financial Group</a>, '
                "NorthPoint's accounting and finance brand.")
PRACTICES_OLD = 'and <a href="/hr-recruiters.html">HR and recruiting</a> practices.'
PRACTICES_NEW = ('<a href="/hr-recruiters.html">HR and recruiting</a>, '
                 '<a href="/finance-recruiters.html">finance and accounting</a>, '
                 '<a href="/operations-recruiters.html">operations</a> and '
                 '<a href="/manufacturing-recruiters.html">manufacturing and production</a> practices.')
FOOTER_P_RE = re.compile(r'(<div class="footer-brand">.*?)<p>[^<]*Building teams that last since 200[35]\.</p>', re.S)
FOOTER_COL_RE = re.compile(r'<div class="footer-col">\s*<h4>(?:Recruiting|Positions We Place)</h4>\s*<ul>.*?</ul>\s*</div>', re.S)


def city_finance(m: re.Match) -> str:
    remote, city, href = m.group(1), m.group(2), m.group(3)
    links = ('<a href="/controller-recruiters.html">controllers</a>, '
             '<a href="/bookkeeper-recruiters.html">bookkeepers</a> and '
             '<a href="/staff-accountant-recruiters.html">staff accountants</a>')
    where = " for remote teams" if remote else (f" in {city}" if city else "")
    return (f"NorthPoint places {links}{where} directly. CFO searches{(' in ' + city) if city else ''} are led by "
            f"<a href=\"{href}\">Staff Financial Group</a>, NorthPoint's accounting and finance brand.")


def sitewide(path: Path, text: str) -> str:
    text = text.replace(" NorthPoint runs this search directly for non-finance roles.", "")
    for old in FINANCE_FAQ_OLD:
        text = text.replace(old, FINANCE_FAQ_NEW)
    text = CITY_FINANCE_RE.sub(city_finance, text)
    text = text.replace(HUB_FINANCE_OLD, HUB_FINANCE_NEW)
    text = text.replace(EXEC_HUB_OLD, EXEC_HUB_NEW)
    # "See our marketing, sales and HR and recruiting practices." on the executive search pages
    text = text.replace("</a> " + PRACTICES_OLD, "</a>, " + PRACTICES_NEW)
    if path.name != "index.html" or path.parent != ROOT:
        text = FOOTER_P_RE.sub(lambda m: m.group(1) + FOOTER_BRAND_P, text, count=1)
        text = FOOTER_COL_RE.sub(lambda m: footer_positions_col(), text, count=1)
    return text


# ---------------------------------------------------------------- main

def write(path: Path, text: str, changed: list) -> None:
    """Write only on a real change, keeping the file's own line endings (git autocrlf on Windows)."""
    raw = path.read_bytes() if path.exists() else None
    old = raw.decode("utf-8").replace("\r\n", "\n") if raw is not None else None
    if old != text:
        newline = "\r\n" if raw is not None and b"\r\n" in raw else "\n"
        with open(path, "w", encoding="utf-8", newline=newline) as f:
            f.write(text)
        changed.append(str(path.relative_to(ROOT)).replace("\\", "/"))


def main() -> None:
    changed: list[str] = []
    generated = set()
    for r in ROLES:
        p = ROOT / page_file(r["slug"])
        write(p, build_role(r), changed)
        generated.add(p)
    for key, c in CATEGORIES.items():
        if c.get("build"):
            p = ROOT / c["file"]
            write(p, build_hub(key), changed)
            generated.add(p)

    for key in ("hr", "sales", "marketing"):
        p = ROOT / CATEGORIES[key]["file"]
        write(p, replace_block(p.read_text(encoding="utf-8"), "ROLES", hub_roles_block(key), p), changed)

    idx = ROOT / "index.html"
    write(idx, replace_block(idx.read_text(encoding="utf-8"), "POSITIONS", home_grid(), idx), changed)
    llms = ROOT / "llms.txt"
    write(llms, replace_block(llms.read_text(encoding="utf-8"), "POSITIONS", llms_block(), llms), changed)

    for p in sorted(ROOT.rglob("*.html")):
        rel = p.relative_to(ROOT).parts
        if rel[0].startswith(".") or p in generated:
            continue
        write(p, sitewide(p, p.read_text(encoding="utf-8")), changed)

    print(f"{len(ROLES)} role pages, {sum(1 for c in CATEGORIES.values() if c.get('build'))} category pages")
    print(f"{len(changed)} files changed:")
    for c in changed:
        print("  " + c)


if __name__ == "__main__":
    main()

# SHORT_TITLES_v1: keep the titles this build writes short enough for Google
if __name__ == "__main__":
    import pathlib, subprocess, sys
    subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("short_titles.py")), str(pathlib.Path(__file__).resolve().parents[1])], check=True)
