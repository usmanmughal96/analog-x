import test from "node:test";
import assert from "node:assert/strict";

import {
  searchFoundationModels,
  searchFieldMethods,
  auditGeneratedCitations,
  buildRunManifest
} from "../orchestration.mjs";

const modelRegistry = {
  analogx_readiness: { first_recommended_experiment: "Earth-only exposed-surface context" },
  runtime_policy: { fallback: "Return not_run if unavailable" },
  families: [
    {
      family_id: "prithvi_eo_2",
      name: "Prithvi-EO-2.0",
      domain: "Earth observation",
      publisher: "IBM / NASA / Jülich",
      training_source: "NASA HLS V2",
      training_source_resolution_m: 30,
      common_input_contract: { temporal_frames: 4, channels_per_frame: 6 },
      models: [
        {
          id: "prithvi-eo-2.0-100m-tl",
          repo: "ibm-nasa-geospatial/Prithvi-EO-2.0-100M-TL",
          parameters: "100M",
          model_card: "https://huggingface.co/ibm-nasa-geospatial/Prithvi-EO-2.0-100M-TL",
          analogx_fit: "preferred first Earth exposed-surface context experiment"
        }
      ],
      task_models: [
        {
          id: "prithvi-flood",
          repo: "ibm-nasa-geospatial/Prithvi-Flood",
          task: "flood segmentation",
          url: "https://huggingface.co/ibm-nasa-geospatial/Prithvi-Flood",
          analogx_fit: "water/flood context, not mineral detection"
        }
      ]
    },
    {
      family_id: "prithvi_wxc_1",
      name: "Prithvi-WxC-1.0",
      domain: "Earth weather and climate",
      publisher: "IBM / NASA",
      training_source: "NASA MERRA-2",
      analogx_fit: "Earth campaign/climate context only",
      models: [
        {
          id: "prithvi-wxc",
          repo: "ibm-nasa-geospatial/Prithvi-WxC",
          parameters: "2.3B",
          input_output_contract: "two inputs, one forecast/reconstruction output",
          url: "https://huggingface.co/ibm-nasa-geospatial/Prithvi-WxC"
        }
      ]
    }
  ]
};

const fieldMatrix = {
  status: "planning_and_equipment_requirements_only_no_fieldwork",
  measurement_domains: [
    {
      id: "gnss_geodesy",
      name: "GNSS position and elevation",
      priority: "required_per_station",
      equipment: ["multi-frequency GNSS receiver", "antenna pole"],
      method: "Record WGS84 position, height reference, fix type and occupation times.",
      calibration_or_check: "Record antenna, receiver calibration and check-point residuals.",
      required_fields: ["instrument_id", "fix_type", "latitude_wgs84_deg"],
      repeat_design: "Repeat a subset of station occupations.",
      limits: ["Phone GPS is not survey-grade."]
    },
    {
      id: "grain_size",
      name: "Grain-size and sediment texture",
      priority: "high",
      equipment: ["sieve stack", "calibrated balance"],
      method: "Record mass retained for each fraction.",
      calibration_or_check: "Check sieve apertures and balance weights.",
      required_fields: ["initial_dry_mass_g", "fraction_mass_g"],
      repeat_design: "Replicate subsamples after authorised collection.",
      limits: ["Visual classes are not laboratory distributions."]
    }
  ]
};

test("foundation model lookup identifies Earth EO models without claiming inference", () => {
  const result = searchFoundationModels(modelRegistry, {
    query: "exposed surface vegetation Earth observation",
    mission_target: "Earth",
    limit: 3
  });
  assert.equal(result.status, "catalogue_matches");
  assert.ok(result.results.some(model => model.id === "prithvi-eo-2.0-100m-tl"));
  assert.equal(result.results[0].status, "catalogued_not_downloaded_no_inference");
  assert.match(result.results[0].input_output_contract?.temporal_frames === 4 ? "four frames" : "", /four frames/);
});

test("foundation model lookup explicitly rejects Moon/Mars model interpretation", () => {
  const result = searchFoundationModels(modelRegistry, {
    query: "lunar surface terrain weather",
    mission_target: "Moon",
    limit: 5
  });
  assert.ok(result.results.length > 0);
  assert.ok(result.results.every(model => model.target_compatibility.includes("NOT a Moon/Mars model")));
  assert.ok(result.results.every(model => model.status === "catalogued_not_downloaded_no_inference"));
});

test("field method lookup returns calibration and required fields but never field observations", () => {
  const result = searchFieldMethods(fieldMatrix, { query: "GNSS survey calibration", limit: 3 });
  assert.equal(result.status, "field_methods_found");
  assert.equal(result.results[0].id, "gnss_geodesy");
  assert.ok(result.results[0].required_fields.includes("fix_type"));
  assert.ok(result.results[0].calibration_or_check.includes("calibration"));
  assert.equal(result.observation_state, "planning_requirements_only_no_field_measurements_or_samples_implied");
});

test("citation audit verifies URL membership only and flags unmatched links", () => {
  const agents = [{ result: { source_url: "https://example.org/source", related_urls: ["https://example.org/paper"] } }];
  const trace = [];
  const matched = auditGeneratedCitations(
    "See https://example.org/source and https://unknown.example/claim",
    agents,
    trace
  );
  assert.equal(matched.status, "unmatched_urls_need_human_check");
  assert.deepEqual(matched.matched_evidence_urls, ["https://example.org/source"]);
  assert.deepEqual(matched.unmatched_urls, ["https://unknown.example/claim"]);
  assert.equal(matched.scientific_truth_validation, "not_performed");
  assert.equal(matched.independent_expert_review, "not_performed");
});

test("run manifest enforces a bounded, non-actuating workflow record", () => {
  const startedAt = Date.parse("2026-12-10T12:00:00.000Z");
  const manifest = buildRunManifest({
    runId: "test-run-001",
    startedAtMs: startedAt,
    body: { mission_target: "Mars", objective: "aeolian rehearsal", evidence_mode: "strict" },
    candidates: ["chagai_small_playas"],
    agents: [{ agent: "EVIDENCE INTEGRITY OFFICER" }],
    modelResult: { model_calls: 2, tool_trace: [{ tool: "read_surface_evidence" }] },
    model: "@cf/openai/gpt-oss-20b",
    maxCandidates: 5
  });
  assert.equal(manifest.run_id, "test-run-001");
  assert.equal(manifest.budgets.maximum_tool_rounds, 1);
  assert.equal(manifest.budgets.maximum_tool_calls, 3);
  assert.equal(manifest.budgets.maximum_model_calls, 2);
  assert.equal(manifest.budgets.model_calls_completed, 2);
  assert.equal(manifest.external_side_effects.vehicle_or_mission_commands_sent, false);
  assert.equal(manifest.external_side_effects.science_labels_created, false);
  assert.equal(manifest.phases.find(x => x.id === "independent_human_review").status, "not_performed");
});
