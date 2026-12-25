import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ResearchExtensionsPresentationTests(unittest.TestCase):
    def test_readme_describes_three_research_workstreams_and_ibm_requirements(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for phrase in (
            "CrewOps — EVA science rehearsal",
            "Analog Scouts — citizen-science annotation",
            "Quantum Mission Design Lab — QUBO/QAOA",
            "IBM_QUANTUM_TOKEN",
            "IBM_QUANTUM_INSTANCE",
            "--submit-hardware-job",
            "No IBM QPU job or quantum advantage is claimed.",
            "118 property slots (111 distinct names)",
            "15 source-grounded benchmark cases",
            "3 representative OEM/ECSV parser fixtures pass",
        ):
            self.assertIn(phrase, readme)

    def test_demo_stays_seven_slides_and_explains_all_three_prototypes(self):
        demo = (ROOT / "demo.html").read_text(encoding="utf-8")
        slides = [part.split("</section>", 1)[0] for part in demo.split('<section class="slide')[1:]]
        self.assertEqual(len(slides), 7)
        for phrase in ("CREWOPS", "ANALOG SCOUTS", "QUANTUM MISSION DESIGN"):
            self.assertIn(phrase, slides[5])
        for phrase in ("Local simulation needs no IBM account.", "No consensus labels are claimed.", "14 registered roles", "12 tool definitions in Worker source", "15 evaluation cases", "3 parser fixtures", "118 schema property slots", "11 field domains", "PDS", "USGS Astrogeology ARD", "hosted LLM and GeoAI inference are not enabled", "Superintelligence remains a research ambition"):
            self.assertIn(phrase, slides[5])
        self.assertIn("PROTOTYPES", slides[6])
        self.assertIn("quantum advantage", slides[6].lower())
        self.assertIn("mission-architecture.html", demo)
        self.assertIn("NASA PDS", demo)
        self.assertIn("NASA NTRS", demo)
        self.assertIn("15 evaluation cases", slides[5])
        self.assertIn("11 field domains", demo)
        self.assertIn("NASA NTRS", (ROOT / "README.md").read_text(encoding="utf-8"))

    def test_demo_pdf_export_waits_for_assets_and_prints_all_seven_slides(self):
        demo = (ROOT / "demo.html").read_text(encoding="utf-8")
        slides = [part.split("</section>", 1)[0] for part in demo.split('<section class="slide')[1:]]
        self.assertEqual(len(slides), 7)
        self.assertIn('id="save-pdf"', demo)
        self.assertIn('aria-label="Save all seven slides as a PDF"', demo)
        self.assertIn("async function saveDemoAsPdf()", demo)
        self.assertIn("document.fonts?.ready", demo)
        self.assertIn("await waitForImage(image)", demo)
        self.assertIn("await image.decode()", demo)
        self.assertIn('window.addEventListener("afterprint",restorePdfExport)', demo)
        self.assertIn("body.pdf-export .slide{display:flex!important;visibility:visible!important}", demo)
        self.assertIn("break-after:page!important", demo)
        self.assertIn("@page{size:13.333333in 7.5in;margin:0}", demo)
        self.assertIn("width:13.333333in!important", demo)
        self.assertIn("height:7.5in!important", demo)
        self.assertIn("aspect-ratio:16/9", demo)
        self.assertIn("16:9 widescreen · 13⅓ × 7.5 in", demo)
        guide = (ROOT / "presentation" / "README.md").read_text(encoding="utf-8")
        self.assertIn("13⅓ × 7.5 inches", guide)
        self.assertIn("960 × 540 pt", guide)
        self.assertIn('choose “Save as PDF”', demo)
        self.assertNotIn('onclick="window.print()"', demo)

    def test_demo_dedicates_space_to_atfa_osdr_and_ai_quantum_research(self):
        demo = (ROOT / "demo.html").read_text(encoding="utf-8")
        slides = [part.split("</section>", 1)[0] for part in demo.split('<section class="slide')[1:]]
        self.assertEqual(len(slides), 7)
        self.assertIn("Analog Transferability", slides[3])
        self.assertIn("41 experiment pathways", slides[3])
        self.assertIn("Biosignature / contamination-control rehearsal", slides[3])
        self.assertIn("NASA OSDR", slides[4])
        self.assertIn("OSD-750", slides[4])
        self.assertIn("OSD-772 / PH-04", slides[4])
        self.assertIn("JEPA", slides[5])
        self.assertIn("QAOA", slides[5])
        self.assertIn("Local simulation needs no IBM account.", slides[5])
        self.assertIn("mission-architecture.html", slides[5])

    def test_demo_is_a_visual_story_with_project_imagery_and_latest_evidence(self):
        demo = (ROOT / "demo.html").read_text(encoding="utf-8")
        slides = [part.split("</section>", 1)[0] for part in demo.split('<section class="slide')[1:]]
        self.assertEqual(len(slides), 7)
        for asset in (
            "./data/nasa/epic_latest.png",
            "./data/moon/shackleton_rim_lola_5m_hillshade.png",
            "./data/terrain/nili_patera_mola_hillshade.png",
            "./data/pakistan/quicklooks/chagai_small_playas.png",
            "./data/pakistan/quicklooks/hamun_i_mashkel.png",
            "./data/pakistan/quicklooks/koh_i_sultan.png",
            "./data/pakistan/quicklooks/hispar_glacier.png",
        ):
            self.assertIn(asset, demo)
        self.assertIn("5,852,396", slides[2])
        self.assertIn("1,114 / 1,140", slides[2])
        self.assertIn("567 / 1,122 (50.53%)", slides[2])
        self.assertIn("103.786 K", slides[2])
        self.assertIn("2,394 / 2,394", slides[4])
        self.assertIn("26 edible chile peppers", slides[4])
        self.assertIn("AMD EPYC 14/36 fixed", slides[5])
        self.assertIn("Intel runs 16/36 for both", slides[5])
        self.assertIn("FastAPI + Neon", slides[5])
        self.assertIn("65 source records", slides[6])
        self.assertIn("at least five groups", slides[6])
        self.assertIn("751 / 219 / 1,711", slides[3])
        self.assertIn("6 USAP-DC datasets", slides[3])
        self.assertIn("2 m LROC NAC Shackleton DTM", slides[2])
        self.assertIn("1.0114 m/pixel", slides[2])
        self.assertIn("zero returned decisions", slides[6])
        self.assertIn("11,429 calibrated-catalogue IDs across 1,862 sols", slides[3])
        self.assertIn("6,646 search records / 5,691 unique scene IDs", slides[3])
        self.assertIn("166,248 decoded rows", slides[3])
        self.assertIn("10.15784/602028", (ROOT / "README.md").read_text(encoding="utf-8"))
        self.assertIn("10.15784/601703", (ROOT / "README.md").read_text(encoding="utf-8"))
        self.assertIn("10.15784/601946", (ROOT / "README.md").read_text(encoding="utf-8"))
        self.assertIn("~925 m matched support", (ROOT / "README.md").read_text(encoding="utf-8"))
        self.assertIn("Best Use of Science", demo)
        self.assertIn("Best Use of Data", demo)

    def test_mission_architecture_crosswalk_and_archive_tools_are_explicit(self):
        index_html = (ROOT / "index.html").read_text(encoding="utf-8")
        crosswalk = (ROOT / "mission-architecture.html").read_text(encoding="utf-8")
        playbooks = (ROOT / "space-intelligence.html").read_text(encoding="utf-8")
        worker = (ROOT / "agent-worker/index.js").read_text(encoding="utf-8")
        orchestration = (ROOT / "agent-worker/orchestration.mjs").read_text(encoding="utf-8")
        self.assertIn("mission-architecture.html", index_html)
        self.assertIn("NASA Moon Base User", crosswalk)
        self.assertIn("geotechnical_mobility", crosswalk)
        self.assertIn("Nine workflows", playbooks)
        self.assertIn("PB-08", playbooks)
        self.assertIn("PB-09", playbooks)
        self.assertIn("NASA NTRS", playbooks)
        self.assertIn('name: "search_nasa_ntrs"', worker)
        self.assertIn("buildNtrsSearchUrl", orchestration)
        self.assertIn('name: "search_planetary_archive"', worker)
        self.assertIn('name: "search_usgs_planetary_ard"', worker)
        self.assertIn("archive_metadata_discovery_only", worker)
        self.assertIn("metadata_discovery_not_downloaded_not_reprocessed", worker)

    def test_award_readiness_covers_all_ten_categories_and_five_judging_criteria(self):
        page = (ROOT / "award-readiness.html").read_text(encoding="utf-8")
        data = json.loads((ROOT / "data/awards/2026_global_award_alignment.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data["categories"]), 10)
        self.assertEqual(len(data["official_judging_criteria"]), 5)
        self.assertIn("Best Use of Science", page)
        self.assertIn("Best Use of Data", page)
        self.assertIn("Local Impact", page)
        self.assertIn("not nasa scores", page.lower())
        self.assertIn("award-readiness.html", (ROOT / "index.html").read_text(encoding="utf-8"))
        self.assertIn("award-readiness.html", (ROOT / "service-worker.js").read_text(encoding="utf-8"))

    def test_scouts_loads_versioned_manifest_and_validates_annotation_geometry(self):
        script = (ROOT / "assets/analogx-scouts.js").read_text(encoding="utf-8")
        protocol = (ROOT / "docs/ANALOG_SCOUTS_PROTOCOL.md").read_text(encoding="utf-8")
        self.assertIn('fetch("./data/citizen_science/task_manifest.json"', script)
        self.assertIn("currentTaskDefinitionForId", script)
        self.assertIn("task.labels", script)
        self.assertIn("allowedGeometries.includes(a.geometry)", script)
        self.assertIn("value>=0&&value<=1", script)
        self.assertIn("Task changed. Previous annotations were cleared", script)
        self.assertIn("SHA-256 could not be calculated. No contribution export was created.", script)
        self.assertIn("single source of truth", protocol)
        self.assertIn("normalized image coordinates from 0 to 1", protocol)

    def test_scouts_requires_quick_calibration_before_annotation_and_export(self):
        html = (ROOT / "analog-scouts.html").read_text(encoding="utf-8")
        script = (ROOT / "assets/analogx-scouts.js").read_text(encoding="utf-8")
        self.assertIn('id="trainingPanel"', html)
        for question in ("calibrationQ1", "calibrationQ2", "calibrationQ3"):
            self.assertIn(f'id="{question}"', html)
        self.assertIn("function completeQuickCalibration", script)
        self.assertIn("state.trainingPassed", script)
        self.assertIn("quick-check before annotating", script)
        self.assertIn('training_protocol_id:"analog-scouts-observation-basics-v1"', script)
        self.assertIn("state.trainingCompletedAtUtc", script)
        self.assertIn("Task changed. Repeat the quick-check", script)

    def test_scouts_discloses_current_nasa_planetary_citizen_science_companions(self):
        import json

        html = (ROOT / "analog-scouts.html").read_text(encoding="utf-8")
        manifest = json.loads((ROOT / "data/citizen_science/nasa_companion_projects.json").read_text(encoding="utf-8"))
        self.assertIn('id="nasaCompanionProjects"', html)
        self.assertEqual(manifest["status"], "external_nasa_citizen_science_companion_reference_only")
        ids = {item["id"] for item in manifest["projects"]}
        self.assertEqual(ids, {"nasa_lunar_melt", "nasa_moondiff", "nasa_cloudspotting_mars_shapes"})
        for item in manifest["projects"]:
            self.assertTrue(item["official_nasa_page"].startswith("https://"))
            self.assertTrue(item["project_platform"].startswith("https://"))
            self.assertIn("not imported", item["not_interchangeable"].lower() if "not imported" in item["not_interchangeable"].lower() else item["not_interchangeable"].lower())
        self.assertIn("not affiliated", html.lower())
        self.assertIn("Cloudspotting on Mars: Shapes", html)
        self.assertIn("Lunar Melt", html)
        self.assertIn("MoonDiff", html)

    def test_scouts_excludes_uncoded_points_from_multi_contributor_overlap(self):
        script = (ROOT / "assets/analogx-scouts.js").read_text(encoding="utf-8")
        self.assertIn("if(!response.record.contributor_code){uncodedPointAnnotations++;return;}", script)
        self.assertIn("coded_contributor_count>=2", script)
        self.assertIn("uncoded_point_annotations_excluded_from_proximity_groups", script)
        self.assertIn("multi_code_proximity_candidate_for_expert_review", script)
        self.assertIn("uncoded point(s) excluded from contributor overlap", script)
        self.assertLess(script.index("if(!response.record.contributor_code){uncodedPointAnnotations++;return;}"), script.index("points.forEach(function(cluster)"))

    def test_demo_is_in_the_refreshed_offline_cache(self):
        service_worker = (ROOT / "service-worker.js").read_text(encoding="utf-8")
        self.assertIn('CACHE_VERSION="analogx-offline-v53"', service_worker)
        self.assertIn('"./data/biology/osdr_acquisition_report.json"', service_worker)
        self.assertIn('"./data/biology/osdr_study_metadata_summary.json"', service_worker)
        app_files = service_worker.split("const DATA_FILES", 1)[0]
        self.assertIn('"./demo.html"', app_files)
        data_files = service_worker.split("const DATA_FILES", 1)[1]
        self.assertIn('"./data/citizen_science/nasa_companion_projects.json"', data_files)
        self.assertIn('"./data/field_validation/paired_site_experiment_protocol.json"', data_files)

    def test_reproduced_qaoa_ci_summary_is_explicitly_local_and_constraint_checked(self):
        import json

        report = json.loads((ROOT / "data/quantum/local_qaoa_ci_benchmark_2026-12-07.json").read_text(encoding="utf-8"))
        self.assertEqual(report["source"]["workflow_run_id"], 47865874122)
        self.assertFalse(report["primary_local_statevector_run"]["qiskit_hardware_used"])
        self.assertFalse(report["primary_local_statevector_run"]["hardware_job_submitted"])
        self.assertEqual(report["primary_local_statevector_run"]["qubit_count"], 7)
        self.assertEqual(report["primary_local_statevector_run"]["feasible_shots"], 66)
        self.assertEqual(report["primary_local_statevector_run"]["shots"], 1200)
        self.assertEqual(report["primary_local_statevector_run"]["energy_gap_from_exact"], 0.0)
        self.assertFalse(report["interpretation"]["quantum_advantage_claimed"])
        self.assertEqual(
            [item["penalty_weight"] for item in report["penalty_sensitivity"]["results"]],
            [25, 100, 1000],
        )

    def test_hardware_runner_and_quantum_runbook_require_credentials_and_opt_in(self):
        runner = (ROOT / "quantum/qaoa_runner.py").read_text(encoding="utf-8")
        runbook = (ROOT / "docs/QUANTUM_MISSION_DESIGN_LAB.md").read_text(encoding="utf-8")
        self.assertIn("IBM_QUANTUM_TOKEN", runner)
        self.assertIn("IBM_QUANTUM_INSTANCE", runner)
        self.assertIn("--submit-hardware-job", runner)
        self.assertIn("require_hardware_confirmation", runner)
        self.assertIn("IBM Cloud account", runbook)
        self.assertIn("instance CRN", runbook)
        self.assertIn("no IBM QPU job has been submitted", runbook)


if __name__ == "__main__":
    unittest.main()
