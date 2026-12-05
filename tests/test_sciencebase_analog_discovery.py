import unittest

from scripts.discover_sciencebase_terrestrial_analog_data import (
    build_inventory,
    extract_items,
    query_sciencebase,
    summarize_item,
    _strings,
    _is_service_link,
    enrich_inventory_items,
    fetch_item_detail,
)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, payloads):
        self.payloads = list(payloads)
        self.calls = []

    def get(self, url, *, params, timeout):
        self.calls.append({"url": url, "params": params, "timeout": timeout})
        if not self.payloads:
            raise AssertionError("Unexpected extra ScienceBase request")
        return FakeResponse(self.payloads.pop(0))


class ScienceBaseDiscoveryTests(unittest.TestCase):
    def sample_item(self, item_id="abc-123"):
        return {
            "id": item_id,
            "title": "Mars analog field research dataset",
            "summary": "A bounded test item.",
            "link": {"url": "https://www.sciencebase.gov/catalog/item/abc-123"},
            "parentId": "parent-1",
            "systemTypes": ["Mars", "Earth"],
            "browseCategories": ["Planetary Analog"],
            "browseTypes": ["Field Study"],
            "tags": ["Mars", "salts"],
            "dates": [{"type": "Publication", "dateString": "2022"}],
            "spatial": {"representationalPoint": {"latitude": 38.0, "longitude": -109.0}},
            "extents": [{"type": "Bounding Box", "west": -110, "east": -108}],
            "rights": "Public metadata; file reuse terms to be checked.",
            "citation": "Example author (2022).",
            "contacts": [
                {"type": "Originator", "organization": "USGS", "name": "Researcher", "email": "x@example.org"}
            ],
            "files": [
                {"name": "field_data.csv", "title": "Station data", "contentType": "text/csv", "size": 1024, "url": "https://example.org/file.csv"},
                {"name": "footprint.zip", "contentType": "application/zip", "size": 2048},
            ],
            "distributionLinks": [
                {"title": "WFS", "uri": "https://example.org/wfs", "type": "wfs", "typeLabel": "OGC WFS service"}
            ],
        }

    def test_extract_items_accepts_items_or_results_and_rejects_malformed_payload(self):
        self.assertEqual(extract_items({"items": [{"id": "a"}]}), [{"id": "a"}])
        self.assertEqual(extract_items({"results": [{"id": "b"}]}), [{"id": "b"}])
        with self.assertRaisesRegex(ValueError, "omitted its items"):
            extract_items({})
        with self.assertRaisesRegex(ValueError, "non-object"):
            extract_items({"items": ["not-an-object"]})

    def test_summary_preserves_metadata_without_inventing_field_truth(self):
        item = summarize_item(self.sample_item(), "planetary analog Atacama")
        self.assertEqual(item["item_id"], "abc-123")
        self.assertEqual(item["query_terms"], ["planetary analog Atacama"])
        self.assertEqual(item["file_count"], 2)
        self.assertEqual(item["files"][0]["name"], "field_data.csv")
        self.assertEqual(item["distribution_links"][0]["type"], "wfs")
        self.assertEqual(item["spatial"]["representationalPoint"]["latitude"], 38.0)
        self.assertTrue(item["metadata_only"])
        self.assertFalse(item["source_dataset_downloaded"])
        self.assertFalse(item["field_footprint_verified"])
        self.assertIsNone(item["benchmark_label"])
        with self.assertRaisesRegex(ValueError, "no stable item ID"):
            summarize_item({"title": "No ID"}, "test")

    def test_bounded_search_uses_page_limit_and_deduplicates_ids(self):
        first = {
            "total": 30,
            "items": [self.sample_item("one"), self.sample_item("two")],
        }
        session = FakeSession([first])
        result = query_sciencebase(session, "Atacama", page_size=20, max_pages=2)
        self.assertEqual(result["records_observed"], 2)
        self.assertEqual(result["reported_total"], 30)
        self.assertTrue(result["truncated_by_bound"])
        self.assertEqual(len(session.calls), 1)
        self.assertEqual(session.calls[0]["params"]["offset"], 0)
        self.assertEqual(session.calls[0]["params"]["max"], 20)
        self.assertEqual(session.calls[0]["params"]["loadInstances"], "true")
        self.assertEqual(session.calls[0]["timeout"], (15, 60))

        full_first_page = {"total": 50, "items": [self.sample_item(f"id-{i}") for i in range(20)]}
        second_page = {"total": 50, "items": [self.sample_item("id-0"), self.sample_item("id-20")]}
        session = FakeSession([full_first_page, second_page])
        result = query_sciencebase(session, "Death Valley", page_size=20, max_pages=2)
        self.assertEqual(result["records_observed"], 21)
        self.assertTrue(result["truncated_by_bound"])
        self.assertEqual([call["params"]["offset"] for call in session.calls], [0, 20])
        self.assertEqual(result["items"][0]["query_terms"], ["Death Valley"])

    def test_invalid_page_limits_are_rejected_before_network_access(self):
        session = FakeSession([])
        for size in (4, 6, 1001):
            with self.subTest(page_size=size):
                with self.assertRaisesRegex(ValueError, "increment of 5"):
                    query_sciencebase(session, "test", page_size=size)
        for pages in (0, 11):
            with self.subTest(max_pages=pages):
                with self.assertRaisesRegex(ValueError, "between 1 and 10"):
                    query_sciencebase(session, "test", max_pages=pages)
        self.assertEqual(session.calls, [])

    def test_item_detail_fetch_requests_full_metadata_and_validates_id(self):
        payload = {
            "id": "abc-123",
            "title": "Detailed analog dataset",
            "files": [{
                "name": "field.csv",
                "title": "Field records",
                "contentType": "text/csv",
                "size": 1234,
                "url": "https://example.org/field.csv",
            }],
            "spatial": {"representationalPoint": {"latitude": 35.0, "longitude": -111.0}},
            "distributionLinks": [{
                "title": "WFS",
                "uri": "https://example.org/wfs",
                "type": "WFS",
                "typeLabel": "OGC Web Feature Service",
            }],
        }
        session = FakeSession([payload])
        result = fetch_item_detail(session, "abc-123")
        self.assertEqual(result["id"], "abc-123")
        self.assertEqual(session.calls[0]["url"], "https://www.sciencebase.gov/catalog/item/abc-123")
        self.assertEqual(session.calls[0]["params"]["loadInstances"], "true")
        self.assertEqual(len(result["files"]), 1)
        bad_session = FakeSession([dict(payload, id="other")])
        with self.assertRaisesRegex(ValueError, "ID mismatch"):
            fetch_item_detail(bad_session, "abc-123")

    def test_item_detail_enrichment_recovers_file_spatial_and_service_metadata(self):
        search_item = self.sample_item("paad-item")
        search_item["files"] = []
        search_item["distributionLinks"] = []
        search_item["spatial"] = None
        search_item["extents"] = None
        inventory = build_inventory([{
            "query": "PAAD",
            "items": [summarize_item(search_item, "PAAD")],
        }])
        full = {
            "id": "paad-item",
            "title": "PAAD: The Planetary Aeolian Analog Database",
            "summary": "45 terrestrial dune field analogs.",
            "files": [{
                "name": "paad.csv",
                "title": "PAAD table",
                "contentType": "text/csv",
                "size": 4567,
                "url": "https://example.org/paad.csv",
            }],
            "spatial": {"representationalPoint": {"latitude": 38.0, "longitude": -109.0}},
            "distributionLinks": [{
                "title": "PAAD WFS",
                "uri": "https://example.org/paad/wfs",
                "type": "WFS",
                "typeLabel": "OGC WFS",
            }],
        }
        session = FakeSession([full])
        enriched = enrich_inventory_items(session, inventory, max_detail_items=1)
        item = enriched["items"][0]
        self.assertEqual(item["item_detail_status"], "retrieved")
        self.assertEqual(item["file_count"], 1)
        self.assertEqual(item["files"][0]["name"], "paad.csv")
        self.assertIsNotNone(item["spatial"])
        self.assertEqual(item["distribution_links"][0]["type"], "WFS")
        self.assertFalse(item["source_dataset_downloaded"])
        self.assertFalse(item["field_footprint_verified"])
        self.assertIsNone(item["benchmark_label"])
        self.assertEqual(enriched["summary"]["items_with_files"], 1)
        self.assertEqual(enriched["summary"]["items_with_spatial_metadata"], 1)
        self.assertEqual(enriched["summary"]["items_with_distribution_services"], 1)
        self.assertEqual(enriched["summary"]["items_with_detail_retrieved"], 1)
        self.assertEqual(enriched["summary"]["downloaded_source_datasets"], 0)

    def test_existing_and_new_usgs_aeolian_releases_are_prioritized_for_detail(self):
        releases = [
            ("64d418c3d34ef477cf3ced10", "PAAD: The Planetary Aeolian Analog Database"),
            ("638f657dd34ed907bf7cb46f", "Aeolian mass flux data for the Colorado Plateau"),
            ("634d6e85d34e47431c14d371", "Threshold friction velocities for aeolian transport of river-sourced sand, with related moisture content, grain size, topographic, and wind data from Lees Ferry, Arizona"),
            ("658efe37d34e3265ab14d2c1", "Aerial imagery analysis and topographic change detection (digital surface models), field observations and topographic change (terrestrial lidar surveys), and 4-minute wind speed record data for an aeolian dune field near Lees Ferry, AZ"),
            ("6061e55ad34ec5fa65f12e77", "Supporting data for Aeolian sediments in paleowetland deposits of the Las Vegas Formation"),
            ("6a8de9511ba49bbf954e505e", "Environmental data at source-bordering aeolian dunefields in the Grand Canyon Dune Atlas"),
            ("6924db3fd4be022d9b2fdf26", "Imagery, topography, and landscape change derived from data collected between 1984 and 2021 for Colorado River-sourced aeolian dunefields within Grand Canyon National Park, Arizona"),
        ]
        items = [
            summarize_item({"id": item_id, "title": title, "summary": "CC0 USGS source release."}, "Aeolian")
            for item_id, title in releases
        ]
        ordinary = summarize_item({
            "id": "ordinary-dune",
            "title": "Generic aeolian dune metadata",
            "summary": "A general dune dataset.",
        }, "Aeolian")
        inventory = build_inventory([{"query": "Aeolian", "items": [ordinary] + list(reversed(items))}])
        payloads = [
            {"id": item_id, "title": title, "files": [{"name": "source.csv", "url": "https://example.org/source.csv"}]}
            for item_id, title in releases
        ]
        session = FakeSession(payloads)
        enriched = enrich_inventory_items(session, inventory, max_detail_items=7)
        self.assertEqual(
            [call["url"].rsplit("/", 1)[-1] for call in session.calls],
            [item_id for item_id, _ in releases],
        )
        self.assertEqual(enriched["summary"]["items_with_files"], 7)
        self.assertEqual(enriched["summary"]["items_with_detail_retrieved"], 7)
        self.assertTrue(all(item["benchmark_label"] is None for item in enriched["items"]))

    def test_item_detail_limit_is_enforced(self):
        inventory = build_inventory([{
            "query": "PAAD",
            "items": [
                summarize_item(self.sample_item("first"), "PAAD"),
                summarize_item(self.sample_item("second"), "PAAD"),
            ],
        }])
        session = FakeSession([{
            "id": "first",
            "title": "First item",
            "files": [],
        }])
        with self.assertRaisesRegex(ValueError, "max_detail_items"):
            enrich_inventory_items(session, inventory, max_detail_items=101)
        self.assertEqual(session.calls, [])

    def test_unknown_page_total_is_not_reported_as_complete(self):
        full_page = {"items": [self.sample_item(f"unknown-{i}") for i in range(20)]}
        session = FakeSession([full_page])
        result = query_sciencebase(session, "Unknown total", page_size=20, max_pages=1)
        self.assertIsNone(result["truncated_by_bound"])
        self.assertEqual(result["truncation_status"], "unknown_total_or_bound_reached")
        short_session = FakeSession([{"items": [self.sample_item("short-1")]}])
        short_result = query_sciencebase(
            short_session, "Short page no total", page_size=20, max_pages=2
        )
        self.assertIsNone(short_result["truncated_by_bound"])
        self.assertEqual(
            short_result["truncation_status"],
            "unknown_total_or_bound_reached",
        )

    def test_structured_facets_and_ogc_service_links_are_normalized(self):
        self.assertEqual(
            _strings([{"name": "Mars"}, {"label": "Field Study"}, "Atacama", None]),
            ["Mars", "Field Study", "Atacama"],
        )
        self.assertTrue(_is_service_link({"type": "WFS"}))
        self.assertTrue(_is_service_link({"typeLabel": "OGC Web Map Service", "uri": "https://example.org"}))
        self.assertFalse(_is_service_link({"type": "download", "typeLabel": "CSV file"}))

    def test_inventory_merges_items_from_queries_and_keeps_zero_labels(self):
        one = summarize_item(self.sample_item("same"), "Atacama")
        two = summarize_item(self.sample_item("same"), "Mars analog")
        two["files"] = [{"name": "additional.tif", "url": "https://example.org/additional.tif"}]
        two["file_count"] = 1
        inventory = build_inventory(
            [
                {"query": "Atacama", "items": [one], "truncated_by_bound": True},
                {"query": "Mars analog", "items": [two], "truncated_by_bound": False},
                {"query": "broken", "error": "Timeout", "items": []},
            ],
            generated_at_utc="2026-11-30T00:00:00+00:00",
        )
        self.assertEqual(inventory["summary"]["unique_metadata_items"], 1)
        self.assertEqual(inventory["summary"]["items_with_files"], 1)
        self.assertEqual(inventory["summary"]["items_with_spatial_metadata"], 1)
        self.assertEqual(inventory["summary"]["items_with_distribution_services"], 1)
        self.assertEqual(inventory["summary"]["truncated_queries"], 1)
        self.assertEqual(inventory["summary"]["truncation_unknown_queries"], 0)
        self.assertEqual(inventory["status"], "bounded_metadata_discovery_completed_with_errors")
        self.assertEqual(inventory["summary"]["downloaded_source_datasets"], 0)
        self.assertEqual(inventory["summary"]["verified_field_study_footprints"], 0)
        self.assertEqual(inventory["summary"]["benchmark_labels_created"], 0)
        merged = inventory["items"][0]
        self.assertCountEqual(merged["query_terms"], ["Atacama", "Mars analog"])
        self.assertEqual(merged["file_count"], 3)
        self.assertIsNone(merged["benchmark_label"])
        self.assertEqual(inventory["search_policy"]["queries_completed"], 2)
        self.assertEqual(inventory["search_policy"]["query_errors"], 1)
        self.assertEqual(inventory["errors"][0]["query"], "broken")


if __name__ == "__main__":
    unittest.main()
