import json
import os
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from flask import Flask, Response, abort, jsonify, redirect, request, send_from_directory

app = Flask(__name__)
BASE = os.path.dirname(os.path.abspath(__file__))

# CROSS_DOMAIN_CANONICAL_v1 (2026-09-30): the ONE address every copy of this
# page claims as its own - canonical tag, share tags, structured data.
#
# It used to be northpointsg.com, and each host rewrote the address to name
# ITSELF. That made two websites serving byte-identical content, each
# self-canonicalising: textbook duplicate content. Google picks one and
# suppresses the other, and inbound links split between them.
#
# northpointsearchgroup.com wins because it matches the brand people search
# for, it is already what hundredx records as the firm's domain and what
# candidate reference forms print, and Search Console shows it with the
# larger share of traffic. northpointsg.com and www.northpointsg.com now
# 301 to this canonical host so the old domain stops serving a duplicate
# site and sitemap.
CANONICAL = os.environ.get(
    "CANONICAL_URL", "https://www.northpointsearchgroup.com").rstrip("/")

# Hosts that still serve robots.txt and sitemap.xml. northpointsg.com is
# listed so a request that somehow skipped the 301 would still name itself;
# live traffic on those hosts never reaches these routes.
_SITE_HOSTS = {
    "northpointsg.com": "https://www.northpointsg.com",
    "www.northpointsg.com": "https://www.northpointsg.com",
    "northpointsearchgroup.com": "https://www.northpointsearchgroup.com",
    "www.northpointsearchgroup.com": "https://www.northpointsearchgroup.com",
}

# LEGACY_DOMAIN_REDIRECT_v1: every request on the old domain 301s to CANONICAL,
# keeping the path and query string. Other hosts (the canonical domain, the
# Render hostname, localhost) keep serving the site.
_LEGACY_REDIRECT_HOSTS = frozenset({
    "northpointsg.com",
    "www.northpointsg.com",
})

# Only these kinds of files are served - never the site's own code or the git folder.
_PUBLIC_EXT = {".html", ".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg", ".ico",
               ".css", ".js", ".pdf", ".woff", ".woff2", ".mp4"}

# GA4_TAG_v1: one measurement id, injected into the <head> of every HTML
# response. Pages are static files with no shared template, so this is what
# makes a new page pick the tag up on its own.
GA_MEASUREMENT_ID = "G-BFY7LW6EWC"
_GA_SNIPPET = (
    "<!-- Google tag (gtag.js) -->\n"
    f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_MEASUREMENT_ID}"></script>\n'
    "<script>\n"
    "  window.dataLayer = window.dataLayer || [];\n"
    "  function gtag(){dataLayer.push(arguments);}\n"
    "  gtag('js', new Date());\n"
    "\n"
    f"  gtag('config', '{GA_MEASUREMENT_ID}');\n"
    "</script>\n"
)
_HEAD_OPEN = re.compile(r"<head\b[^>]*>", re.IGNORECASE)


def _request_hostname() -> str:
    """Host header without a port, lowercased."""
    return (request.host or "").split(":")[0].lower()


def _site_url() -> str:
    """The https address of the site the visitor asked for."""
    return _SITE_HOSTS.get(_request_hostname(), CANONICAL)


def _serve_text(filename: str, mimetype: str) -> Response:
    """Serve a text file exactly as it is on disk.

    Deliberately NOT per-host. This used to swap the address for whichever
    host the visitor arrived on, which is what created the duplicate-content
    problem: both domains claimed themselves as canonical. Every visitor now
    gets the same CANONICAL address, so the two hosts consolidate into one
    result instead of competing.

    The files themselves are written with the canonical address, so there is
    nothing to substitute. Keep it that way - if you reintroduce a rewrite
    here, you reintroduce the duplicate content.
    """
    with open(os.path.join(BASE, filename), encoding="utf-8") as f:
        return Response(f.read(), mimetype=mimetype)


@app.route('/')
def index():
    return _serve_text('index.html', "text/html")


# Search engines and AI assistants are all welcome (listed by name so it's explicit).
_AI_CRAWLERS = ("Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot",
                "Claude-SearchBot", "Claude-User", "anthropic-ai", "PerplexityBot", "Perplexity-User",
                "Google-Extended", "Applebot", "Applebot-Extended", "CCBot", "meta-externalagent",
                "Amazonbot", "DuckAssistBot", "cohere-ai")


@app.route('/robots.txt')
def robots():
    lines = ["User-agent: *", "Allow: /", ""]
    for bot in _AI_CRAWLERS:
        lines += [f"User-agent: {bot}", "Allow: /", ""]
    lines.append(f"Sitemap: {_site_url()}/sitemap.xml")
    return Response("\n".join(lines) + "\n", mimetype="text/plain")


@app.route('/llms.txt')
def llms_txt():
    """Plain-language summary for AI assistants (llmstxt.org convention)."""
    return _serve_text('llms.txt', "text/plain")


@app.route('/sitemap.xml')
def sitemap():
    """Every public page on the site. Legacy northpointsg.com hosts 301 here first.

    SITEMAP_PAGES_v1 (2026-11): the site now has real inner pages (executive search by city and the
    marketing, sales and HR recruiting pages), so they are listed here. Pages are found by walking
    the folder for .html files, so a new page is picked up on the next deploy with no edit here.
    A folder's index.html is listed as the folder URL (/executive-search/). Not listed: #anchors,
    the off-site job board, llms.txt and robots.txt.
    """
    def lastmod(path):
        return datetime.fromtimestamp(os.path.getmtime(path), tz=timezone.utc).strftime('%Y-%m-%dT%H:%M:%S+00:00')

    urls = [(f"{_site_url()}/", lastmod(os.path.join(BASE, 'index.html')), 'weekly', '1.0')]
    for root, dirs, files in os.walk(BASE):
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d not in ('__pycache__', 'venv', '.venv'))
        for name in sorted(files):
            if not name.endswith('.html'):
                continue
            full = os.path.join(root, name)
            rel = os.path.relpath(full, BASE).replace(os.sep, '/')
            if rel == 'index.html':
                continue
            # HIRE_TALENT_RESULTS_v1: search results are not a page of their own (noindex);
            # the start page /hire-talent is listed instead, as on Staff Financial.
            if rel == 'hire-talent-results.html':
                continue
            # HIRE_TALENT_PAGE_v1: the file is hire-talent.html; the public URL is /hire-talent.
            if rel == 'hire-talent.html':
                loc = 'hire-talent'
            # HIRING_CLUB_CHECK_v1: the file is hiring-club.html; the public URL is /hiring-club.
            elif rel == 'hiring-club.html':
                loc = 'hiring-club'
            # SALARY_GUIDE_2027_v1: the file is salary-guide.html; the public URL is /salary-guide.
            elif rel == 'salary-guide.html':
                loc = 'salary-guide'
            else:
                loc = rel[:-len('index.html')] if name == 'index.html' else rel
            urls.append((f"{_site_url()}/{loc}", lastmod(full), 'monthly', '0.8'))
    body = ''.join(f'  <url><loc>{u}</loc><lastmod>{m}</lastmod><changefreq>{c}</changefreq><priority>{p}</priority></url>\n'
                   for u, m, c, p in urls)
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + '</urlset>\n')
    return Response(xml, mimetype="application/xml")


# HIRE_TALENT_PAGE_v1: past titles and education live on the résumé page, which
# the browser cannot read (the share URL does not send CORS). This route
# returns only the safe card fields. Names, employers, schools, and pay stay here.
_EDU_LEVELS = (
    ('jd', re.compile(r'\bj\.?\s*d\.?(?!\w)|juris doctor', re.I)),
    ('doctor', re.compile(r'\bph\.?\s*d\.?(?!\w)|\bdoctorate\b|\bdoctor of\b', re.I)),
    ('mba', re.compile(r'\bm\.?\s*b\.?\s*a\.?(?!\w)|master of business', re.I)),
    ('master', re.compile(r"\bmasters?\b|\bm\.?\s*s\.?(?!\w)", re.I)),
    ('bachelor', re.compile(r"\bbachelors?\b|\bb\.?\s*[as]\.?(?!\w)", re.I)),
    ('assoc', re.compile(r'\bassociates?\b', re.I)),
    ('hs', re.compile(r'\bhigh school\b|\bged\b', re.I)),
)
_EDU_LABELS = {
    'jd': 'JD',
    'doctor': 'Doctorate',
    'mba': 'MBA',
    'master': 'Masters',
    'bachelor': 'Bachelors',
    'assoc': 'Associates',
    'hs': 'High school',
}
_CARD_CACHE = {}
_CARD_LOCK = threading.Lock()


class _ResumeRedirect(HTTPRedirectHandler):
    """Follow résumé links only while they stay on the recruiting host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        host = (urlparse(newurl).hostname or '').lower()
        if host != '100xrecruiting.com':
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_RESUME_OPENER = build_opener(_ResumeRedirect)


def _education_bits(education) -> list:
    bits = []
    if isinstance(education, str):
        bits.append(education)
    elif isinstance(education, list):
        for item in education:
            if isinstance(item, str):
                bits.append(item)
            elif isinstance(item, dict):
                degrees = item.get('degrees') or item.get('degree') or []
                if isinstance(degrees, str):
                    degrees = [degrees]
                bits.extend(str(d) for d in degrees if d)
                for key in ('degree_name',):
                    if item.get(key):
                        bits.append(str(item[key]))
    return [b.strip() for b in bits if str(b).strip()]


def _best_education(education) -> tuple:
    blob = ' '.join(_education_bits(education))
    if not blob:
        return '', ''
    for key, pattern in _EDU_LEVELS:
        if pattern.search(blob):
            return _EDU_LABELS[key], key
    return '', ''


def _past_titles(data: dict) -> list:
    found = []
    seen = set()

    def add(title):
        text = re.sub(r'\s+', ' ', str(title or '')).strip()
        key = text.lower()
        if not text or len(text) > 80 or '@' in text or key in seen:
            return
        if not any(ch.isupper() for ch in text):
            text = re.sub(r'\b[a-z]', lambda m: m.group(0).upper(), text)
        seen.add(key)
        found.append(text)

    for job in data.get('work_history') or []:
        if isinstance(job, dict):
            add(job.get('title'))
    if len(found) < 2:
        for job in data.get('experience') or []:
            if isinstance(job, dict):
                add(job.get('title_name') or job.get('title'))
    return found[:4]


def _parse_seeker_extras(html: str) -> dict:
    marker = 'const SEEKER_EXTRAS = '
    start = html.find(marker)
    if start < 0:
        return {}
    try:
        data, _ = json.JSONDecoder().raw_decode(html[start + len(marker):].lstrip())
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def _card_from_html(html: str) -> dict:
    data = _parse_seeker_extras(html or '')
    label, key = _best_education(data.get('education'))
    return {'past_titles': _past_titles(data), 'education': label, 'education_key': key}


def _fetch_resume_html(cid: int) -> str:
    url = f'https://100xrecruiting.com/api/public/candidates/{cid}/resume'
    # Accept: text/html is refused by the résumé host. A short user agent is allowed.
    req = Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with _RESUME_OPENER.open(req, timeout=8) as resp:
        host = (urlparse(resp.geturl()).hostname or '').lower()
        if host != '100xrecruiting.com':
            raise URLError('resume host')
        return resp.read(500_000).decode('utf-8', 'replace')


def _load_card(cid: int) -> dict:
    with _CARD_LOCK:
        cached = _CARD_CACHE.get(cid)
    if cached is not None:
        return {'id': cid, **cached}
    try:
        parsed = _card_from_html(_fetch_resume_html(cid))
    except (HTTPError, URLError, TimeoutError, OSError, ValueError):
        parsed = {'past_titles': [], 'education': '', 'education_key': ''}
    else:
        with _CARD_LOCK:
            if len(_CARD_CACHE) > 300:
                _CARD_CACHE.clear()
            _CARD_CACHE[cid] = parsed
    return {'id': cid, **parsed}


def _redirect_keeping_query(target: str, code: int = 301):
    qs = request.query_string.decode('utf-8', 'replace')
    if qs:
        target += '?' + qs
    return redirect(target, code=code)


@app.before_request
def _redirect_legacy_hosts():
    """301 northpointsg.com onto the canonical host, path and query intact."""
    if _request_hostname() not in _LEGACY_REDIRECT_HOSTS:
        return None
    return _redirect_keeping_query(CANONICAL + request.path, code=301)


@app.route('/hire-talent')
def hire_talent():
    # HIRE_TALENT_RESULTS_v1: a search opens its own results page now. Old links
    # that carry ?title= (the start page used to show results itself) go there.
    if (request.args.get('title') or '').strip():
        return _redirect_keeping_query('/hire-talent/results', code=302)
    return _serve_text('hire-talent.html', 'text/html')


@app.route('/hire-talent/')
@app.route('/hire-talent.html')
def hire_talent_alias():
    return _redirect_keeping_query('/hire-talent')


# HIRING_CLUB_CHECK_v1 (Gus 12-03): Hiring Club pricing (members 20%, everyone else 25%) with a salary
# slider and the 3-minute hiring check. The check's answers go to 100X's /api/public/inquiry.
@app.route('/hiring-club')
def hiring_club():
    return _serve_text('hiring-club.html', 'text/html')


@app.route('/hiring-club/')
@app.route('/hiring-club.html')
def hiring_club_alias():
    return _redirect_keeping_query('/hiring-club')


# SALARY_GUIDE_2027_v1: the 2027 salary guides (pick a guide, see the typical asks, get the PDF).
# The file is salary-guide.html; the public URL is /salary-guide. The form posts to 100X's
# /api/public/salary-guide with brand wf and the "Verify you are human" box (data-human-check).
@app.route('/salary-guide')
def salary_guide():
    return _serve_text('salary-guide.html', 'text/html')


@app.route('/salary-guide/')
@app.route('/salary-guide.html')
def salary_guide_alias():
    return _redirect_keeping_query('/salary-guide')


# HIRE_TALENT_RESULTS_v1: the results page, same as Staff Financial's
# hire-talent/results but searching sales, marketing and HR titles (field=exec).
@app.route('/hire-talent/results')
def hire_talent_results():
    return _serve_text('hire-talent-results.html', 'text/html')


@app.route('/hire-talent/results/')
@app.route('/hire-talent-results.html')
def hire_talent_results_alias():
    return _redirect_keeping_query('/hire-talent/results')


@app.route('/api/hire-talent/cards')
def hire_talent_cards():
    """Past titles and education for up to nine candidates. Nothing else.

    HIRE_TALENT_RESULTS_v1: no page calls this now. The public search returns
    past_titles and education_level on each card, and the results page reads
    those. Kept for copies of the old hire-talent.js still cached in browsers.
    """
    ids = []
    for part in (request.args.get('ids') or '').split(','):
        part = part.strip()
        if part.isdigit() and len(part) <= 12:
            ids.append(int(part))
        if len(ids) >= 9:
            break
    if not ids:
        return jsonify({'ok': True, 'cards': []})
    with ThreadPoolExecutor(max_workers=min(6, len(ids))) as pool:
        cards = list(pool.map(_load_card, ids))
    return jsonify({'ok': True, 'cards': cards})


@app.route('/<path:filename>')
def static_files(filename):
    # FOLDER_INDEX_v1: /executive-search/ serves executive-search/index.html,
    # and /executive-search (no slash) redirects to it.
    if filename.endswith('/'):
        filename += 'index.html'
    elif os.path.isfile(os.path.join(BASE, filename, 'index.html')):
        return redirect('/' + filename + '/', code=301)
    parts = filename.replace('\\', '/').split('/')
    if any(p.startswith('.') for p in parts):
        abort(404)
    ext = os.path.splitext(filename)[1].lower()
    if ext not in _PUBLIC_EXT:
        abort(404)
    # HTML is rewritten on the way out (the GA4 tag). A conditional 304
    # would resend the file on disk and the tag would never arrive.
    if ext == ".html":
        return send_from_directory(BASE, filename, conditional=False)
    return send_from_directory(BASE, filename)


def _inject_ga4(html: str) -> str:
    """Insert the standard gtag.js snippet immediately after <head>."""
    if GA_MEASUREMENT_ID in html:
        return html
    match = _HEAD_OPEN.search(html)
    if not match:
        return html
    return html[:match.end()] + "\n" + _GA_SNIPPET + html[match.end():]


@app.after_request
def _add_ga4_tag(response):
    """Add the GA4 tag to every HTML page. Non-HTML responses are left alone."""
    if response.status_code != 200 or response.mimetype != "text/html":
        return response
    if response.direct_passthrough:
        response.direct_passthrough = False
    html = response.get_data(as_text=True)
    updated = _inject_ga4(html)
    if updated == html:
        return response
    response.set_data(updated)
    # The file ETag described the bytes on disk. The body now includes
    # the tag, so replace it.
    response.add_etag(overwrite=True)
    return response


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
