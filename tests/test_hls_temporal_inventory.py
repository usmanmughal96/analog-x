import io
import json
import tempfile
import unittest
from unittest.mock import patch
import urllib.error
from pathlib import Path
from scripts.discover_hls_temporal_inventory import API, COLLECTIONS, CMRClient, build_seasonal_candidate_set, search_site, site_bbox, summarize_seasonal_candidate_overlap, update_registry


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
        self.assertEqual(scene["collection"], "HLSS30_2.0")
        self.assertEqual(scene["tile_id"], "T41RMN")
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

    def test_seasonal_candidates_keep_year_tile_collection_constant_and_assign_december_to_djf(self):
        scenes = [
            {"id":"HLS.S30.T41RMN.20251212T060000.v2.0","date":"2025-12-12","collection":"HLSS30.v2.0","cloud_cover_percent_scene_level":9.0,"asset_keys_only":["B04","Fmask"]},
            {"id":"HLS.S30.T41RMN.20260204T060000.v2.0","date":"2026-02-04","collection":"HLSS30.v2.0","cloud_cover_percent_scene_level":5.0,"asset_keys_only":["B04","Fmask"]},
            {"id":"HLS.S30.T41RMN.20260321T060000.v2.0","date":"2026-03-21","collection":"HLSS30.v2.0","cloud_cover_percent_scene_level":12.0},
            {"id":"HLS.S30.T41RMN.20260714T060000.v2.0","date":"2026-07-14","collection":"HLSS30.v2.0","cloud_cover_percent_scene_level":8.0},
            {"id":"HLS.S30.T41RMN.20261012T060000.v2.0","date":"2026-10-12","collection":"HLSS30.v2.0","cloud_cover_percent_scene_level":4.0},
            {"id":"HLS.L30.T41RMM.20260201T060000.v2.0","date":"2026-02-01","collection":"HLSL30.v2.0","cloud_cover_percent_scene_level":1.0},
        ]
        result = build_seasonal_candidate_set(scenes)
        self.assertEqual(result["status"], "four_season_low_scene_cloud_candidate_set")
        self.assertEqual(result["season_year"], 2026)
        self.assertEqual(result["tile_id"], "T41RMN")
        self.assertEqual(result["collection"], "HLSS30.v2.0")
        self.assertEqual(result["candidate_frame_count"], 4)
        self.assertEqual(result["low_scene_cloud_frame_count"], 4)
        self.assertEqual([row["season"] for row in result["seasons"]], ["DJF", "MAM", "JJA", "SON"])
        # December 2025 and January/February 2026 belong to DJF season-year 2026.
        self.assertEqual(result["seasons"][0]["date"], "2026-02-04")
        self.assertEqual(result["seasons"][0]["tile_id"], "T41RMN")

    def test_recent_complete_season_year_wins_cloud_tie_break(self):
        scenes = []
        for year, cloud in ((2025, 0.0), (2026, 8.0)):
            date_by_season = {
                "DJF": f"{year-1}-12-15",
                "MAM": f"{year}-04-15",
                "JJA": f"{year}-07-15",
                "SON": f"{year}-10-15",
            }
            for season, date_text in date_by_season.items():
                scenes.append({
                    "id": f"HLS.S30.T41RMN.{year}{season}.v2.0",
                    "date": date_text,
                    "collection": "HLSS30_2.0",
                    "tile_id": "T41RMN",
                    "cloud_cover_percent_scene_level": cloud,
                })
        result = build_seasonal_candidate_set(scenes)
        self.assertEqual(result["season_year"], 2026)
        self.assertEqual(result["candidate_frame_count"], 4)
        self.assertEqual(result["low_scene_cloud_frame_count"], 4)

    def test_high_cloud_season_is_retained_but_not_counted_as_low_cloud(self):
        scenes = [
            {"id":"HLS.S30.T41RMN.20260110T060000.v2.0","date":"2026-01-10","collection":"HLSS30.v2.0","cloud_cover_percent_scene_level":69.0},
            {"id":"HLS.S30.T41RMN.20260410T060000.v2.0","date":"2026-04-10","collection":"HLSS30.v2.0","cloud_cover_percent_scene_level":12.0},
            {"id":"HLS.S30.T41RMN.20260710T060000.v2.0","date":"2026-07-10","collection":"HLSS30.v2.0","cloud_cover_percent_scene_level":8.0},
            {"id":"HLS.S30.T41RMN.20261010T060000.v2.0","date":"2026-10-10","collection":"HLSS30.v2.0","cloud_cover_percent_scene_level":4.0},
        ]
        result = build_seasonal_candidate_set(scenes)
        self.assertEqual(result["candidate_frame_count"], 4)
        self.assertEqual(result["low_scene_cloud_frame_count"], 3)
        self.assertEqual(result["status"], "partial_or_cloud_limited_candidate_set")
        self.assertFalse(result["seasons"][0]["scene_level_cloud_below_threshold"])

    def test_seasonal_candidate_overlap_deduplicates_shared_granules(self):
        site_results = {
            "koh": {"seasonal_candidate_set": {"seasons": [
                {"scene_id": "scene-a"}, {"scene_id": "scene-b"}
            ]}},
            "hamun": {"seasonal_candidate_set": {"seasons": [
                {"scene_id": "scene-a"}, {"scene_id": "scene-c"}
            ]}},
            "hispar": {"seasonal_candidate_set": {"seasons": [
                {"scene_id": "scene-d"}
            ]}},
        }
        result = summarize_seasonal_candidate_overlap(site_results)
        self.assertEqual(result["candidate_frame_slots"], 5)
        self.assertEqual(result["unique_scene_ids"], 4)
        self.assertEqual(result["duplicate_site_slots"], 1)
        self.assertEqual(result["site_pairs_with_shared_scenes"], 1)
        self.assertEqual(
            result["shared_scene_ids_by_site_pair"]["hamun__koh"]["shared_scene_ids"],
            ["scene-a"],
        )

    def test_registry_adds_metadata_only_source(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"registry.json"
            path.write_text(json.dumps({"sources":[]}),encoding="utf-8")
            update_registry(path,"2026-12-25T00:00:00Z",1,{"candidate_frame_slots":16,"unique_scene_ids":16,"duplicate_site_slots":0,"site_pairs_with_shared_scenes":0})
            registry=json.loads(path.read_text(encoding="utf-8"))
            source=registry["sources"][0]
            self.assertEqual(source["id"],"nasa_hls_v2_temporal_inventory")
            self.assertEqual(source["state"],"metadata_only")
            self.assertEqual(source["scene_count"],1)


if __name__ == "__main__":
    unittest.main()
