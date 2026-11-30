import unittest
from unittest.mock import Mock

from scripts.discover_nili_patera_ctx_dtms import (
    COLLECTION,
    CONTEXT_BBOX,
    MOLA_AOI,
    STAC_API,
    build_report_from_queries,
    merge_query_items,
    query_collection,
)


class FakeResponse:
    def __init__(self, payload, url="https://stac.astrogeology.usgs.gov/api/search", status=200):
        self.payload = payload
        self.url = url
        self.status_code = status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append({"url": url, "params": params, "timeout": timeout})
        if not self.responses:
            raise AssertionError("Unexpected extra STAC request")
        return self.responses.pop(0)


def item(item_id, *, assets=None, bbox=None):
    return {
        "type": "Feature",
        "stac_version": "1.0.0",
        "id": item_id,
        "collection": COLLECTION,
        "bbox": bbox or [66.7, 8.6, 67.3, 9.2],
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[66.7, 8.6], [67.3, 8.6], [67.3, 9.2], [66.7, 9.2], [66.7, 8.6]]],
        },
        "properties": {"title": item_id, "gsd": 20, "datetime": "2018-01-01T00:00:00Z"},
        "assets": assets or {"dtm": {"href": f"https://example.test/{item_id}.tif", "type": "image/tiff", "roles": ["data"]}},
    }


class NiliCtxDtmDiscoveryTests(unittest.TestCase):
    def test_queries_use_exact_original_aoi_and_separate_wider_context(self):
        self.assertEqual(MOLA_AOI, [66.74385693018546, 8.646940927128272, 67.25614306981454, 9.153059072871729])
        self.assertEqual(CONTEXT_BBOX, [66.0, 8.0, 68.0, 10.0])
        self.assertNotEqual(MOLA_AOI, CONTEXT_BBOX)
        self.assertTrue(STAC_API.startswith("https://"))

    def test_query_paginates_and_preserves_dtm_assets(self):
        first = FakeResponse({
            "context": {"matched": 2},
            "features": [item("ctx-001")],
            "links": [{"rel": "next", "href": "https://stac.astrogeology.usgs.gov/api/search?token=page2"}],
        })
        second = FakeResponse({
            "context": {"matched": 2},
            "features": [item("ctx-002", assets={
                "dtm": {"href": "https://example.test/ctx-002.tif"},
                "qa_metrics": {"href": "https://example.test/ctx-002_qa.txt"},
                "mola_csv": {"href": "https://example.test/ctx-002_mola.csv"},
            })],
            "links": [],
        }, url="https://stac.astrogeology.usgs.gov/api/search?token=page2")
        session = FakeSession([first, second])
        result = query_collection(
            session, query_id="original_mola_aoi", bbox=MOLA_AOI, page_size=1
        )
        self.assertEqual(result["status"], "complete_items_returned")
        self.assertTrue(result["inventory_complete_for_query"])
        self.assertEqual(result["matched_count_reported"], 2)
        self.assertEqual(result["items_returned"], 2)
        self.assertEqual(result["pages_fetched"], 2)
        self.assertTrue(result["items"][0]["original_mola_aoi_stac_intersection"])
        self.assertIn("qa_metrics", result["items"][1]["assets"])
        self.assertEqual(session.calls[0]["params"]["collections"], COLLECTION)
        self.assertEqual(session.calls[0]["params"]["bbox"], ",".join(map(str, MOLA_AOI)))
        self.assertIsNone(session.calls[1]["params"])

    def test_pagination_refuses_untrusted_next_host(self):
        response = FakeResponse({
            "context": {"matched": 2},
            "features": [item("ctx-001")],
            "links": [{"rel": "next", "href": "https://evil.example/steal"}],
        })
        with self.assertRaisesRegex(ValueError, "outside the verified USGS STAC hosts"):
            query_collection(
                FakeSession([response]),
                query_id="wider_nili_context",
                bbox=CONTEXT_BBOX,
                page_size=1,
            )

    def test_matched_count_mismatch_marks_query_incomplete(self):
        response = FakeResponse({
            "context": {"matched": 3},
            "features": [item("ctx-001")],
            "links": [],
        })
        result = query_collection(
            FakeSession([response]),
            query_id="original_mola_aoi",
            bbox=MOLA_AOI,
        )
        self.assertFalse(result["inventory_complete_for_query"])
        self.assertEqual(result["status"], "partial_items_returned")

    def test_query_loop_detects_repeated_pagination_link(self):
        first_url = "https://stac.astrogeology.usgs.gov/api/search"
        payload = {
            "context": {"matched": 2},
            "features": [item("ctx-001")],
            "links": [{"rel": "next", "href": first_url}],
        }
        response = FakeResponse(payload, url=first_url)
        with self.assertRaisesRegex(RuntimeError, "pagination cycle"):
            query_collection(
                FakeSession([response, response]),
                query_id="original_mola_aoi",
                bbox=MOLA_AOI,
            )

    def test_merge_keeps_aoi_matches_separate_from_context_only(self):
        core = {
            "items": [
                {"id": "ctx-001", "original_mola_aoi_stac_intersection": True,
                 "discovered_by_queries": ["original_mola_aoi"], "assets": {"dtm": {"href": "a"}}}
            ]
        }
        context = {
            "items": [
                {"id": "ctx-001", "original_mola_aoi_stac_intersection": False,
                 "discovered_by_queries": ["wider_nili_context"], "assets": {"dtm": {"href": "a"}}},
                {"id": "ctx-002", "original_mola_aoi_stac_intersection": False,
                 "discovered_by_queries": ["wider_nili_context"], "assets": {}},
            ]
        }
        merged = merge_query_items(core, context)
        self.assertEqual([row["id"] for row in merged], ["ctx-001", "ctx-002"])
        self.assertTrue(merged[0]["original_mola_aoi_stac_intersection"])
        self.assertEqual(
            merged[0]["discovered_by_queries"],
            ["original_mola_aoi", "wider_nili_context"],
        )
        self.assertFalse(merged[1]["original_mola_aoi_stac_intersection"])

    def test_public_report_keeps_discovery_distinct_from_processing(self):
        core = {
            "inventory_complete_for_query": True,
            "items": [{"id": "ctx-001", "original_mola_aoi_stac_intersection": True}],
            "items_returned": 1,
            "matched_count_reported": 1,
        }
        context = {
            "inventory_complete_for_query": True,
            "items": [
                {"id": "ctx-001", "original_mola_aoi_stac_intersection": False},
                {"id": "ctx-002", "original_mola_aoi_stac_intersection": False},
            ],
            "items_returned": 2,
            "matched_count_reported": 2,
        }
        merged = merge_query_items(core, context)
        report = build_report_from_queries(core, context, merged, 1)
        self.assertEqual(report["summary"]["unique_ctx_dtm_items"], 2)
        self.assertEqual(report["summary"]["original_mola_aoi_stac_matches"], 1)
        self.assertEqual(report["summary"]["wider_context_only_items"], 1)
        self.assertTrue(report["interpretation"]["not_processed"])
        self.assertFalse(report["interpretation"]["dtm_raster_downloaded"])
        self.assertFalse(report["interpretation"]["rover_safety_assessed"])


if __name__ == "__main__":
    unittest.main()
