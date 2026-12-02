import tempfile
import unittest
from pathlib import Path

from scripts.fetch_sciencebase_priority_data import (
    PRIORITY_SOURCES,
    csv_schema_summary,
    fetch_priority_data,
    select_source_files,
)


class FakeResponse:
    def __init__(self, url, data, *, status_code=200, headers=None, final_url=None):
        self.url = final_url or url
        self.status_code = status_code
        self.headers = headers or {"Content-Length": str(len(data)), "Content-Type": "text/csv"}
        self._data = data
        self.closed = False

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def iter_content(self, chunk_size=65536):
        for start in range(0, len(self._data), chunk_size):
            yield self._data[start:start + chunk_size]

    def close(self):
        self.closed = True


class FakeSession:
    def __init__(self, payload_by_url):
        self.payload_by_url = payload_by_url
        self.calls = []

    def get(self, url, stream=False, timeout=None):
        self.calls.append((url, stream, timeout))
        if url not in self.payload_by_url:
            raise AssertionError(f"Unexpected URL requested: {url}")
        value = self.payload_by_url[url]
        if isinstance(value, Exception):
            raise value
        return FakeResponse(url, value)


def make_discovery(csv_bytes=b"Site,Latitude,Longitude,Value\nA,10,20,1\nB,-5,30,2\n"):
    items = []
    payloads = {}
    for source in PRIORITY_SOURCES:
        files = []
        for index, filename in enumerate(source["expected_filenames"]):
            url = f"https://www.sciencebase.gov/catalog/file/get/{source['item_id']}?asset={index}"
            raw = csv_bytes
            files.append({
                "name": filename,
                "url": url,
                "size": len(raw),
                "content_type": "text/csv",
            })
            payloads[url] = raw
        items.append({
            "item_id": source["item_id"],
            "title": source["expected_title"],
            "citation": f"Example citation doi:{source['doi']}",
            "publisher": "U.S. Geological Survey",
            "rights": "Source rights note retained unchanged",
            "contacts": [{"name": "Data curator", "email": "curator@example.org"}],
            "spatial": {"boundingBox": {"minX": 1, "maxX": 2, "minY": 3, "maxY": 4}},
            "item_detail_status": "retrieved",
            "files": files,
        })
    return {"search_policy": {"bounded_search": True}, "items": items}, payloads


class ScienceBasePriorityDataTests(unittest.TestCase):
    def test_selects_only_exact_csv_files_from_expected_item_and_doi(self):
        discovery, _ = make_discovery()
        source = PRIORITY_SOURCES[0]
        selected = select_source_files(discovery, source)
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]["filename"], source["expected_filenames"][0])
        altered = dict(discovery)
        altered["items"] = [dict(discovery["items"][0], title="Wrong item")]
        with self.assertRaisesRegex(ValueError, "title mismatch"):
            select_source_files(altered, source)

    def test_missing_doi_or_file_is_rejected(self):
        discovery, _ = make_discovery()
        source = PRIORITY_SOURCES[0]
        altered = {
            "items": [dict(discovery["items"][0], citation="doi:10.0000/wrong")]
        }
        with self.assertRaisesRegex(ValueError, "expected DOI"):
            select_source_files(altered, source)
        altered = {
            "items": [dict(discovery["items"][0], files=[])]
        }
        with self.assertRaisesRegex(ValueError, "found 0"):
            select_source_files(altered, source)

    def test_full_allowlisted_bundle_downloads_and_reports_provenance(self):
        discovery, payloads = make_discovery()
        session = FakeSession(payloads)
        with tempfile.TemporaryDirectory() as temp:
            report = fetch_priority_data(discovery, Path(temp), session=session)
            expected_files = sum(len(row["expected_filenames"]) for row in PRIORITY_SOURCES)
            self.assertEqual(report["status"], "priority_sciencebase_csvs_downloaded_and_schema_audited")
            self.assertEqual(report["total_files_downloaded"], expected_files)
            self.assertEqual(report["total_bytes_downloaded"], sum(map(len, payloads.values())))
            self.assertEqual(len(session.calls), expected_files)
            self.assertEqual(report["governance"]["benchmark_labels_created"], 0)
            self.assertFalse(report["governance"]["counted_as_analogx_physical_field_observations"])
            for source_report in report["sources"]:
                self.assertEqual(source_report["files_downloaded"], len(source_report["files"]))
                self.assertEqual(source_report["publisher"], "U.S. Geological Survey")
                self.assertEqual(source_report["source_rights_text"], "Source rights note retained unchanged")
                self.assertEqual(source_report["source_contacts"][0]["email"], "curator@example.org")
                self.assertIsNotNone(source_report["source_spatial_metadata"])
                for file_report in source_report["files"]:
                    self.assertTrue((Path(temp) / file_report["local_path"]).is_file())
                    self.assertEqual(file_report["csv"]["record_count"], 2)
                    self.assertEqual(file_report["csv"]["coordinate_columns"]["coordinate_rows_valid"], 2)
                    self.assertEqual(len(file_report["download"]["sha256"]), 64)

    def test_csv_schema_audit_flags_invalid_coordinates(self):
        data = b"Site,Lat,Lon\nA,91,12\nB,10,181\nC,4,6\n"
        summary = csv_schema_summary(data)
        self.assertEqual(summary["record_count"], 3)
        self.assertEqual(summary["coordinate_columns"]["coordinate_rows_valid"], 1)
        self.assertEqual(summary["coordinate_columns"]["coordinate_rows_invalid_or_missing"], 2)

    def test_csv_schema_audit_recognizes_paads_center_coordinates(self):
        data = (
            b"Country,Field_Site,Center_Latitude,Center_Longitude,Dune_Type\n"
            b"USA,Test Dune,32.9290,-115.0640,B\n"
            b"Antarctica,Polar Dune,-77.5599,161.8502,MG\n"
        )
        summary = csv_schema_summary(data)
        coords = summary["coordinate_columns"]
        self.assertEqual(coords["latitude_column"], "Center_Latitude")
        self.assertEqual(coords["longitude_column"], "Center_Longitude")
        self.assertEqual(coords["coordinate_rows_valid"], 2)
        self.assertEqual(coords["coordinate_rows_invalid_or_missing"], 0)
        self.assertEqual(coords["extent_wgs84"], {
            "west": -115.064, "south": -77.5599, "east": 161.8502, "north": 32.929
        })

    def test_csv_schema_audit_surfaces_blank_and_duplicate_headers(self):
        data = b"Sample,Value,Value,\nA,1,2,\n"
        summary = csv_schema_summary(data)
        self.assertEqual(summary["blank_header_column_count"], 1)
        self.assertEqual(summary["blank_header_column_positions_1_based"], [4])
        self.assertEqual(summary["duplicate_named_headers"], ["Value"])

    def test_discovery_must_be_marked_bounded(self):
        discovery, payloads = make_discovery()
        discovery["search_policy"]["bounded_search"] = False
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ValueError, "not marked as bounded"):
                fetch_priority_data(discovery, Path(temp), session=FakeSession(payloads))

    def test_redirect_outside_sciencebase_domain_is_refused(self):
        source = PRIORITY_SOURCES[0]
        item = {
            "item_id": source["item_id"],
            "title": source["expected_title"],
            "citation": f"doi:{source['doi']}",
            "item_detail_status": "retrieved",
            "files": [{
                "name": source["expected_filenames"][0],
                "url": "https://www.sciencebase.gov/catalog/file/get/item?f=x",
                "size": 10,
                "content_type": "text/csv",
            }],
        }
        class RedirectSession:
            def get(self, url, stream=True, timeout=None):
                return FakeResponse(
                    url, b"1234567890",
                    final_url="https://example.com/not-usgs",
                )
        from scripts.fetch_sciencebase_priority_data import download_csv
        with self.assertRaisesRegex(ValueError, "redirected outside"):
            download_csv(RedirectSession(), item["files"][0])


if __name__ == "__main__":
    unittest.main()
