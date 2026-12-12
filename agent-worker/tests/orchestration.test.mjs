import test from "node:test";
import assert from "node:assert/strict";

import {
  searchFoundationModels,
  searchFieldMethods,
  searchRomanEngineeringReference,
  buildDeepAgentTasks,
  auditGeneratedCitations,
  buildRunManifest,
  buildPdsContextSearchUrl,
  buildPdsCollectionSearchUrl,
  normalizePdsSearchResponse,
  isValidPdsContextLid,
  buildUsgsStacCollectionsUrl,
  buildUsgsStacSearchUrl,
  normalizeUsgsStacCollections,
  normalizeUsgsStacSearchResponse,
  buildNtrsSearchUrl,
  normalizeNtrsCitations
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


const romanCatalog = {
  source_count: 2,
  upstream: { repository: "https://github.com/RomanSpaceTelescope/roman-technical-information", commit: "14a9b0c" },
  provenance_contract: { evidence_state: "reference_only" },
  sources: [
    {
      id: "roman_orbit",
      category: "orbit_and_ephemeris",
      path: "roman_technical_information/data/Observatory/Orbit/RST_103026.oem",
      format: "CCSDS OEM",
      use: "Daily-step Earth-J2000 Roman launch scenario ephemeris.",
      limits: "Roman Earth-Sun L2 ephemeris is not a lunar or Mars trajectory.",
      url: "https://github.com/RomanSpaceTelescope/roman-technical-information/blob/pinned/RST_103026.oem",
      evidence_state: "reference_only",
      source_revision: "14a9b0c",
      license: "CC0-1.0"
    },
    {
      id: "roman_wfi_qe",
      category: "instrument_performance_and_calibration",
      path: "roman_technical_information/data/WideFieldInstrument/FPSPerformance/WFI_Quantum_efficiency.ecsv",
      format: "ECSV",
      use: "WFI detector quantum efficiency versus wavelength.",
      limits: "Not a field spectrometer calibration curve.",
      url: "https://github.com/RomanSpaceTelescope/roman-technical-information/blob/pinned/WFI_Quantum_efficiency.ecsv",
      evidence_state: "reference_only",
      source_revision: "14a9b0c",
      license: "CC0-1.0"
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
  assert.equal(result.status, "no_compatible_moon_mars_models");
  assert.equal(result.compatible_model_count, 0);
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


test("Roman reference lookup preserves pinned revision and reference-only boundaries", () => {
  const result = searchRomanEngineeringReference(romanCatalog, { query: "Roman orbit ephemeris", limit: 3 });
  assert.equal(result.status, "reference_matches");
  assert.equal(result.upstream.commit, "14a9b0c");
  assert.equal(result.results[0].evidence_state, "reference_only");
  assert.ok(result.results[0].limits.includes("not a lunar or Mars trajectory"));
  assert.ok(result.results[0].interpretation_limit.includes("Not Moon/Mars mission evidence"));
});

test("deep task planning separates role-specific reviews and includes an adversarial reviewer", () => {
  const tasks = buildDeepAgentTasks({
    question: "Can this site support a Mars aeolian rehearsal?",
    mission_target: "Mars",
    objective: "aeolian sediment transport",
    evidence_mode: "strict",
    selected_candidates: ["chagai_small_playas"]
  }, [
    { agent: "TERRAIN MORPHOLOGY ANALYST", result: { status: "ready" } },
    { agent: "CLIMATE & CAMPAIGN PLANNER", result: { status: "ready" } },
    { agent: "SURFACE / PROCESS ANALYST", result: { status: "limited" } },
    { agent: "EVIDENCE INTEGRITY OFFICER", result: { status: "gaps" } },
    { agent: "FIELD OPERATIONS PLANNER", result: { status: "field_plan" } },
    { agent: "SCIENCE LIBRARY / BM25 RETRIEVAL", result: { status: "retrieved" } }
  ]);
  assert.equal(tasks.length, 3);
  assert.ok(tasks.some(task => task.id === "adversarial_evidence_reviewer"));
  assert.ok(tasks.find(task => task.id === "campaign_and_field_science_planner").evidence.some(item => item.agent === "FIELD OPERATIONS PLANNER"));
  assert.ok(tasks.every(task => task.task_context.mission_target === "Mars"));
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


test("Deep manifest records five-call ceiling and advisory parallel reviews", () => {
  const startedAt = Date.parse("2026-12-10T12:00:00.000Z");
  const manifest = buildRunManifest({
    runId: "deep-run-002",
    startedAtMs: startedAt,
    body: { mission_target: "Moon", objective: "polar illumination", evidence_mode: "strict", orchestration_mode: "deep" },
    candidates: ["shackleton_rim"],
    agents: [{ agent: "EVIDENCE INTEGRITY OFFICER" }],
    modelResult: {
      model_calls: 5,
      maximum_model_calls: 5,
      tool_trace: [{ tool: "search_science_library" }],
      parallel_specialist_reviews: [
        { status: "advisory_response" },
        { status: "advisory_response" },
        { status: "advisory_response" }
      ]
    },
    model: "@cf/openai/gpt-oss-20b",
    maxCandidates: 5
  });
  assert.equal(manifest.request_scope.orchestration_mode, "deep");
  assert.equal(manifest.budgets.maximum_model_calls, 5);
  assert.equal(manifest.budgets.model_calls_completed, 5);
  const phase = manifest.phases.find(x => x.id === "parallel_llm_specialist_reviews");
  assert.equal(phase.status, "completed");
  assert.equal(phase.reviewer_count, 3);
  assert.equal(phase.independent_human_review, false);
  assert.equal(manifest.phases.find(x => x.id === "independent_human_review").status, "not_performed");
});



test("NASA PDS context URL is GET-compatible, keyword-encoded and bounded", () => {
  const url = new URL(buildPdsContextSearchUrl({
    contextType: "target",
    keywords: 'Mars " OR product_class eq "Product_Collection"',
    limit: 99
  }));
  assert.equal(url.origin, "https://pds.nasa.gov");
  assert.equal(url.pathname, "/api/search/1/products");
  assert.equal(url.searchParams.get("limit"), "10");
  assert.equal(url.searchParams.get("keywords"), "Mars OR product_class eq Product_Collection");
  assert.match(url.searchParams.get("q"), /product_class eq "Product_Context"/);
  assert.match(url.searchParams.get("q"), /context:target:\*/);
  assert.throws(() => buildPdsContextSearchUrl({ contextType: "collection", keywords: "Mars" }), /Unsupported/);
});

test("NASA PDS collection URL accepts validated context LIDs only", () => {
  const url = new URL(buildPdsCollectionSearchUrl({
    targetLids: [
      "urn:nasa:pds:context:target:planet.mars::1.0",
      "https://evil.example/inject"
    ],
    instrumentLids: ["urn:nasa:pds:context:instrument:mro.hirise"],
    keywords: "calibrated imagery",
    limit: 4
  }));
  const query = url.searchParams.get("q");
  assert.match(query, /product_class eq "Product_Collection"/);
  assert.match(query, /ref_lid_target eq "urn:nasa:pds:context:target:planet.mars"/);
  assert.match(query, /ref_lid_instrument eq "urn:nasa:pds:context:instrument:mro.hirise"/);
  assert.doesNotMatch(query, /evil|https/);
  assert.equal(url.searchParams.get("keywords"), "calibrated imagery");
  assert.equal(url.searchParams.get("limit"), "4");
  assert.throws(() => buildPdsCollectionSearchUrl({ targetLids: ["https://evil.example"] }), /validated/);
});

test("NASA PDS results are reduced to source metadata fields", () => {
  const records = normalizePdsSearchResponse({
    data: [
      {
        title: "Mars HiRISE calibrated collection",
        lid: "urn:nasa:pds:context:collection:some.bundle",
        product_class: "Product_Collection",
        ref_lid_target: "urn:nasa:pds:context:target:planet.mars",
        ops: { secret: "not exposed" },
        arbitrary_private_field: "must not leak"
      },
      { arbitrary_private_field: "no PDS identity" }
    ]
  }, 5);
  assert.equal(records.length, 1);
  assert.equal(records[0].title, "Mars HiRISE calibrated collection");
  assert.equal(records[0].ref_lid_target, "urn:nasa:pds:context:target:planet.mars");
  assert.equal(records[0].arbitrary_private_field, undefined);
  assert.equal(records[0].ops, undefined);
});

test("PDS context identifiers reject wrong types and unsafe identifiers", () => {
  assert.equal(isValidPdsContextLid("urn:nasa:pds:context:target:planet.mars", "target"), true);
  assert.equal(isValidPdsContextLid("urn:nasa:pds:context:target:planet.mars::1.0", "target"), true);
  assert.equal(isValidPdsContextLid("urn:nasa:pds:context:instrument:mro.hirise", "target"), false);
  assert.equal(isValidPdsContextLid("urn:nasa:pds:context:target:planet.mars OR true", "target"), false);
});


test("USGS planetary ARD STAC collection and item URLs use the documented API and bounded limits", () => {
  assert.equal(buildUsgsStacCollectionsUrl(), "https://stac.astrogeology.usgs.gov/api/collections");
  const url = new URL(buildUsgsStacSearchUrl({ collectionId: "mro_hirise_uncontrolled_observations", limit: 99 }));
  assert.equal(url.origin, "https://stac.astrogeology.usgs.gov");
  assert.equal(url.pathname, "/api/search");
  assert.equal(url.searchParams.get("collections"), "mro_hirise_uncontrolled_observations");
  assert.equal(url.searchParams.get("limit"), "10");
  assert.throws(() => buildUsgsStacSearchUrl({ collectionId: "../unsafe" }), /valid/);
});

test("USGS planetary collection ranking is target-aware and keyword-bounded", () => {
  const collections = normalizeUsgsStacCollections({
    collections: [
      { id: "mro_hirise_uncontrolled_observations", title: "Mars HiRISE", description: "Uncontrolled images", license: "varies" },
      { id: "kaguya_monoscopic_uncontrolled_observations", title: "Kaguya lunar images", description: "Moon observations" },
      { id: "galileo_europa", title: "Europa images", description: "Jupiter moon" }
    ]
  }, "Mars", "HiRISE", 5);
  assert.equal(collections.length, 1);
  assert.equal(collections[0].id, "mro_hirise_uncontrolled_observations");
  assert.equal(collections[0].keyword_match_score > 0, true);
  assert.equal(collections[0].body_match, true);
});

test("USGS planetary STAC feature normalization preserves scientific metadata but not asset URLs", () => {
  const features = normalizeUsgsStacSearchResponse({
    numberMatched: 1,
    features: [{
      id: "CTX_DTM_001",
      collection: "mro_ctx_dtm",
      bbox: [12, -5, 13, -4],
      geometry: { type: "Polygon", coordinates: [] },
      properties: {
        datetime: "2025-01-01T00:00:00Z",
        platform: "MRO",
        instruments: ["CTX"],
        gsd: 6,
        "proj:epsg": 49900,
        "eo:cloud_cover": 0
      },
      assets: { image: { href: "https://example.org/image.tif" }, metadata: { href: "https://example.org/label.xml" } }
    }]
  }, 3);
  assert.equal(features.length, 1);
  assert.equal(features[0].id, "CTX_DTM_001");
  assert.equal(features[0].gsd_m, 6);
  assert.equal(features[0].projection_epsg, 49900);
  assert.equal(features[0].asset_keys.includes("image"), true);
  assert.equal(Object.keys(features[0]).some(key => key.includes("href")), false);
});


test("NASA NTRS search URL uses the documented citation API and a bounded result size", () => {
  const url = new URL(buildNtrsSearchUrl({ query: "lunar regolith analog mission planning", limit: 99 }));
  assert.equal(url.origin, "https://ntrs.nasa.gov");
  assert.equal(url.pathname, "/api/citations/search");
  assert.equal(url.searchParams.get("q"), "lunar regolith analog mission planning");
  assert.equal(url.searchParams.get("page.size"), "10");
  assert.equal(url.searchParams.get("sort.field"), "published");
  assert.equal(url.searchParams.get("sort.order"), "desc");
  const injected = new URL(buildNtrsSearchUrl({ query: "Moon&distribution=PRIVATE", limit: 3 }));
  assert.equal(injected.searchParams.get("distribution"), null);
  assert.equal(injected.searchParams.get("q"), "Moon&distribution=PRIVATE");
  assert.throws(() => buildNtrsSearchUrl({ query: " " }), /query/);
});

test("NASA NTRS citation normalizer keeps provenance metadata and canonical citation pages only", () => {
  const result = normalizeNtrsCitations({
    stats: { total: 42 },
    results: [
      {
        id: 20260001234,
        title: "A field science planning study",
        abstract: "Methods for selecting and rehearsing planetary field observations.",
        stiType: "TECHNICAL_MEMORANDUM",
        stiTypeDetails: "Technical Memorandum",
        publications: [{ publicationDate: "2026-04-01T00:00:00Z" }],
        distributionDate: "2026-04-02T00:00:00Z",
        created: "2026-03-25T00:00:00Z",
        distribution: "PUBLIC",
        disseminated: "DOCUMENT_AND_METADATA",
        center: { code: "JSC", name: "Johnson Space Center" },
        subjectCategories: ["Lunar and Planetary Science"],
        authorAffiliations: [{ meta: { author: { name: "Example, A." } } }],
        downloads: [{ name: "20260001234.pdf", links: { pdf: "/private/fulltext.pdf" } }],
        private_payload: "must not leak"
      },
      { title: "Missing identifier" }
    ]
  }, 5);
  assert.equal(result.length, 1);
  assert.equal(result[0].id, "20260001234");
  assert.equal(result[0].authors[0], "Example, A.");
  assert.equal(result[0].publication_date, "2026-04-01T00:00:00Z");
  assert.equal(result[0].citation_url, "https://ntrs.nasa.gov/citations/20260001234");
  assert.equal(result[0].downloads, undefined);
  assert.equal(result[0].private_payload, undefined);
});
