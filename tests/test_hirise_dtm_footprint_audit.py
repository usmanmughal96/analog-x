import unittest
from unittest.mock import Mock

from scripts.audit_nili_patera_hirise_dtms import (
    MAX_LABEL_BYTES,
    extract_attached_label,
    label_footprint,
    parse_pds3_label_text,
    rectangular_intersection,
    read_label_prefix,
)


class HiRISEDTMFootprintAuditTests(unittest.TestCase):
    def test_parse_label_and_footprint_with_units(self):
        label = parse_pds3_label_text(
            """PDS_VERSION_ID = PDS3
PRODUCT_ID = \"DTEEC_TEST_A01\"
LINES = 100
LINE_SAMPLES = 200
MINIMUM_LATITUDE = 8.5 <DEGREE>
MAXIMUM_LATITUDE = 9.5 <DEGREE>
WESTERNMOST_LONGITUDE = 66.8 <DEGREE>
EASTERNMOST_LONGITUDE = 67.2 <DEGREE>
END
"""
        )
        footprint = label_footprint(label)
        self.assertEqual(footprint["south_latitude_deg"], 8.5)
        self.assertEqual(footprint["north_latitude_deg"], 9.5)
        self.assertEqual(footprint["west_longitude_east_deg"], 66.8)
        self.assertEqual(footprint["east_longitude_east_deg"], 67.2)

    def test_positive_area_overlap_and_no_overlap(self):
        overlapping = {
            "west_longitude_east_deg": 67.0,
            "east_longitude_east_deg": 67.1,
            "south_latitude_deg": 8.8,
            "north_latitude_deg": 9.0,
        }
        separate = {
            "west_longitude_east_deg": 67.3,
            "east_longitude_east_deg": 67.4,
            "south_latitude_deg": 8.8,
            "north_latitude_deg": 9.0,
        }
        self.assertTrue(rectangular_intersection(overlapping)["positive_area_bbox_intersection"])
        self.assertFalse(rectangular_intersection(separate)["positive_area_bbox_intersection"])

    def test_extract_requires_complete_end_marker(self):
        _, label = extract_attached_label(
            b"PRODUCT_ID = DTEEC_TEST_A01\nLINES = 1\nEND\nBINARY"
        )
        self.assertEqual(label["LINES"], "1")
        with self.assertRaises(ValueError):
            extract_attached_label(b"PRODUCT_ID = DTEEC_TEST_A01\nLINES = 1\n")

    def test_range_stream_stops_after_attached_label(self):
        label_bytes = (
            b"PRODUCT_ID = DTEEC_TEST_A01\n"
            b"LINES = 4\nLINE_SAMPLES = 5\n"
            b"MINIMUM_LATITUDE = 8\nMAXIMUM_LATITUDE = 9\n"
            b"WESTERNMOST_LONGITUDE = 66\nEASTERNMOST_LONGITUDE = 67\nEND\n"
        )
        response = Mock()
        response.status_code = 206
        response.headers = {"Content-Length": str(100_000_000), "Content-Range": "bytes 0-1048575/100000000"}
        response.iter_content.return_value = iter([label_bytes, b"X" * 65536])
        response.close = Mock()
        session = Mock()
        session.get.return_value = response
        _, parsed, meta = read_label_prefix("https://example.invalid/file.IMG", session)
        self.assertEqual(parsed["PRODUCT_ID"], "DTEEC_TEST_A01")
        self.assertTrue(meta["range_request_honoured"])
        self.assertLess(meta["label_prefix_bytes_read"], MAX_LABEL_BYTES)
        response.close.assert_called_once()
        session.get.assert_called_once()

    def test_invalid_or_wrapped_bounds_fail_closed(self):
        bad = {
            "MINIMUM_LATITUDE": "9.5",
            "MAXIMUM_LATITUDE": "8.5",
            "WESTERNMOST_LONGITUDE": "67.2",
            "EASTERNMOST_LONGITUDE": "66.8",
        }
        with self.assertRaises(ValueError):
            label_footprint(bad)


if __name__ == "__main__":
    unittest.main()
