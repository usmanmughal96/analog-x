import io
import json
import tempfile
import unittest
from unittest.mock import patch
import urllib.error
from pathlib import Path
from scripts.discover_hls_temporal_inventory import API, COLLECTIONS, CMRClient, search_site, site_bbox, update_registry


class FakeClient:
    def __init__(self, pages=None):
        self.pages = list(pages or [])
        self.calls = []
    def post_json(self, url, body):
        self.calls.append(("POST", url, body))
        if not self.pages:
            raise AssertionError("Unexpected CMR-STAC request")
        return self.pages.pop(0)
    def get_json(self, url):
        self.calls.append(("GET", url, None))
        if not self.pages:
            raise AssertionError("Unexpected CMR-STAC request")
        return self.pages.pop(0)


class HlsTemporalInventoryTests(unittest.TestCase):
    def setUp(self):
        self.site = {"name": "Example", "country": "Pakistan", "latitude": 29.1, "longitude": 62.8}
    def test_bbox_is_bounded_around_reference_point(self):
        self.assertEqual(site_bbox(self.site), [62.75, 29.05, 62.85, 29.15])
    def test_invalid_site_coordinate_fails_closed(self):
        with self.assertRaises(ValueError):
            site_bbox({"latitude": 91, "longitude": 62.0})
    def test_single_page_hls_search_summarizes_scenes(self):
        feature = {"type":"Feature","id":"HLS.S30.T41RMN.20260908T062631.v2.0","collection":"HLSS30.v2.0",
                   "properties":{"datetime":"2026-09-08T06:26:31Z","eo:cloud_cover":3.4,"platform":"Sentinel-2C","hls:tile_id":"T41RMN"},
                   "assets":{"B04":{"href":"https://example.invalid/B04.tif"},"Fmask":{"href":"https://example.invalid/Fmask.tif"}},
                   "links":[{"rel":"self","href":"https://example.invalid/item"}]}
        client=FakeClient([{"type":"FeatureCollection","features":[feature],"links":[]}])
        result=search_site("koh",self.site,client,page_limit=20,max_pages=2)
        self.assertEqual(client.calls[0][0],"POST")
        self.assertEqual(client.calls[0][1],API)
        self.assertEqual(client.calls[0][2]["collections"],list(COLLECTIONS))
        self.assertEqual(result["scene_count"],1)
        self.assertEqual(result["scenes"][0]["tile_id"],"T41RMN")
        self.assertEqual(result["scenes"][0]["asset_keys_only"],["B04","Fmask"])
        self.assertTrue(result["scenes"][0]["low_scene_cloud_flag_lt_20_percent"])
        self.assertEqual(result["scenes_by_year"],{"2026":1})
    def test_pagination_uses_next_link_and_deduplicates_ids(self):
        feature={"type":"Feature","id":"HLS.L30.T41RMN.20260908T062631.v2.0","collection":"HLSL30.v2.0",
                 "properties":{"datetime":"2026-09-08T06:26:31Z","eo:cloud_cover":15.0},
                 "assets":{"B04":{"href":"https://example.invalid/B04.tif"}},"links":[]}
        client=FakeClient([
            {"type":"FeatureCollection","features":[feature],"links":[{"rel":"next","href":"https://example.invalid/next","method":"GET"}]},
            {"type":"FeatureCollection","features":[feature],"links":[]}])
        result=search_site("koh",self.site,client,page_limit=1,max_pages=3)
        self.assertEqual([x[0] for x in client.calls],["POST","GET"])
        self.assertEqual(result["page_count"],2)
        self.assertEqual(result["scene_count"],1)
    def test_unknown_item_without_datetime_fails(self):
        client=FakeClient([{"type":"FeatureCollection","features":[{"id":"bad","properties":{}}],"links":[]}])
        with self.assertRaises(ValueError):
            search_site("koh",self.site,client)
    def test_cmr_retries_transient_502_then_succeeds(self):
        class Response:
            status = 200
            headers = {}
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, limit):
                return b'{"type":"FeatureCollection","features":[],"links":[]}'

        transient = urllib.error.HTTPError(
            "https://example.invalid/stac", 502, "Bad Gateway", {}, io.BytesIO(b"temporary")
        )
        with patch(
            "scripts.discover_hls_temporal_inventory.urllib.request.urlopen",
            side_effect=[transient, Response()],
        ) as mocked, patch("scripts.discover_hls_temporal_inventory.time.sleep") as sleep:
            page = CMRClient(timeout=2).get_json("https://example.invalid/stac")
        self.assertEqual(page["features"], [])
        self.assertEqual(mocked.call_count, 2)
        sleep.assert_called_once_with(1)

    def test_cmr_rest_fallback_normalizes_hls_granule_entries(self):
        class StacUnavailable(FakeClient):
            def post_json(self, url, body):
                raise RuntimeError("CMR-STAC HTTP 502: temporary gateway error")

        class RestClient(StacUnavailable):
            def get_json(self, url):
                self.calls.append(("GET", url, None))
                return {
                    "feed": {
                        "hits": 1,
                        "entry": [{
                            "id": "G1234567890-LPCLOUD",
                            "title": "HLS.S30.T41RMN.20260908T062631.v2.0",
                            "producer_granule_id": "HLS.S30.T41RMN.20260908T062631.v2.0",
                            "collection_concept_id": "C2021957295-LPCLOUD",
                            "time_start": "2026-09-08T06:26:31.000Z",
                            "cloud_cover": "3.4",
                            "version_id": "2.0",
                            "links": [{"rel": "GET DATA", "type": "GET DATA"}]
                        }]
                    }
                }

        client = RestClient()
        result = search_site("koh", self.site, client, page_limit=20, max_pages=2)
        self.assertEqual(result["catalogue_api"], "NASA CMR granule-search REST fallback")
        self.assertEqual(result["scene_count"], 1)
        scene = result["scenes"][0]
        self.assertEqual(scene["collection"], "HLSS30.v2.0")
        self.assertEqual(scene["tile_id"], "41RMN")
        self.assertEqual(scene["cloud_cover_percent_scene_level"], 3.4)
        self.assertIn("stac_fallback_reason", result)
        self.assertIn("entry_id%5B%5D=HLSL30_2.0", client.calls[0][1])

    def test_oversized_stac_page_uses_rest_fallback(self):
        class OversizedStac(FakeClient):
            def post_json(self, url, body):
                raise ValueError("CMR-STAC response exceeds the 20 MB safety limit")

        class RestClient(OversizedStac):
            def get_json(self, url):
                self.calls.append(("GET", url, None))
                return {"feed": {"hits": 0, "entry": []}}

        result = search_site("koh", self.site, RestClient(), page_limit=50, max_pages=2)
        self.assertEqual(result["catalogue_api"], "NASA CMR granule-search REST fallback")
        self.assertEqual(result["scene_count"], 0)
        self.assertIn("20 MB safety limit", result["stac_fallback_reason"])

    def test_registry_adds_metadata_only_source(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"registry.json"
            path.write_text(json.dumps({"sources":[]}),encoding="utf-8")
            update_registry(path,"2026-12-25T00:00:00Z",1)
            registry=json.loads(path.read_text(encoding="utf-8"))
            source=registry["sources"][0]
            self.assertEqual(source["id"],"nasa_hls_v2_temporal_inventory")
            self.assertEqual(source["state"],"metadata_only")
            self.assertEqual(source["scene_count"],1)


if __name__ == "__main__":
    unittest.main()
