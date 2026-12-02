import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import enrich_global_power as power


class GlobalPowerTests(unittest.TestCase):
    def test_monthly_values_and_annual_fallback(self):
        parameters={}
        for name in power.PARAMS:
            parameters[name]={month:1.0 for month in power.MONTHS}
        parameters["T2M"].pop("ANN",None)
        parsed=power.parse_payload({"properties":{"parameter":parameters}})
        self.assertEqual(parsed["annual_metrics"]["air_temperature_2m_c"],1.0)
        self.assertEqual(len(parsed["monthly"]),12)

    def test_driest_three_months_are_reported(self):
        parameters={}
        for name in power.PARAMS:
            parameters[name]={month:10.0 for month in power.MONTHS}
        for month,value in zip(power.MONTHS,[1,2,3,4,5,6,7,8,9,10,11,12]):
            parameters["PRECTOTCORR"][month]=value
        parsed=power.parse_payload({"properties":{"parameter":parameters}})
        self.assertEqual(parsed["derived"]["three_driest_climatology_months"],["JAN","FEB","MAR"])

    def test_missing_values_are_not_zeroed(self):
        parameters={name:{month:-999 for month in power.MONTHS} for name in power.PARAMS}
        parameters["T2M"]["JAN"]=12.5
        parsed=power.parse_payload({"properties":{"parameter":parameters}})
        self.assertEqual(parsed["monthly"][0]["air_temperature_2m_c"],12.5)
        self.assertIsNone(parsed["monthly"][1]["air_temperature_2m_c"])
        self.assertIsNone(parsed["derived"]["mean_diurnal_air_temperature_range_c"])
        self.assertIsNone(parsed["derived"]["monthly_mean_air_temperature_span_c"])
        self.assertEqual(parsed["derived"]["three_driest_climatology_months"],[])

    def test_missing_temperature_rejects_payload(self):
        parameters={name:{month:-999 for month in power.MONTHS} for name in power.PARAMS}
        with self.assertRaises(ValueError):
            power.parse_payload({"properties":{"parameter":parameters}})


    def test_selects_every_landcover_surface_survivor_beyond_terrain_top100(self):
        def row(identifier, rank):
            return {
                "id": identifier,
                "latitude": 10.0 + rank / 1000,
                "longitude": 20.0 + rank / 1000,
                "core_terrain_index": 99.0 - rank / 10000,
                "analysis_support_m": 925,
                "window_footprint_km": 5.55,
                "terrain": {"median_slope_deg": 1.0},
            }

        moon_rows = [row(f"terrain-{i:03d}", i) for i in range(100)]
        moon_rows.extend([row("eligible-outside-top100", 101), row("forest-outside-top100", 102)])
        global_data = {
            "targets": {
                "moon": {"candidate_windows": moon_rows},
                "mars": {"candidate_windows": []},
            }
        }
        landcover = {
            "candidate_results": {
                "terrain-000": {
                    "state": "processed",
                    "valid_pixel_percent": 100,
                    "class_fractions_percent": {"bare_ground": 90, "rangeland": 10},
                },
                "eligible-outside-top100": {
                    "state": "processed",
                    "valid_pixel_percent": 100,
                    "class_fractions_percent": {"bare_ground": 90, "rangeland": 10},
                },
                "forest-outside-top100": {
                    "state": "processed",
                    "valid_pixel_percent": 100,
                    "class_fractions_percent": {"trees": 100},
                },
            }
        }

        selected, survivor_counts = power.select_power_candidates(global_data, landcover)
        selected_ids = {item["id"] for item in selected}
        self.assertEqual(len(selected), 101)
        self.assertIn("terrain-000", selected_ids)
        self.assertIn("eligible-outside-top100", selected_ids)
        self.assertNotIn("forest-outside-top100", selected_ids)
        self.assertEqual(survivor_counts, {"moon": 2, "mars": 0})

    def test_landcover_is_required_for_environmental_survivor_selection(self):
        global_data = {
            "targets": {"moon": {"candidate_windows": []}, "mars": {"candidate_windows": []}}
        }
        with self.assertRaises(ValueError):
            power.select_power_candidates(
                global_data,
                {"candidate_results": []},
            )



if __name__=="__main__":
    unittest.main()
