import unittest
from scripts.analyze_lees_ferry_longitudinal_response import analyze_rows

def row(site, lat, lon, day, moisture, threshold, location_id):
    return {"Site":site,"Latitude_NAD83":str(lat),"Longitude _NAD83":str(lon),
            "Day":str(day),"Volumetric_Water":str(moisture),
            "PI-SWERL_u*t":str(threshold),"Location_ID":location_id}

class LeesFerryLongitudinalResponseTests(unittest.TestCase):
    def test_uses_all_days_and_within_day_medians(self):
        rows=[row("Sandbar",36.1,-111.1,1,10,1.0,"A.1"),
              row("Sandbar",36.1,-111.1,2,12,.9,"A.2"),
              row("Sandbar",36.1,-111.1,2,14,.8,"A.2-replicate"),
              row("Sandbar",36.1,-111.1,4,14,.6,"A.4")]
        location=analyze_rows(rows,"fixture.csv","fixture-sha")["location_trends"][0]
        self.assertEqual(location["day_indices"],[1,2,4])
        self.assertEqual(location["paired_row_counts_by_day"],[1,2,1])
        self.assertEqual(location["daily_paired_medians"][1]["volumetric_water_raw"],13.0)
        self.assertAlmostEqual(location["theil_sen_moisture_slope_per_day"],1.33333333, places=8)
        self.assertAlmostEqual(location["theil_sen_empirical_threshold_slope_per_day"],-.13333333, places=8)
        self.assertFalse(location["trend_direction_concordant"])

    def test_keeps_site_settings_separate_and_reports_loo_sensitivity(self):
        rows=[row("Sandbar",36.1,-111.1,1,10,1,"A.1"),row("Sandbar",36.1,-111.1,4,7,.7,"A.4"),
              row("Sandbar",36.2,-111.2,1,20,1.2,"B.1"),row("Sandbar",36.2,-111.2,4,17,.9,"B.4"),
              row("Sandbar",36.3,-111.3,1,30,1.4,"C.1"),row("Sandbar",36.3,-111.3,4,27,1.1,"C.4"),
              row("Dunefield",36.4,-111.4,0,5,.5,"D.0"),row("Dunefield",36.4,-111.4,2,7,.6,"D.2")]
        report=analyze_rows(rows,"fixture.csv","fixture-sha")
        self.assertEqual(set(report["sites"]),{"Sandbar","Dunefield"})
        sand=report["sites"]["Sandbar"]
        self.assertEqual(sand["eligible_coordinate_locations"],3)
        self.assertEqual(sand["moisture"]["decreasing_locations"],3)
        self.assertIsNotNone(sand["moisture"]["leave_one_location_out_median_slope_range"])
        dune=report["sites"]["Dunefield"]
        self.assertEqual(dune["moisture"]["increasing_locations"],1)
        self.assertIsNone(dune["moisture"]["leave_one_location_out_median_slope_range"])

    def test_excludes_bad_coordinates_days_and_incomplete_pairs(self):
        rows=[row("Sandbar",36.1,-111.1,1,10,1,"A.1"),row("Sandbar",36.1,-111.1,2,8,.8,"A.2"),
              row("Sandbar",91,-111.1,3,7,.7,"BAD-COORD"),
              row("Sandbar",36.1,-111.1,"2.5",7,.7,"BAD-DAY"),
              row("Sandbar",36.1,-111.1,3,"",.6,"MISSING-MOISTURE")]
        report=analyze_rows(rows,"fixture.csv","fixture-sha")
        self.assertEqual(report["quality_accounting"]["excluded_rows"],
                         {"invalid_coordinate":1,"invalid_day":1,"missing_paired_metric":1})
        self.assertEqual(report["quality_accounting"]["eligible_coordinate_locations_with_two_or_more_paired_days"],1)

    def test_limits_do_not_promote_diagnostic_to_validation(self):
        rows=[row("Sandbar",36.1,-111.1,1,10,1,"A.1"),row("Sandbar",36.1,-111.1,2,8,.8,"A.2")]
        report=analyze_rows(rows,"fixture.csv","fixture-sha")
        self.assertIn("not confidence intervals",report["interpretation_limits"][-1])
        self.assertIn("not an ANALOG-X candidate-site field observation",report["interpretation_limits"][3])

if __name__=="__main__":
    unittest.main()
