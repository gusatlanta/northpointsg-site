"""City pages: where NorthPoint recruits (CITY_PAGES_v1, 2026-11-30).

Gus: "now do the same city pages like staff financial". Same 43 locations as
stafffinancial.com/accounting-recruiters/ (27 metro Atlanta, 15 U.S. metros, remote),
published at /recruiters/<slug>.html. scripts/build_city_pages.py turns this data into pages.

Each city's copy is its own. It must not repeat sentences from Staff Financial's city pages
(another domain, same owner) or from NorthPoint's executive-search pages (same domain), or
the pages read as duplicates and stop ranking.

Fields per city
  slug        "kennesaw-ga"   (file name under recruiters/)
  name        "Kennesaw"
  place       "Kennesaw, GA"  (as shown in the H1 and title)
  state       "Georgia"       (for structured data; "United States" for remote)
  region      "metro" | "national" | "remote"
  desc        meta description, 120-158 characters
  hero        one sentence about who hires there
  market_h2   heading naming the city's districts or corridors
  market      two paragraphs about the city's employers, across all the positions NorthPoint places
  roles       one paragraph: which NorthPoint positions fit this city, by their page names
  rules_h2 / rules   national only: state and city rules that shape a hire (pay ranges, non-competes...)
  work_h2 / work     commute, shifts, hybrid or on-site norms
  faq         two or three (question, answer) pairs specific to the city
  nearby      three or four other slugs

Body copy is HTML written by hand: no raw "&" (write "and"), no em dashes, no statistics or
placement counts, no client names.
"""

KENNESAW = {
    "slug": "kennesaw-ga", "name": "Kennesaw", "place": "Kennesaw, GA", "state": "Georgia", "region": "metro",
    "desc": "Recruiters in Kennesaw, GA for HR, finance, admin, operations, sales, marketing and manufacturing roles. Direct Hire, contract and temp-to-hire.",
    "hero": "Kennesaw's employers are mostly mid-sized: headquarters, plants, distribution centers and medical device companies spread along I-75 and I-575.",
    "market_h2": "Hiring in Kennesaw: Town Center, Barrett Parkway and Chastain Road",
    "market": [
        "Where I-75 and I-575 split in Cobb County, Kennesaw's office parks and light industrial buildings house technology firms, medical device makers, manufacturers and distributors. Most run lean. One HR Manager may cover several hundred people, and one Operations Manager may own the warehouse, the drivers and the customer service desk at once, so we look for people who have worn more than one hat.",
        "Kennesaw State University, which absorbed Southern Polytechnic, sends business, marketing and engineering graduates into the local job market every semester. That makes Kennesaw a good place to hire a first Marketing Coordinator, a Staff Accountant or a Manufacturing Engineer early in a career, and we say plainly which candidates are new to the work and which have already run it.",
    ],
    "roles": "Operations Managers, Production Supervisors and Quality Managers for plants and distribution centers off I-75; HR Managers and HR Generalists who can cover a whole site; Controllers and Staff Accountants for mid-sized headquarters; Account Executives and Sales Managers for distributors; and Office Coordinators and Administrative Assistants for growing offices.",
    "work_h2": "Commute and Work Style North of I-285",
    "work": "The people who apply in Kennesaw mostly call Cobb, Cherokee or Bartow home and would rather never drive inside the Perimeter. A Town Center office pulls from Acworth, Woodstock, Marietta and Cartersville without much trouble. Floor jobs at the plants and distribution centers mean set shifts on site; desk jobs often mix home and office days. We confirm the commute, the shift and the in-office days with every candidate before you meet them.",
    "faq": [
        ("Can you staff plants and distribution centers around Kennesaw?", "Yes. We place Plant Managers, Production Supervisors, Quality Managers and Operations Managers, and we confirm each candidate's shift availability and the equipment and systems they know."),
        ("Can you find early-career candidates from Kennesaw State?", "Yes. For coordinator, staff accountant and junior engineering roles we include recent graduates when your team can train them, and we tell you who they are."),
    ],
    "nearby": ["marietta-ga", "woodstock-ga", "smyrna-ga", "cumberland-ga"],
}

METRO_ORDER = [
    "downtown-atlanta-ga", "midtown-ga", "buckhead-ga", "sandy-springs-ga", "dunwoody-ga", "cumberland-ga",
    "alpharetta-ga", "johns-creek-ga", "roswell-ga", "norcross-ga", "duluth-ga", "suwanee-ga",
    "lawrenceville-ga", "cumming-ga", "marietta-ga", "kennesaw-ga", "smyrna-ga", "woodstock-ga",
    "decatur-ga", "tucker-ga", "chamblee-ga", "college-park-ga", "peachtree-city-ga", "mcdonough-ga",
    "douglasville-ga", "gainesville-ga", "athens-ga",
]
NATIONAL_ORDER = [
    "new-york-ny", "los-angeles-ca", "chicago-il", "dallas-tx", "houston-tx", "austin-tx", "phoenix-az",
    "nashville-tn", "charlotte-nc", "denver-co", "seattle-wa", "san-francisco-ca", "washington-dc",
    "boston-ma", "miami-fl",
]


def all_cities() -> list:
    """Every city in hub order: metro Atlanta, then U.S. metros, then remote."""
    import importlib
    found = {KENNESAW["slug"]: KENNESAW}
    for mod in ("np_cities_metro_a", "np_cities_metro_b", "np_cities_national_a", "np_cities_national_b"):
        for c in importlib.import_module(mod).CITIES:
            if c["slug"] in found:
                raise SystemExit(f"{c['slug']} is defined twice")
            found[c["slug"]] = c
    order = METRO_ORDER + NATIONAL_ORDER + ["remote"]
    missing = [s for s in order if s not in found]
    extra = [s for s in found if s not in order]
    if missing or extra:
        raise SystemExit(f"city data mismatch: missing {missing}, unexpected {extra}")
    return [found[s] for s in order]
