import unittest

from scripts.audit_suparco_emis_quality import audit_csv_text


XSD = """<?xml version="1.0"?>
<xsd:schema xmlns:xsd="http://www.w3.org/2001/XMLSchema">
  <xsd:complexType name="atmospheric_dataType">
    <xsd:complexContent>
      <xsd:extension>
        <xsd:sequence>
          <xsd:element name="reading_date" type="xsd:date" minOccurs="1"/>
          <xsd:element name="city" type="xsd:string" minOccurs="1"/>
          <xsd:element name="pm25" type="xsd:decimal" minOccurs="0" nillable="true"/>
          <xsd:element name="temp" type="xsd:decimal" minOccurs="0" nillable="true"/>
          <xsd:element name="geom" type="xsd:string" minOccurs="0" nillable="true"/>
        </xsd:sequence>
      </xsd:extension>
    </xsd:complexContent>
  </xsd:complexType>
</xsd:schema>
"""

class SuparcoEmisQualityAuditTests(unittest.TestCase):
    def setUp(self):
        self.csv = (
            "feature_id,longitude,latitude,city,reading_date,pm25,temp\n"
            "a,66.975,30.1798,Quetta,2025-01-18Z,22.5,16.1\n"
            "b,66.975,30.1798,Quetta,2025-02-18Z,24.0,18.0\n"
            "c,74.3087,35.9208,Gilgit,2025-01-18Z,-1.0,-4.0\n"
            "d,74.3087,35.9208,Gilgit,2025-03-18Z,,2.0\n"
        )
        self.candidates = [
            {"id": "koh_i_sultan", "name": "Koh-i-Sultan", "latitude": 29.1, "longitude": 62.8},
            {"id": "hispar_glacier", "name": "Hispar Glacier", "latitude": 36.10572, "longitude": 75.23341},
        ]

    def test_record_counts_month_gaps_and_duplicate_identity(self):
        report = audit_csv_text(self.csv, XSD, self.candidates, source_sha256="abc")
        self.assertEqual(report["source"]["record_count"], 4)
        self.assertEqual(report["record_integrity"]["duplicate_feature_id_count"], 0)
        self.assertEqual(report["record_integrity"]["unique_city_label_count"], 2)
        self.assertEqual(
            report["temporal_and_spatial_coverage"]["city_series_with_month_gaps"],
            1,
        )
        cities = {
            row["city_label"]: row
            for row in report["temporal_and_spatial_coverage"]["city_series"]
        }
        self.assertEqual(cities["Gilgit"]["missing_months_within_observed_span"], ["2025-02"])

    def test_duplicate_city_month_records_are_counted(self):
        csv = self.csv + "e,66.975,30.1798,Quetta,2025-01-18Z,23.0,17.0\n"
        report = audit_csv_text(csv, XSD, self.candidates)
        self.assertEqual(report["record_integrity"]["duplicate_city_month_record_count"], 1)

    def test_missingness_and_negative_values_are_review_flags_only(self):
        report = audit_csv_text(self.csv, XSD, self.candidates)
        pm = report["numeric_field_quality"]["pm25"]
        self.assertEqual(pm["present_count"], 3)
        self.assertEqual(pm["missing_or_non_numeric_count"], 1)
        self.assertEqual(pm["negative_value_count"], 1)
        self.assertTrue(pm["negative_values_are_review_flags_not_automatic_rejections"])
        self.assertFalse(report["classification"]["in_situ_field_observation"])
        self.assertFalse(report["classification"]["allow_in_physical_field_ledger"])

    def test_schema_without_units_or_station_provenance_is_marked_incomplete(self):
        report = audit_csv_text(self.csv, XSD, self.candidates)
        schema = report["schema_provenance"]
        self.assertFalse(schema["units_declared_in_xsd"])
        self.assertFalse(schema["station_id_present"])
        self.assertFalse(schema["instrument_id_present"])
        self.assertFalse(schema["calibration_field_present"])
        self.assertFalse(schema["uncertainty_field_present"])
        self.assertFalse(schema["qa_field_present"])

    def test_candidate_proximity_is_context_not_observation_match(self):
        report = audit_csv_text(self.csv, XSD, self.candidates)
        proximity = report["temporal_and_spatial_coverage"]["candidate_site_proximity"]
        self.assertEqual(len(proximity), 2)
        self.assertGreater(proximity[0]["nearest_portal_distance_km"], 0)
        self.assertIn("not evidence", proximity[0]["interpretation"])
        self.assertEqual(report["candidate_site_match_summary"]["status"], "no_direct_site_observation_link")

    def test_invalid_rows_and_fixed_coordinate_stability_are_detected(self):
        csv = self.csv + "e,67.1,30.1,Quetta,2025-03-18Z,2.0,3.0\n" + "f,500,30,Quetta,not-a-date,2.0,3.0\n"
        report = audit_csv_text(csv, XSD, self.candidates)
        self.assertEqual(report["record_integrity"]["invalid_date_row_count"], 1)
        self.assertEqual(report["record_integrity"]["invalid_coordinate_row_count"], 1)
        city = next(x for x in report["temporal_and_spatial_coverage"]["city_series"] if x["city_label"] == "Quetta")
        self.assertFalse(city["coordinate_fixed_within_export"])


if __name__ == "__main__":
    unittest.main()
