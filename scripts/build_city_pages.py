#!/usr/bin/env python3
"""Build NorthPoint's city pages under recruiters/ (CITY_PAGES_v1).

    python scripts/build_role_pages.py   # first: role pages and the shared footer
    python scripts/build_city_pages.py

Writes, from scripts/np_cities.py (and its np_cities_*.py parts):
  - recruiters/<slug>.html for 27 metro Atlanta cities, 15 U.S. metros and remote
  - recruiters/index.html, the "Recruiters by City" hub
  - the city links on the home page and in llms.txt (between CITIES markers)
  - a link from each executive-search city page to the matching recruiters page

Same 43 locations as stafffinancial.com/accounting-recruiters/. Safe to run again.
sitemap.xml needs no edit; app.py lists every .html file, and /recruiters/ serves the hub.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_role_pages import (  # noqa: E402
    CAT_ORDER, NAV, ROOT, SITE, esc, form, head, plain, replace_block, role_url, tail, write,
)
from np_cities import all_cities  # noqa: E402
from np_roles import CATEGORIES, ROLES  # noqa: E402

DIR = ROOT / "recruiters"
CITIES = all_cities()
BY_SLUG = {c["slug"]: c for c in CITIES}
ALL_POSITIONS = "HR, finance, administrative, operations, sales, marketing, paralegal, production and manufacturing"


def city_url(slug: str) -> str:
    return f"/recruiters/{slug}.html"


def h1_for(c: dict) -> str:
    return "Remote Recruiters for U.S. Employers" if c["region"] == "remote" else f"Recruiters in {c['place']}"


def title_for(c: dict) -> str:
    if c["region"] == "remote":
        return "Remote Recruiters & Staffing Agency | NorthPoint Search Group"
    return f"Recruiters & Staffing Agency in {c['place']} | NorthPoint Search Group"


def service_line(c: dict) -> str:
    if c["region"] == "metro":
        return (f"NorthPoint Search Group places {ALL_POSITIONS} talent with {c['name']} employers "
                "through Direct Hire, contract and temp-to-hire.")
    if c["region"] == "national":
        return (f"NorthPoint Search Group runs Direct Hire searches in {c['name']} for {ALL_POSITIONS} roles, "
                "on site, hybrid or remote.")
    return ("NorthPoint Search Group places remote and hybrid HR, finance, administrative, sales, marketing "
            "and paralegal talent with employers across the U.S.")


def how_hiring_works(c: dict) -> str:
    base = ("Send the role through the Get Started form. We build screening questions with you, interview "
            "candidates, and send a short list with each candidate's answers attached and an optional video intro.")
    if c["region"] == "metro":
        return base + " You hire Direct Hire, contract or temp-to-hire, and NorthPoint is Employer of Record for contract work."
    return (base + " You hire Direct Hire. We place contract and temporary staff only in states where NorthPoint "
            "can run payroll, so we confirm that with you before the search starts.")


def generic_faq(c: dict) -> list:
    where = "remotely" if c["region"] == "remote" else f"in {c['name']}"
    if c["region"] == "metro":
        first = ("Can we start with a contract hire and hire later?",
                 "Yes. Temp-to-hire lets you see the work first, and NorthPoint is Employer of Record during the contract period.")
    else:
        first = (f"Do you place contract staff {where}?",
                 "Only in states where NorthPoint can run payroll. Tell us the role and the state and we will confirm before the search starts.")
    return [first, (f"How do I start a search {where}?",
                    "Use the Get Started form with the role, timing and location, or call 678.777.5627.")]


def positions_grid(c: dict) -> str:
    blocks = []
    for cat in CAT_ORDER:
        if c["region"] == "remote" and cat == "mfg":
            continue
        cinfo = CATEGORIES[cat]
        head_href = f"/{cinfo['file']}" if cinfo["file"] else role_url("paralegal")
        links = ", ".join(f'<a href="{role_url(r["slug"])}">{esc(r["plural"])}</a>' for r in ROLES if r["cat"] == cat)
        blocks.append(f'      <div><h3><a href="{head_href}">{esc(cinfo["long"])}</a></h3><p>{links}</p></div>')
    return '    <div class="city-pos">\n' + "\n".join(blocks) + "\n    </div>"


def areas(c: dict) -> list:
    if c["region"] == "remote":
        return [{"@type": "Country", "name": "United States"}]
    # "Buckhead, Atlanta" stays "Buckhead, Atlanta, Georgia"; "Dallas, TX" becomes "Dallas, Texas".
    city = re.sub(r", [A-Z]{2}$", "", c["place"])
    return [{"@type": "City", "name": f"{city}, {c['state']}"}, {"@type": "State", "name": c["state"]},
            {"@type": "Country", "name": "United States"}]


def ld_graph(url: str, title: str, desc: str, name: str, crumbs: list, faq: list, area: list) -> list:
    return [
        {"@type": "WebPage", "@id": f"{url}#webpage", "url": url, "name": title, "description": desc,
         "isPartOf": {"@id": f"{SITE}/#website"}, "about": {"@id": f"{url}#service"},
         "breadcrumb": {"@id": f"{url}#breadcrumb"}, "inLanguage": "en-US"},
        {"@type": "Service", "@id": f"{url}#service", "name": name, "serviceType": "Recruiting and staffing",
         "provider": {"@id": f"{SITE}/#organization"}, "areaServed": area,
         "hasOfferCatalog": {"@type": "OfferCatalog", "name": "Positions placed",
                             "itemListElement": [{"@type": "Offer", "itemOffered": {"@type": "Service", "name": f"{r['title']} recruiting"}}
                                                 for r in ROLES]}},
        {"@type": "BreadcrumbList", "@id": f"{url}#breadcrumb",
         "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(crumbs)]},
        {"@type": "FAQPage", "@id": f"{url}#faq",
         "mainEntity": [{"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}}
                        for q, a in faq]},
    ]


def build_city(c: dict) -> str:
    url = f"{SITE}{city_url(c['slug'])}"
    h1, title = h1_for(c), title_for(c)
    crumbs = [("Home", f"{SITE}/"), ("Recruiters by City", f"{SITE}/recruiters/"), (c["place"], url)]
    faq = list(c["faq"]) + generic_faq(c)
    g = ld_graph(url, title, c["desc"], h1, crumbs, faq, areas(c))

    rules = ""
    if c.get("rules"):
        rules = f"    <h2>{c['rules_h2']}</h2>\n    <p>{c['rules']}</p>\n"
    exec_link = ""
    if (ROOT / "executive-search" / f"{c['slug']}.html").exists():
        exec_link = (f'    <p>Hiring a director, VP or C-suite leader? See <a href="/executive-search/{c["slug"]}.html">'
                     f"executive search in {esc(c['place'])}</a>.</p>\n")
    nearby = " · ".join(f'<a href="{city_url(s)}">{esc(BY_SLUG[s]["place"])}</a>' for s in c["nearby"])
    where = "Remotely" if c["region"] == "remote" else f"in {esc(c['name'])}"
    faq_html = "\n".join(f'    <details class="faq-item"><summary><h3>{q}</h3></summary><p>{a}</p></details>' for q, a in faq)
    crumb_html = (f'<a href="/">Home</a><span>/</span><a href="/recruiters/">Recruiters by City</a>'
                  f"<span>/</span>{esc(c['place'])}")
    body = f"""<body>
{NAV}

<section class="page-hero">
  <div class="section-inner">
    <div class="crumbs">{crumb_html}</div>
    <h1>{esc(h1)}</h1>
    <p>{c['hero']} {service_line(c)}</p>
    <div class="hero-actions">
      <a href="#get-started" class="btn btn-primary">Get Started</a>
      <a href="/hire-talent" class="btn btn-ghost">Preview candidates</a>
    </div>
  </div>
</section>
<main class="article">
  <div class="section-inner">
    <h2>{c['market_h2']}</h2>
{chr(10).join(f"    <p>{p}</p>" for p in c['market'])}
    <h2>Positions We Place {where}</h2>
    <p>{c['roles']}</p>
{positions_grid(c)}
{rules}    <h2>{c['work_h2']}</h2>
    <p>{c['work']}</p>
    <h2>How Hiring Works</h2>
    <p>{how_hiring_works(c)}</p>
{exec_link}    <h2>{"Remote" if c["region"] == "remote" else esc(c["name"])} Hiring FAQ</h2>
{faq_html}
    <h2>Nearby Areas We Serve</h2>
    <p>{nearby} · <a href="/recruiters/">All locations</a></p>
  </div>
</main>
{form("Recruiting: " + c["place"]).replace('data-location="Atlanta, GA"', f'data-location="{esc(c["place"])}"')}
"""
    return head(title, c["desc"], url, g) + "\n" + body + tail()


def build_hub() -> str:
    url = f"{SITE}/recruiters/"
    title = "Recruiters by City: Metro Atlanta and U.S. Metros | NorthPoint Search Group"
    desc = ("NorthPoint Search Group recruiters by city: 27 metro Atlanta communities, 15 U.S. metros and remote. "
            "HR, finance, admin, operations, sales and more.")
    faq = [
        ("Where does NorthPoint recruit?", "Across metro Atlanta, in major U.S. metros and for remote roles nationwide. NorthPoint is based in metro Atlanta."),
        ("Do you place contract staff outside Georgia?", "Only in states where NorthPoint can run payroll. Direct Hire searches run anywhere in the U.S."),
        ("How do I start a search?", "Use the Get Started form with the role, timing and location, or call 678.777.5627."),
    ]
    crumbs = [("Home", f"{SITE}/"), ("Recruiters by City", url)]
    g = ld_graph(url, title, desc, "Recruiters by City", crumbs, faq, [{"@type": "Country", "name": "United States"}])
    g[0]["mainEntity"] = {"@type": "ItemList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": h1_for(c), "url": f"{SITE}{city_url(c['slug'])}"}
        for i, c in enumerate(CITIES)]}

    def links(region: str) -> str:
        return "\n".join(f'      <li><a href="{city_url(c["slug"])}">{esc(c["place"])}</a></li>'
                         for c in CITIES if c["region"] == region)
    cats = "\n".join(
        f'      <li><a href="/{CATEGORIES[k]["file"] or "paralegal-recruiters.html"}">{esc(CATEGORIES[k]["long"])} Recruiters</a></li>'
        for k in CAT_ORDER)
    faq_html = "\n".join(f'    <details class="faq-item"><summary><h3>{q}</h3></summary><p>{a}</p></details>' for q, a in faq)
    body = f"""<body>
{NAV}

<section class="page-hero">
  <div class="section-inner">
    <div class="crumbs"><a href="/">Home</a><span>/</span>Recruiters by City</div>
    <h1>Recruiters by City</h1>
    <p>NorthPoint Search Group places {ALL_POSITIONS} talent across metro Atlanta, in major U.S. metros and for remote roles. Pick a city to see who hires there and how we recruit for it.</p>
    <div class="hero-actions">
      <a href="#get-started" class="btn btn-primary">Get Started</a>
      <a href="/#divisions" class="btn btn-ghost">Positions we place</a>
    </div>
  </div>
</section>
<main class="article">
  <div class="section-inner">
    <h2>Metro Atlanta</h2>
    <p>NorthPoint is based in metro Atlanta and places Direct Hire, contract and temp-to-hire staff across the region, from Downtown and the Perimeter to Gwinnett, Cobb, the south side and north Georgia.</p>
    <ul class="link-list">
{links("metro")}
    </ul>
    <h2>U.S. Metros</h2>
    <p>Outside Georgia we run Direct Hire searches for on-site, hybrid and remote roles. We place contract and temporary staff only in states where NorthPoint can run payroll.</p>
    <ul class="link-list">
{links("national")}
    </ul>
    <h2>Remote</h2>
    <ul class="link-list">
{links("remote")}
    </ul>
    <h2>Positions We Place</h2>
    <ul class="link-list">
{cats}
      <li><a href="/executive-search/">Executive Search</a></li>
    </ul>
    <h2>Recruiters by City FAQ</h2>
{faq_html}
  </div>
</main>
{form("Recruiting: location not listed")}
"""
    return head(title, desc, url, g) + "\n" + body + tail()


def home_block() -> str:
    def chips(region: str) -> str:
        return "\n".join(f'        <li><a href="{city_url(c["slug"])}">{esc(c["place"])}</a></li>'
                         for c in CITIES if c["region"] == region)
    return f"""
    <div class="city-band">
      <h3>Recruiters by City</h3>
      <p>Metro Atlanta</p>
      <ul class="city-chips">
{chips("metro")}
      </ul>
      <p>U.S. metros and remote</p>
      <ul class="city-chips">
{chips("national")}
{chips("remote")}
        <li><a href="/recruiters/">All locations</a></li>
      </ul>
    </div>
    """


def llms_block() -> str:
    lines = ["", "Hub: https://www.northpointsearchgroup.com/recruiters/", ""]
    for region, label in (("metro", "Metro Atlanta"), ("national", "U.S. metros (Direct Hire; contract only where NorthPoint can run payroll)"), ("remote", "Remote")):
        lines.append(f"- **{label}:** " + ", ".join(f"[{c['place']}]({SITE}{city_url(c['slug'])})"
                                                   for c in CITIES if c["region"] == region))
    return "\n".join(lines) + "\n"


EXEC_NEARBY = "    <h2>Nearby Areas We Serve</h2>"


def link_exec_page(path: Path, text: str) -> str:
    c = BY_SLUG.get(path.stem)
    if not c or city_url(c["slug"]) in text:
        return text
    line = (f'    <p>Hiring below the leadership level? NorthPoint places every position in {esc(c["name"])}: '
            f'see <a href="{city_url(c["slug"])}">recruiters in {esc(c["place"])}</a>.</p>\n')
    return text.replace(EXEC_NEARBY, line + EXEC_NEARBY, 1)


def main() -> None:
    changed: list[str] = []
    DIR.mkdir(exist_ok=True)
    for c in CITIES:
        write(DIR / f"{c['slug']}.html", build_city(c), changed)
    write(DIR / "index.html", build_hub(), changed)

    idx = ROOT / "index.html"
    write(idx, replace_block(idx.read_text(encoding="utf-8"), "CITIES", home_block(), idx), changed)
    llms = ROOT / "llms.txt"
    write(llms, replace_block(llms.read_text(encoding="utf-8"), "CITIES", llms_block(), llms), changed)

    for p in sorted((ROOT / "executive-search").glob("*.html")):
        text = p.read_text(encoding="utf-8")
        write(p, link_exec_page(p, text), changed)
    # Executive search hub: point to the city pages, and list every function, not only three.
    p = ROOT / "executive-search" / "index.html"
    t = p.read_text(encoding="utf-8")
    if 'href="/recruiters/"' not in t:
        t = t.replace("    <h2>Recruiting by Function</h2>",
                      '    <p>Hiring below the leadership level? See <a href="/recruiters/">recruiters by city</a> '
                      "for every position we place in each location.</p>\n    <h2>Recruiting by Function</h2>", 1)
    functions = "\n".join(
        f'      <li><a href="/{CATEGORIES[k]["file"] or "paralegal-recruiters.html"}">{esc(CATEGORIES[k]["long"])} Recruiters</a></li>'
        for k in CAT_ORDER)
    t = re.sub(r'(<h2>Recruiting by Function</h2>\s*<ul class="link-list">\n).*?(\s*</ul>)',
               lambda m: m.group(1) + functions + m.group(2), t, count=1, flags=re.S)
    write(p, t, changed)

    print(f"{len(CITIES)} city pages + hub")
    print(f"{len(changed)} files changed:")
    for f in changed:
        print("  " + f)


if __name__ == "__main__":
    main()

# SHORT_TITLES_v1: keep the titles this build writes short enough for Google
if __name__ == "__main__":
    import pathlib, subprocess, sys
    subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("short_titles.py")), str(pathlib.Path(__file__).resolve().parents[1])], check=True)
