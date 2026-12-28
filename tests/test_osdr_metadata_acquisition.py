import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.fetch_osdr_metadata import (
    AcquisitionError,
    accession_number,
    count_file_records,
    extract_metadata_summary,
    fetch_study,
    resolve_workspace_path,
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

    def test_cli_paths_resolve_relative_to_repo_and_reject_path_escape(self):
        self.assertEqual(
            resolve_workspace_path(Path("data/biology/osdr_challenge_acquisition_report.json")),
            Path(__file__).resolve().parents[1] / "data/biology/osdr_challenge_acquisition_report.json",
        )
        root = Path(__file__).resolve().parents[1]
        inside = root / "data/biology" / "inside.json"
        self.assertEqual(resolve_workspace_path(inside), inside.resolve())
        with self.assertRaises(ValueError):
            resolve_workspace_path(Path("../outside-osdr-report.json"))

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

    def test_file_record_count_parses_official_study_files_shape(self):
        payload = {
            "hits": 1,
            "page_number": 1,
            "page_total": 1,
            "studies": {
                "OSD-750": {
                    "file_count": 2,
                    "study_files": [
                        {"file_name": "processed.csv", "file_size": 2048, "remote_url": "/download/processed.csv"},
                        {"file_name": "sample_table.txt", "file_size": 512, "remote_url": "/download/sample_table.txt"},
                    ],
                }
            },
        }
        self.assertEqual(count_file_records(payload, "OSD-750"), 2)

    def test_metadata_summary_extracts_study_assay_sample_and_publication_state(self):
        payload = {
            "hits": 1,
            "study": {
                "OSD-750": {
                    "version": 1,
                    "studies": [{
                        "title": "Potato lunar regolith study",
                        "identifier": "OSD-750",
                        "publicReleaseDate": "18-Nov-2026",
                        "submissionDate": "01-Jan-2026",
                        "assays": [{"filename": "rna_seq.txt", "dataFiles": [{"name": "raw.fastq"}, {"name": "counts.csv"}]}],
                        "materials": {"samples": [{}, {}, {}]},
                        "protocols": [{}, {}],
                        "publications": [{"status": {"annotationValue": "in preparation"}}],
                    }],
                }
            },
        }
        summary = extract_metadata_summary(payload, "OSD-750")
        self.assertEqual(summary["status"], "study_metadata_parsed")
        self.assertEqual(summary["study_entry_count"], 1)
        self.assertEqual(summary["studies"][0]["assay_count"], 1)
        self.assertEqual(summary["studies"][0]["sample_count"], 3)
        self.assertEqual(summary["studies"][0]["embedded_assay_data_file_reference_count"], 2)
        self.assertEqual(summary["studies"][0]["publication_statuses"], ["in preparation"])

    def test_fetches_metadata_and_follows_full_25_item_page(self):
        files_25 = {
            "hits": 1, "page_number": 1, "page_total": 2,
            "studies": {"OSD-750": {"file_count": 28, "study_files": [
                {"file_name": f"file-{i}.csv", "file_size": i + 1, "remote_url": f"/download/{i}"}
                for i in range(25)
            ]}},
        }
        files_3 = {
            "hits": 1, "page_number": 2, "page_total": 2,
            "studies": {"OSD-750": {"file_count": 28, "study_files": [
                {"file_name": f"file-{i}.csv", "file_size": i + 1, "remote_url": f"/download/{i}"}
                for i in range(25, 28)
            ]}},
        }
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
        self.assertIn("/files/750/?page=2&size=25", session.urls[-1])
        self.assertEqual(result["declared_file_count"], 28)
        self.assertEqual(snapshot["files"]["declared_file_count"], 28)
        self.assertEqual(snapshot["files"]["page_numbering"], "1-based (observed from live API response; page=0 returned hits=0)")
        self.assertTrue(snapshot["metadata"]["response_sha256"])
        self.assertTrue(all(page["response_sha256"] for page in snapshot["files"]["pages"]))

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
        self.assertEqual(snapshot["files"]["inventory_status"], "file_api_json_captured_but_count_not_verified")
        self.assertEqual(snapshot["files"]["pages"][0]["payload"], payload)
        self.assertTrue(snapshot["files"]["pages"][0]["response_sha256"])


if __name__ == "__main__":
    unittest.main()
