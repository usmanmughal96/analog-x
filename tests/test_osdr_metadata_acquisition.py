import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.fetch_osdr_metadata import (
    AcquisitionError,
    accession_number,
    count_file_records,
    extract_metadata_embedded_file_references,
    fetch_study,
)


class FakeResponse:
    def __init__(self, payload, status=200):
        self.payload = payload
        self.status_code = status
        self.content = json.dumps(payload, sort_keys=True).encode()

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.urls = []

    def get(self, url, **kwargs):
        self.urls.append(url)
        if not self.responses:
            raise AssertionError("Unexpected extra HTTP request")
        return self.responses.pop(0)


class OSDRMetadataAcquisitionTests(unittest.TestCase):
    def test_accession_parser_is_strict(self):
        self.assertEqual(accession_number("OSD-750"), "750")
        self.assertEqual(accession_number("osd-1003"), "1003")
        with self.assertRaises(ValueError):
            accession_number("OSD-750/../other")

    def test_file_record_count_finds_file_arrays_in_nested_api_response(self):
        payload = {
            "hits": 30,
            "study": {
                "files": [
                    {"fileName": "sample_table.csv"},
                    {"fileName": "assay_table.csv"},
                ]
            },
        }
        self.assertEqual(count_file_records(payload), 2)

    def test_file_record_count_finds_top_level_api_array(self):
        payload = [
            {"fileName": "sample_table.csv", "fileSize": 1024},
            {"fileName": "assay_table.csv", "fileSize": 2048},
            {"fileName": "metadata.json", "fileSize": 512},
        ]
        self.assertEqual(count_file_records(payload), 3)

    def test_fetches_metadata_and_follows_full_25_item_page(self):
        files_25 = [{"fileName": f"file-{i}.csv", "fileSize": i + 1} for i in range(25)]
        files_3 = [{"fileName": f"file-{i}.csv", "fileSize": i + 1} for i in range(3)]
        session = FakeSession([
            FakeResponse({"hits": 1, "study": {"OSD-750": {"title": "potato"}}}),
            FakeResponse(files_25),
            FakeResponse(files_3),
        ])
        with tempfile.TemporaryDirectory() as tmp:
            from scripts import fetch_osdr_metadata as module
            with patch.object(module, "OUTPUT_DIR", Path(tmp)):
                result = fetch_study(
                    {"id": "OSD-750", "official_url": "https://osdr.nasa.gov/bio/repo/data/studies/OSD-750"},
                    session,
                    "2026-12-16T00:00:00+00:00",
                )
                snapshot = json.loads((Path(tmp) / "OSD-750.json").read_text())
        self.assertEqual(result["file_pages"], 2)
        self.assertEqual(result["file_records"], 28)
        self.assertEqual(snapshot["files"]["pages_fetched"], 2)
        self.assertIn("/files/750/?page=1&size=25", session.urls[-1])
        self.assertTrue(snapshot["metadata"]["response_sha256"])
        self.assertTrue(all(page["response_sha256"] for page in snapshot["files"]["pages"]))

    def test_extracts_embedded_assay_data_file_references_and_placeholders(self):
        payload = {
            "study": {
                "OSD-750": {
                    "studies": [
                        {
                            "assays": [
                                {
                                    "filename": "assay-a.txt",
                                    "dataFiles": [
                                        {"name": "alpha.csv", "type": "Processed Data File"},
                                        {"name": "alpha.csv", "type": "Processed Data File"},
                                        {"name": "Not Available", "type": "Raw Data File"},
                                    ],
                                }
                            ]
                        }
                    ]
                }
            }
        }
        result = extract_metadata_embedded_file_references(payload)
        self.assertEqual(result["reference_record_count"], 3)
        self.assertEqual(result["named_reference_record_count"], 2)
        self.assertEqual(result["unique_named_reference_labels"], 1)
        self.assertEqual(result["not_available_placeholder_count"], 1)
        self.assertEqual(result["references_by_type"]["Processed Data File"], 2)

    def test_metadata_embedded_file_references_survive_empty_legacy_file_endpoint(self):
        metadata = {
            "hits": 1,
            "study": {
                "OSD-750": {
                    "studies": [
                        {
                            "assays": [
                                {
                                    "filename": "assay-a.txt",
                                    "dataFiles": [
                                        {"name": "alpha.csv", "type": "Processed Data File"},
                                        {"name": "Not Available", "type": "Raw Data File"},
                                    ],
                                }
                            ]
                        }
                    ]
                }
            },
        }
        files = {
            "hits": 0,
            "input": "750",
            "page_number": 0,
            "page_size": 25,
            "page_total": 1,
            "studies": {},
            "success": True,
            "total_hits": 1,
            "valid_input": ["750"],
        }
        session = FakeSession([FakeResponse(metadata), FakeResponse(files)])
        with tempfile.TemporaryDirectory() as tmp:
            from scripts import fetch_osdr_metadata as module
            with patch.object(module, "OUTPUT_DIR", Path(tmp)):
                result = fetch_study({"id": "OSD-750"}, session, "2026-12-16T00:00:00+00:00")
                snapshot = json.loads((Path(tmp) / "OSD-750.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "metadata_captured_file_endpoint_empty")
        self.assertEqual(result["file_records"], 0)
        self.assertEqual(result["metadata_embedded_file_reference_records"], 2)
        self.assertEqual(result["named_metadata_file_reference_records"], 1)
        self.assertEqual(snapshot["files"]["inventory_status"], "metadata_embedded_file_references_present_but_file_api_endpoint_empty")
        self.assertEqual(snapshot["metadata"]["embedded_file_references"]["not_available_placeholder_count"], 1)

    def test_unclassified_file_api_response_is_saved_without_inventory_promotion(self):
        payload = {"result": {"records": [], "total": 0}, "message": "no file rows"}
        session = FakeSession([
            FakeResponse({"hits": 1, "study": {"OSD-750": {"title": "potato"}}}),
            FakeResponse(payload),
        ])
        with tempfile.TemporaryDirectory() as tmp:
            from scripts import fetch_osdr_metadata as module
            with patch.object(module, "OUTPUT_DIR", Path(tmp)):
                result = fetch_study({"id": "OSD-750"}, session, "2026-12-16T00:00:00+00:00")
                snapshot = json.loads((Path(tmp) / "OSD-750.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "file_api_response_captured_inventory_unclassified")
        self.assertEqual(result["file_records"], 0)
        self.assertEqual(snapshot["files"]["inventory_status"], "file_api_json_captured_but_record_schema_unclassified")
        self.assertEqual(snapshot["files"]["pages"][0]["payload"], payload)
        self.assertTrue(snapshot["files"]["pages"][0]["response_sha256"])


if __name__ == "__main__":
    unittest.main()
