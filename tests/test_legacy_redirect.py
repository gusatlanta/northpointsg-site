"""northpointsg.com 301s onto the canonical host; other hosts still serve."""

import unittest

import app as site

_CANONICAL = "https://www.northpointsearchgroup.com"
_LEGACY_HOSTS = (
    "northpointsg.com",
    "www.northpointsg.com",
    "NORTHPOINTSG.COM",
    "WWW.NorthPointSG.com:443",
)
_SERVE_HOSTS = (
    "www.northpointsearchgroup.com",
    "northpointsearchgroup.com",
    "northpointsg-site.onrender.com",
    "localhost",
    "127.0.0.1",
)


class LegacyDomainRedirectTest(unittest.TestCase):
    def setUp(self):
        self.client = site.app.test_client()

    def _get(self, path, host):
        response = self.client.get(path, headers={"Host": host})
        self.addCleanup(response.close)
        return response

    def assertMoved(self, path, host, expected):
        response = self._get(path, host)
        self.assertEqual(response.status_code, 301, f"{host}{path}")
        self.assertEqual(response.headers["Location"], expected, f"{host}{path}")
        return response

    def test_legacy_homepages_redirect_to_the_canonical_host(self):
        for host in ("northpointsg.com", "www.northpointsg.com"):
            with self.subTest(host=host):
                self.assertMoved("/", host, _CANONICAL + "/")

    def test_inner_pages_keep_path_and_query_string(self):
        path = "/recruiters/remote.html?x=1"
        expected = _CANONICAL + path
        for host in _LEGACY_HOSTS:
            with self.subTest(host=host):
                self.assertMoved(path, host, expected)

    def test_sitemap_and_robots_redirect_on_the_legacy_www_host(self):
        for path in ("/sitemap.xml", "/robots.txt"):
            with self.subTest(path=path):
                self.assertMoved(path, "www.northpointsg.com", _CANONICAL + path)

    def test_canonical_and_render_hosts_still_serve_the_site(self):
        for host in ("www.northpointsearchgroup.com", "northpointsg-site.onrender.com"):
            with self.subTest(host=host):
                home = self._get("/", host)
                self.assertEqual(home.status_code, 200, host)
                self.assertEqual(home.mimetype, "text/html", host)
                sitemap = self._get("/sitemap.xml", host)
                self.assertEqual(sitemap.status_code, 200, host)
                robots = self._get("/robots.txt", host)
                self.assertEqual(robots.status_code, 200, host)

    def test_hosts_that_must_not_redirect_still_return_200(self):
        for host in _SERVE_HOSTS:
            with self.subTest(host=host):
                response = self._get("/", host)
                self.assertEqual(response.status_code, 200, host)


if __name__ == "__main__":
    unittest.main()
