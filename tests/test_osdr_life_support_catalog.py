import gzip
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.build_osdr_life_support_catalog import (
    build_catalog,
    extract_file_records,
    extract_study_record,
    write_outputs,
)


def seed():
    return {
        "project": "ANALOG-X OSDR life-support and space-crops evidence catalogue",
        "provenance": {"provider": "NASA OSDR"},
        "interpretation_contract": {"purpose": "bounded crop evidence"},
        "studies": [
            {"accession": f"OSD-{n}", "numeric_id": n, "title": f"Study {n}"}
            for n in (750, 772, 773, 895, 948)
        ],
    }


class FakeResponse:
    def __init__(self, payload, status=200, url="https://osdr.example/api"):
        self.payload = payload
        self.status_code = status
        self.url = url
        self.text = json.dumps(payload)

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, failures=None):
        self.calls = []
        self.failures = failures or set()

    def get(self, url, timeout):
        self.calls.append(url)
        accession = next((n for n in (750, 772, 773, 895, 948) if f"/{n}" in url), None)
        if accession in self.failures and "/meta/" in url:
            raise OSError(f"fixture network failure for {accession}")
        if "/meta/" in url:
            return FakeResponse({"hits": 1, "study": {f"OSD-{accession}": {"title": f"Study {accession}", "version": 1}}}, url=url)
        return FakeResponse({
            "files": [
                {
                    "fileName": f"OSD-{accession}_metadata.tsv",
                    "downloadUrl": f"https://osdr.example/download/OSD-{accession}_metadata.tsv",
                    "fileSize": 1234,
                    "fileType": "metadata",
                }
            ]
        }, url=url)


class OsdrLifeSupportCatalogTests(unittest.TestCase):
    def test_accession_and_file_metadata_extractors(self):
        metadata = {"hits": 1, "study": {"OSD-750": {"title": "Potato regolith study"}}}
        self.assertEqual(extract_study_record(metadata, "OSD-750")["title"], "Potato regolith study")
        files = extract_file_records({
            "files": [
                {"fileName": "matrix.tsv", "downloadUrl": "https://example.test/matrix.tsv", "fileSize": 22},
                {"fileName": "raw.fastq.gz", "downloadUrl": "https://example.test/raw.fastq.gz", "fileSize": 44},
            ]
        })
        self.assertEqual(len(files), 2)
        self.assertEqual(files[0]["file_name"], "matrix.tsv")

    def test_all_five_studies_retrieve_metadata_and_file_inventory(self):
        session = FakeSession()
        catalog, raw = build_catalog(seed(), session, retrieved_at_utc="2026-12-16T00:00:00+00:00")
        self.assertEqual(catalog["catalogue_state"], "complete_metadata_inventory")
        self.assertEqual(catalog["study_count"], 5)
        self.assertEqual(catalog["metadata_success_count"], 5)
        self.assertEqual(catalog["file_inventory_complete_count"], 5)
        self.assertTrue(all(row["file_inventory"]["file_records_extracted"] == 1 for row in catalog["studies"]))
        self.assertEqual(len(raw["records"]), 5)
        self.assertTrue(all("/meta/" in url or "/files/" in url for url in session.calls))
        self.assertFalse(any("/download/" in url for url in session.calls))

    def test_outputs_preserve_original_api_responses_and_checksum(self):
        catalog, raw = build_catalog(seed(), FakeSession(), retrieved_at_utc="2026-12-16T00:00:00+00:00")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "catalog.json"
            raw_output = Path(directory) / "raw.json.gz"
            write_outputs(catalog, raw, output, raw_output)
            self.assertTrue(output.is_file())
            self.assertTrue(raw_output.is_file())
            stored = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(stored["raw_archive"]["sha256"], hashlib.sha256(raw_output.read_bytes()).hexdigest())
            with gzip.open(raw_output, "rt", encoding="utf-8") as stream:
                original = json.load(stream)
            self.assertEqual(len(original["records"]), 5)
            self.assertEqual(original["records"][0]["metadata"]["hits"], 1)

    def test_partial_provider_failure_is_not_promoted_to_complete(self):
        catalog, raw = build_catalog(seed(), FakeSession(failures={773}), retrieved_at_utc="2026-12-16T00:00:00+00:00")
        self.assertEqual(catalog["catalogue_state"], "partial_metadata_inventory")
        self.assertEqual(catalog["metadata_success_count"], 4)
        failed = next(row for row in catalog["studies"] if row["accession"] == "OSD-773")
        self.assertEqual(failed["retrieval_status"], "metadata_unavailable")
        self.assertIn("fixture network failure", failed["metadata_error"])

    def test_no_raw_science_file_downloads_are_performed(self):
        session = FakeSession()
        build_catalog(seed(), session)
        self.assertEqual(sum("/meta/" in url for url in session.calls), 5)
        self.assertEqual(sum("/files/" in url for url in session.calls), 5)
        self.assertFalse(any("download" in url.lower() for url in session.calls))


if __name__ == "__main__":
    unittest.main()
