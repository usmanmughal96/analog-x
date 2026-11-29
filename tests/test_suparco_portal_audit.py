import unittest
from scripts.audit_suparco_portals import PortalParser, clean_url, is_candidate


class SuparcoPortalAuditTests(unittest.TestCase):
    def test_collects_links_scripts_frames_and_form_actions(self):
        p = PortalParser()
        p.feed('<html><head><title>Portal</title><script src="/app.js"></script></head>'
               '<body><a href="/rest/services/a/FeatureServer/0/query">layer</a>'
               '<iframe src="/map"></iframe><form action="/export"></form></body></html>')
        self.assertEqual("".join(p.title_parts), "Portal")
        self.assertIn("/app.js", p.scripts)
        self.assertIn("/map", p.frames)
        self.assertIn("/export", p.forms)
        self.assertTrue(any("FeatureServer" in x for x in p.links))

    def test_reads_inline_script_urls(self):
        p = PortalParser()
        p.feed('<script>const endpoint="/arcgis/rest/services/x/MapServer";</script>')
        self.assertTrue(any(is_candidate(u) for block in p.inline_scripts for u in ["/arcgis/rest/services/x/MapServer"]))

    def test_candidate_filter_detects_common_geo_services_and_files(self):
        values = [
            "https://example.test/arcgis/rest/services/x/FeatureServer",
            "https://example.test/geoserver/wms",
            "https://example.test/exports/sites.geojson",
            "https://example.test/files/data.csv",
        ]
        self.assertTrue(all(is_candidate(x) for x in values))
        self.assertFalse(is_candidate("https://example.test/about/team"))

    def test_resolves_relative_url_and_drops_query_fragment(self):
        self.assertEqual(clean_url("../layers/data.geojson?token=secret#map", "https://portal.test/app/index.html"),
                         "https://portal.test/layers/data.geojson")


if __name__ == "__main__":
    unittest.main()
