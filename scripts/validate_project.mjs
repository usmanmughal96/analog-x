import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const read = (path) => readFileSync(path, "utf8");
const html = read("index.html");
const appJs = read("assets/analogx-labs.js");
const workerJs = read("agent-worker/index.js");
const catalog = JSON.parse(read("data/agents/candidate_catalog.json"));
const power = JSON.parse(read("data/power/index.json"));
const terrain = JSON.parse(read("data/terrain/terrain_comparison.json"));
const lunar = JSON.parse(read("data/moon/shackleton_lola_80m.json"));
const diviner = JSON.parse(read("data/moon/diviner_prp_diagnostic/report.json"));
const lunarPolar = JSON.parse(read("data/moon/shackleton_polar_evidence.json"));
const lunarPsr = JSON.parse(read("data/moon/lola_psr_site_overlap.json"));

const ids = [...html.matchAll(/\bid=["']([^"']+)["']/g)].map((m) => m[1]);
const duplicates = ids.filter((id, i) => ids.indexOf(id) !== i);
assert.equal(duplicates.length, 0, "HTML contains duplicate element IDs");

for (const id of [
  "discoveryLab", "coordinateScout", "agentBay", "axAgentCandidates",
  "axAgentRunLocal", "axAgentRunCloud", "axGameXp", "axGameProgressBar",
  "axScoutRun", "axGameToDirector", "missionLab"
]) assert(ids.includes(id), `Missing required UI element: ${id}`);

assert(html.includes("./assets/analogx-labs.js"), "Main app does not load its agent/atlas code");
assert(html.includes("./assets/analogx-labs.css"), "Main app does not load the interactive UI styles");
assert(appJs.includes("function relevanceProfile"), "Mission-specific task profiles missing");
assert(appJs.includes("function localAnalysisWithTerrain"), "Offline decision engine missing");
assert(appJs.includes("function syncCandidateSelection"), "Candidate selectors are not wired together");
assert(appJs.includes("function formatAgentMarkdown"), "Safe Mission Director Markdown renderer missing");
assert(appJs.includes("function saveGameProgress"), "Field School progress persistence missing");
assert(appJs.includes("MISSION 04 / TERRAIN DATA QUALITY"), "Terrain quality training challenge missing");
assert(appJs.includes('runLocal();'), "Field School handoff to the local Mission Director missing");


const sites = catalog.candidate_sites || [];
assert(sites.length >= 10, "Expected the ten curated Earth candidate/reference seeds");
const siteIds = new Set(sites.map((site) => site.id));
assert.equal(siteIds.size, sites.length, "Candidate IDs must be unique");
for (const site of sites) {
  assert(site.id && site.name, "Every candidate needs an ID and name");
  assert(Number.isFinite(site.latitude) && Number.isFinite(site.longitude), `Missing WGS84 coordinate: ${site.id}`);
  assert(Array.isArray(site.mission_targets), `Missing mission target tags: ${site.id}`);
  assert(Array.isArray(site.environment_tags), `Missing environment tags: ${site.id}`);
  assert(Array.isArray(site.rehearsal_tasks), `Missing documented rehearsal tasks: ${site.id}`);
  assert(Array.isArray(site.source_references) && site.source_references.length > 0, `Candidate lacks a source reference: ${site.id}`);
}

assert.equal(power.record_count, Object.keys(power.records || {}).length, "NASA POWER index count does not match records");
assert(power.record_count >= sites.length, "NASA POWER does not cover all catalogue seeds");
const powerAliases = { koh_i_sultan: "koh" };
for (const id of siteIds) {
  const powerId = powerAliases[id] || id;
  assert(power.records[powerId], `NASA POWER record missing for ${id} (expected key: ${powerId})`);
}
assert(appJs.includes('koh_i_sultan:"koh"'), "Legacy Koh-i-Sultan POWER alias must remain explicit in the app");

const pakistanSites = ["koh_i_sultan", "hispar_glacier", "chagai_small_playas", "hamun_i_mashkel"];
for (const id of pakistanSites) {
  assert.equal(terrain.earth_sites?.[id]?.status, "processed", `Terrain profile is not processed: ${id}`);
  assert.equal(terrain.earth_sites[id].terrain_metrics?.coverage?.valid_percent, 100, `Unexpected Earth DEM valid-cell coverage: ${id}`);
}
assert(terrain.planetary_target?.terrain_metrics?.coverage?.valid_percent < 100, "MOLA coverage caveat unexpectedly disappeared");
assert(lunar.matched_coarse_support_approx_925m?.slope_deg, "Matched-support lunar LOLA terrain metrics missing");
assert(lunar.matched_coarse_support_approx_925m?.ldec_positive_return_support, "LOLA return-support summary missing");

assert(workerJs.includes('@cf/openai/gpt-oss-20b'), "Open-weight Mission Director model missing");
assert(workerJs.includes('missionTarget === "Both"'), "Worker does not return separate Moon/Mars comparisons");
assert(workerJs.includes('evidence_mode'), "Worker does not accept strict/exploratory evidence policy");
assert(workerJs.includes('function executeTool'), "Allow-listed tool executor missing");
assert(workerJs.includes("function parseLeakedToolCalls"), "gpt-oss raw JSON tool-call recovery missing");
assert(workerJs.includes("ALLOWED_TOOL_NAMES.has(name)"), "Tool-call recovery is not allow-list constrained");
for (const toolName of ["get_candidate_inventory", "compare_terrain_profiles", "derive_campaign_windows", "scout_earth_coordinate", "read_surface_evidence"]) {
  assert(workerJs.includes(`name: "${toolName}"`), `Agent tool missing: ${toolName}`);
}
const southPrp = diviner.pds3_alternative?.["DLRE_PRP_SOUTH.TAB"];
assert.equal(southPrp?.range_status, 206, "Diviner south-polar table range probe missing");
assert.equal(String(southPrp?.content_length), "604800210", "Unexpected Diviner south-polar table size");
assert(read("docs/DECISION_ENGINE.md").includes("Strict evidence policy"), "Decision method documentation missing");



// Global discovery, evidence-registry and reproducibility release contracts.

assert(read("scripts/enrich_global_landcover.py").includes("io-lulc-annual-v02"), "Global land-cover enrichment source missing");
assert(read("scripts/enrich_global_power.py").includes("temporal/climatology/point"), "Global NASA POWER enrichment missing");
assert(read(".github/workflows/global-environment-enrichment.yml").includes("enrich_global_power.py"), "NASA POWER enrichment is not chained to global shortlist workflow");

assert(read(".github/workflows/global-environment-enrichment.yml").includes("workflow_run"), "Global land-cover enrichment must be chained to the global scan release");
assert(read("docs/COMPETITIVE_CAPABILITY_RESPONSE.md").includes("TwinWorlds"), "Competitor capability mapping missing");

const pdsSearchScript = read("scripts/fetch_pds_search.py");
assert(pdsSearchScript.includes("/api/search/1/products"), "PDS discovery must use the documented all-products endpoint");
assert(pdsSearchScript.includes("https://pds.mcp.nasa.gov/api/search/1/products"), "PDS discovery must use the direct PDS MCP host to avoid alias redirects");
assert(pdsSearchScript.includes("QUERY_LIMIT = 25") && pdsSearchScript.includes("query_error_count"), "PDS discovery must keep request size bounded and distinguish service errors");
assert(pdsSearchScript.includes("def build_request_url") && pdsSearchScript.includes("response_url = build_request_url(query)"), "PDS query URL must be retained even when the request fails");
const pdsRegistryEntry = JSON.parse(read("data/source_registry.json")).sources.find((source) => source.id === "nasa_pds_search");
assert.equal(pdsRegistryEntry?.url, "https://pds.mcp.nasa.gov/api/search/1/products", "PDS source registry must identify the actual direct API host");
const transferabilityHtml = read("transferability.html");
assert(transferabilityHtml.includes("Service response:") && transferabilityHtml.includes("service errors"), "ATFA provenance panel must surface PDS service failures rather than hiding them");
assert(!pdsSearchScript.includes("/classes/observational"), "PDS discovery must not use the invalid singular observational class endpoint");
assert(pdsSearchScript.includes("product_class eq") && pdsSearchScript.includes("ref_lid_target eq") && pdsSearchScript.includes("ref_lid_instrument eq"), "PDS queries must retain target, instrument and product-class constraints");
assert(pdsSearchScript.includes("def extract_products") && pdsSearchScript.includes('payload.get("data")'), "PDS discovery must parse the documented flat data response");
assert(read("tests/test_pds_search_api.py").includes("test_accepts_flat_observational_product"), "PDS flat-response regression tests are missing");

const archiveDiscoveryScript = read("scripts/fetch_planetary_archive_discovery.py");
assert(archiveDiscoveryScript.includes("https://oderest.rsl.wustl.edu/live2/"), "ODE REST fallback endpoint is missing");
assert(archiveDiscoveryScript.includes('"query": "iipt"') && archiveDiscoveryScript.includes('"query": "product"'), "ODE discovery must dynamically inspect valid instrument/product-type sets before product queries");
assert(archiveDiscoveryScript.includes("MRO-M-HIRISE-5-DTM-V1.0") && archiveDiscoveryScript.includes("NILI[\"bbox_wsen\"]"), "HiRISE DTM lookup must be scoped to the known Nili Patera study window");
assert(archiveDiscoveryScript.includes("mgs_mola_topography_derived-data_meg064") && archiveDiscoveryScript.includes("lro_lola_rdr-data_gridded") && archiveDiscoveryScript.includes("lro_diviner_derived_prp"), "ODE queries must use the live archive's current PDS4 bundle identifiers");
assert(archiveDiscoveryScript.includes('"product_type_filter": "GDRDEM"') && archiveDiscoveryScript.includes('"product_type_filter": "PRP"') && archiveDiscoveryScript.includes('requested_type = text_value(spec.get("product_type_filter"))'), "ODE queries must constrain the exact requested elevation or polar-resource product type");
assert(archiveDiscoveryScript.includes("mro_hirise_uncontrolled_observations") && archiveDiscoveryScript.includes("not a stereo DTM"), "USGS HiRISE RDR metadata must remain distinct from DTM evidence");
assert(archiveDiscoveryScript.includes("DTEEC_017762_1890_018039_1890_A01") && archiveDiscoveryScript.includes("NILI_HIRISE_DTM_DISCOVERY_BBOX"), "Known Nili Patera HiRISE DTM reference and expanded discovery window are missing");
assert(archiveDiscoveryScript.includes("core_mola_aoi_footprint_intersection") && archiveDiscoveryScript.includes("not_yet_verified_from_product_label"), "The DTM/core-AOI footprint intersection must remain unverified until label inspection");
assert(archiveDiscoveryScript.includes("def inspect_hirise_dtm_product_label") && archiveDiscoveryScript.includes('"Range": "bytes=0-'), "Every HiRISE DTM label inspection must use a bounded HTTP Range request");
assert(archiveDiscoveryScript.includes("def inspect_hirise_dtm_products") && archiveDiscoveryScript.includes("def build_hirise_dtm_img_url"), "Archive discovery must construct and inspect all returned HiRISE DTM product paths");
assert(archiveDiscoveryScript.includes('r"DTEE[CD]_\\d{6}_\\d{4}_\\d{6}_\\d{4}_A\\d{2}"'), "HiRISE DTM URL builder must validate DTEEC and DTEED catalogue product identifiers");
assert(archiveDiscoveryScript.includes("max_bytes=262144") && archiveDiscoveryScript.includes("response.close()"), "Known DTM label inspection must cap bytes read and close the stream");
assert(archiveDiscoveryScript.includes("def parse_pds_label_text") && archiveDiscoveryScript.includes("def _core_aoi_intersection"), "PDS label parsing and footprint intersection checks are missing");
assert(read("tests/test_planetary_archive_discovery.py").includes("test_bounded_label_read_stops_at_cap_without_claiming_footprint"), "Bounded PDS label-read safety regression test is missing");
assert(read("tests/test_planetary_archive_discovery.py").includes("test_inspects_every_unique_ode_dtm_product_and_preserves_unknown_states"), "All-returned-HiRISE-DTM label inspection regression test is missing");
assert(read("tests/test_planetary_archive_discovery.py").includes("test_builds_official_img_url_from_ode_relative_path"), "ODE DTM path-to-URL regression test is missing");
assert(archiveDiscoveryScript.includes("DTEEC_017762_1890_018039_1890_A01") && archiveDiscoveryScript.includes("map_scale_m_per_pixel") && archiveDiscoveryScript.includes("67.33"), "Known Nili Patera DTM product metadata is incomplete");
assert(read("tests/test_planetary_archive_discovery.py").includes("test_nili_hirise_dtm_discovery_window_includes_published_center_without_changing_core_aoi"), "Nili DTM spatial-window regression test is missing");
assert(read("tests/test_planetary_archive_discovery.py").includes("test_verified_nili_dtm_label_bounds_do_not_intersect_original_mola_aoi"), "Verified HiRISE DTM / MOLA AOI non-overlap regression test is missing");
assert(archiveDiscoveryScript.includes("def build_known_dtm_reference"), "Archive discovery must promote a verified label footprint result to the top-level DTM record");
assert(read("tests/test_planetary_archive_discovery.py").includes("test_known_dtm_reference_promotes_verified_non_overlap_to_top_level"), "Top-level DTM footprint status regression test is missing");
assert(read("tests/test_planetary_archive_discovery.py").includes("test_known_dtm_reference_preserves_unknown_when_label_bounds_are_incomplete"), "Unknown DTM footprint state must remain explicit when label bounds are incomplete");
assert(read("docs/LIMITATIONS.md").includes("Diviner PRP V2.0 model-derived thermal / ice-stability-depth summaries are processed"), "Limitations must acknowledge processed historical Diviner summaries");
assert(!read("docs/LIMITATIONS.md").includes("Diviner polar annual-temperature and water-ice-permafrost products remain unprocessed"), "Stale Diviner limitation must be removed");
assert(read("README.md").includes("does **not** intersect the original MOLA comparison AOI"), "README must disclose the verified HiRISE DTM / MOLA non-overlap");
assert(read("transferability.html").includes("PDS-label bounds do not intersect the original MOLA AOI") && read("transferability.html").includes("PDS-label bounds intersect the original MOLA AOI"), "Archive desk must display per-product HiRISE DTM footprint boundaries");
assert(read("transferability.html").includes("Each returned DTM is checked using a capped prefix containing its embedded PDS label") && read("transferability.html").includes("full DTM rasters are not downloaded or processed"), "Archive desk must distinguish per-product label-prefix access from full raster download");
const archiveDashboard = read("transferability.html");
assert(archiveDashboard.includes("data/planetary/archive_discovery.json") && archiveDashboard.includes("planetaryArchiveResults"), "ATFA dashboard must expose planetary archive discovery");
assert(archiveDashboard.includes("not stereo DTMs"), "ATFA dashboard must distinguish RDR imagery from terrain DTMs");
assert(archiveDashboard.includes("known_nili_hirise_dtm_reference") && archiveDashboard.includes("Open official HiRISE DTM record"), "ATFA dashboard must surface the known Nili HiRISE DTM as a distinct metadata reference");
assert(archiveDashboard.includes("nili_hirise_dtm_references") && archiveDashboard.includes("HiRISE DTM footprint screen"), "ATFA dashboard must list the footprint result of each returned HiRISE DTM product");
assert(archiveDashboard.includes("Footprint intersection with the original MOLA AOI is not verified") && archiveDashboard.includes("PDS label inspection:"), "ATFA dashboard must display the PDS label-derived footprint verification state");
assert(read("tests/test_planetary_archive_discovery.py").includes("test_extracts_ode_product_records_and_count"), "ODE metadata parsing regression tests are missing");
assert(read("tests/test_planetary_archive_discovery.py").includes("test_matching_requires_exact_host_instrument_and_dataset"), "ODE IIPT selection regression tests are missing");
assert(read("tests/test_planetary_archive_discovery.py").includes("product_type_filter"), "ODE product-type filtering regression test is missing");
assert(read("docs/DATA_SOURCES.md").includes("PDS Geosciences Node ODE REST API"), "ODE discovery must be documented in the data sources guide");
assert(read("README.md").includes("planetary archive discovery"), "README must link the planetary archive discovery artifact");

assert(html.includes('href="./field-validation.html"'), "Main portal is missing Field Validation Kit CTA");
assert(read("field-validation.html").includes("actual observations collected"), "Field capture must explicitly distinguish field observations from desk research");
assert(read("service-worker.js").includes('"./field-validation.html"'), "Offline application cache must include Field Validation Kit");

const globalPage = read("global-discovery.html");
const globalBuilder = read("scripts/build_global_discovery.py");
const globalMerger = read("scripts/merge_global_discovery.py");
const sourceRegistry = JSON.parse(read("data/source_registry.json"));
const fieldLedger = JSON.parse(read("data/field_validation/observations.json"));
const fieldProtocol = JSON.parse(read("science/field_validation_protocol.json"));
assert(html.includes('href="./global-discovery.html"'), "Main portal is missing the Global Discovery Engine CTA");
const aeolianPage = read("aeolian-process.html");
assert(html.includes('href="./aeolian-process.html"'), "Main portal is missing the Aeolian Process Evidence CTA");
assert(globalPage.includes('href="./aeolian-process.html"'), "Global discovery page is missing the Aeolian Process Evidence link");
assert(aeolianPage.includes("data/validation/usgs_aeolian_process_reference_analysis.json"), "Aeolian evidence page does not load the generated USGS process report");
assert(aeolianPage.includes("paired_location_drying_response") && aeolianPage.includes("PI-SWERL_u*t"), "Aeolian evidence page must expose the paired empirical process diagnostic");
assert(aeolianPage.includes("GENERATED REPORT UNAVAILABLE") && aeolianPage.includes("NO FIGURES SHOWN"), "Aeolian evidence page must fail closed when its generated report is unavailable");
assert(read("service-worker.js").includes('"./aeolian-process.html"') && read("service-worker.js").includes('"./data/validation/usgs_aeolian_process_reference_analysis.json"'), "Offline cache must include the aeolian process page and report");
const aeolianPublisher = read(".github/workflows/publish-usgs-aeolian-analysis.yml");
const pagesWorkflow = read(".github/workflows/pages.yml");
assert(aeolianPublisher.includes("sciencebase_priority_data_inventory.json") && aeolianPublisher.includes("hashlib.sha256"), "USGS process publisher must verify committed source CSVs against inventory checksums");
assert(aeolianPublisher.includes("scripts/analyze_usgs_aeolian_process_data.py") && aeolianPublisher.includes("usgs_aeolian_process_reference_analysis.json"), "USGS process publisher must build the report consumed by the evidence page");
assert(aeolianPublisher.includes("scripts/commit_generated_data.sh"), "USGS process report must be published through the guarded generated-data commit script");
assert(pagesWorkflow.includes("- Publish USGS aeolian process analysis"), "Pages must redeploy after successful USGS process report publication");


assert(html.includes('class="global-featured"'), "Main portal is missing persistent Global Discovery Engine link");
assert(globalPage.includes("data/global_discovery/global_discovery.json"), "Global discovery page does not load the merged global dataset");
assert(globalPage.includes("complete" ) && globalPage.includes("partial"), "Global discovery page must distinguish complete from partial scans");
assert(globalBuilder.includes("Copernicus DEM GLO-90"), "Global discovery builder must declare GLO-90 source");
assert(globalBuilder.includes("--shard") && globalMerger.includes("EXPECTED_SHARDS = 24") && globalMerger.includes("Expected exactly") && globalMerger.includes("Shard set is incomplete"), "Global discovery shard/merge release contract missing");
assert(read(".github/workflows/global-discovery.yml").includes("matrix:"), "Global discovery workflow matrix missing");
assert(read("docs/COMPETITIVE_CAPABILITY_RESPONSE.md").includes("Earth Analog Explorer"), "Capability benchmark note missing");
assert(fieldProtocol.stations && fieldProtocol.validation_states.includes("independently_reviewed"), "Field observation protocol incomplete");
const fieldValidationHtml = read("field-validation.html");
assert(fieldValidationHtml.includes('type="datetime-local"') && fieldValidationHtml.includes('date_utc:toUtcIso(val("date"))') && fieldValidationHtml.includes('measurement_time_utc:toUtcIso(val("measurementTime")||val("date"))') && fieldValidationHtml.includes('id="measurementTime"'), "Field kit must capture separate station and instrument-reading UTC timestamps");
assert(fieldValidationHtml.includes("ISO 8601 UTC date-time ending in Z"), "Field kit must validate UTC timestamp format");
assert(fieldProtocol.stations[0].date_utc_format?.includes("ISO 8601 UTC timestamp ending in Z") && fieldProtocol.stations[0].measurement_time_utc_format?.includes("ISO 8601 UTC timestamp ending in Z"), "Field protocol must specify station and measurement UTC timestamp formats");
assert(read("scripts/validate_field_observations.py").includes('("date_utc", "measurement_time_utc")'), "Repository validator must require station and measurement timestamps");
assert(read("tests/test_field_observation_timestamps.py").includes("test_rejects_date_only_value"), "Date-only rejection regression test is missing");
assert.equal(fieldLedger.status, "not_started", "Empty field ledger must remain not_started");
assert.equal((fieldLedger.observations || []).length, 0, "No unverified field observations may be silently inserted");
const registryStates = new Map(sourceRegistry.sources.map((s) => [s.id, s.state]));
assert.equal(registryStates.get("sentinel2_rgb"), "browse_only", "RGB Sentinel-2 quicklooks must remain browse-only");
assert.equal(registryStates.get("nasa_cmr_modis_merra"), "metadata_only", "CMR entries must remain metadata-only until science arrays are processed");
assert.equal(registryStates.get("nasa_pds_search"), "metadata_only", "PDS product discovery must remain metadata-only until products are independently inspected and processed");
assert(["planned", "processed"].includes(registryStates.get("nasa_pgda_lola_psr_vectors")), "PGDA LOLA PSR vector source must be explicitly planned or processed");
assert(sourceRegistry.sources.find((source) => source.id === "nasa_pgda_lola_psr_vectors")?.artifacts?.includes("data/moon/lola_psr_site_overlap.json"), "PGDA lunar PSR intersection artifact must be registered");
assert(sourceRegistry.sources.find((source) => source.id === "nasa_pds_search")?.artifacts?.includes("data/planetary/pds_search.json"), "PDS search artifact must be registered in the evidence inventory");
assert.equal(registryStates.get("pds_geosciences_ode"), "metadata_only", "ODE metadata must not be represented as processed science");
assert.equal(registryStates.get("usgs_astrogeology_hirise_stac"), "metadata_only", "USGS HiRISE STAC records must remain metadata-only");
assert.equal(registryStates.get("uahirise_nili_patera_dtm"), "processed", "HiRISE DTM source state must reflect the committed full-raster local analysis");
assert(read("scripts/process_nili_patera_hirise_dtm.py").includes("def compare_with_mola") && read("scripts/process_nili_patera_hirise_dtm.py").includes("Resampling.average"), "Co-located HiRISE/MOLA local processing pipeline is missing");
assert(read(".github/workflows/process-nili-patera-hirise-dtm.yml").includes("Process co-located Nili Patera HiRISE and MOLA terrain"), "Reproducible Mars DTM processing workflow is missing");
assert(sourceRegistry.sources.find((source) => source.id === "uahirise_nili_patera_dtm")?.artifacts?.includes("data/mars/nili_patera_hirise_local.json"), "Processed Nili Patera HiRISE DTM output must be registered");
const niliHiRise = JSON.parse(read("data/mars/nili_patera_hirise_local.json"));
assert.equal(niliHiRise.status, "processed_local_dtm_with_co_located_mola_context");
assert.equal(niliHiRise.hirise_dtm.native_raster.width_px, 7035);
assert.equal(niliHiRise.hirise_dtm.native_raster.height_px, 15282);
assert.equal(niliHiRise.mola_64ppd_co_located_context.paired_elevation_comparison.paired_cell_count, 53);
assert(niliHiRise.study_area.relationship_to_original_mola_aoi.includes("does not intersect"), "Local HiRISE study must remain separate from the original MOLA AOI");
assert(sourceRegistry.sources.find((source) => source.id === "pds_geosciences_ode")?.artifacts?.includes("data/planetary/archive_discovery.json"), "ODE archive discovery artifact must be registered");
assert.equal(registryStates.get("suparco_space4climate"), "reference_only", "SUPARCO institutional links must remain reference-only");
const suparcoInventory = JSON.parse(read("data/suparco/public_product_inventory.json"));
assert.equal(suparcoInventory.portals.length, 5, "All five owner-supplied SUPARCO portals must be audited");
assert.equal(suparcoInventory.products.length, 16, "SUPARCO published product summary inventory changed");
const suparcoLakeRows = suparcoInventory.products.find((p) => p.id === "glof_status_snapshots_2026")?.dated_lake_area_observations?.imagery_observation_rows || [];
assert.equal(suparcoLakeRows.length, 12, "SUPARCO's 12 dated lake-area imagery observations must be preserved");
assert(suparcoLakeRows.every((row) => row.observation_date && row.district && Number.isFinite(row.area_2026_km2)), "SUPARCO lake records require dated numeric satellite observations");
assert.equal(suparcoInventory.products.find((p) => p.id === "glof_status_snapshots_2026")?.dated_lake_area_observations?.spatial_join_allowed, false, "Do not infer coordinates or spatial joins missing from the published lake table");
assert(suparcoInventory.products.some((p) => p.id === "hunza_glacier_change_2013_2025"), "SUPARCO Hunza/Hispar glacier evidence is missing");
assert(suparcoInventory.products.some((p) => p.id === "glof_status_snapshots_2026"), "SUPARCO glacial-lake status snapshots are missing");
assert(suparcoInventory.products.some((p) => p.id === "geoforestry_national_forest_cover_stats_2026_11_29"), "SUPARCO GeoForestry national stats are missing");
assert(suparcoInventory.products.some((p) => p.id === "geoforestry_top10_district_forest_cover_2025"), "SUPARCO GeoForestry top-10 district table is missing");
assert(suparcoInventory.products.some((p) => p.id === "geoforestry_balochistan_forest_cover_stats_2019_2025"), "SUPARCO Balochistan forest summary is missing");
assert(suparcoInventory.products.some((p) => p.id === "geoforestry_top10_balochistan_forest_cover_2025"), "SUPARCO Balochistan top-10 forest table is missing");
assert(suparcoInventory.products.some((p) => p.id === "geoforestry_top10_sindh_forest_cover_2025"), "SUPARCO Sindh top-10 forest table is missing");

assert(suparcoInventory.products.some((p) => p.id === "geowaterways_indus_embankment_vector_tile_samples_2026_11_29"), "SUPARCO Geo-Waterways embankment tile evidence is missing");
assert(suparcoInventory.products.some((p) => p.id === "geowaterways_larkana_exposed_settlement_vector_tile_samples_2026_11_29"), "SUPARCO Geo-Waterways exposed-settlement tile evidence is missing");
assert.equal(suparcoInventory.api_ingestion.waterways.status, "partially_processed_public_vector_tile_samples");
assert.equal(suparcoInventory.api_ingestion.waterways.embankments.layers.indus_z8.features, 161);
assert.equal(suparcoInventory.api_ingestion.waterways.embankments.layers.indus_z9.features, 87);
assert.equal(suparcoInventory.api_ingestion.waterways.exposed_settlements.larkana_z8.features, 5);
assert.equal(suparcoInventory.api_ingestion.waterways.exposed_settlements.larkana_z9.features, 3);
assert(suparcoInventory.api_ingestion.waterways.limitations.some((x) => x.includes("area_sqkm")), "Unresolved exposed-settlement area attribute warning is required");
assert.equal(suparcoInventory.api_ingestion.waterways.raw_field_observations_imported, 0, "Mapped vector tiles must not be converted into field measurements");
assert(sourceRegistry.sources.some((source) => source.id === "suparco_geowaterways_vector_tile_samples" && source.state === "partially_processed"), "Geo-Waterways tile samples must be registered");

assert(read("docs/SUPARCO_RAW_FIELD_DATA_REQUEST.md").includes("Intake acceptance rule"), "SUPARCO raw field-data request and intake requirements must be present");
const suparcoEvidenceHtml = read("suparco-evidence.html");
assert(suparcoEvidenceHtml.includes("Indus embankments &amp; exposed settlements"), "SUPARCO Geo-Waterways explorer panel is missing");
assert(suparcoEvidenceHtml.includes("Published coastal change summary"), "SUPARCO coastal summary panel is missing");
assert(suparcoEvidenceHtml.toLowerCase().includes("not raw field observations"), "SUPARCO portal page must distinguish mapped summaries from field data");


const districtBoundaryProduct = suparcoInventory.products.find((p) => p.id === "geoforestry_chagai_washuk_district_boundaries");
assert.equal(districtBoundaryProduct.districts.length, 2, "SUPARCO Chagai/Washuk boundary geometries must be recorded");

const waterwaysEmbankments = suparcoInventory.products.find((p) => p.id === "geowaterways_indus_embankment_vector_tile_samples_2026_11_29");
const waterwaysSettlements = suparcoInventory.products.find((p) => p.id === "geowaterways_larkana_exposed_settlement_vector_tile_samples_2026_11_29");
assert(waterwaysEmbankments && waterwaysSettlements, "SUPARCO Geo-Waterways decoded vector tile products are missing");
assert.equal(suparcoInventory.api_ingestion.waterways.status, "partially_processed_public_vector_tile_samples");
assert.equal(suparcoInventory.api_ingestion.waterways.embankments.layers.indus_z8.features, 161);
assert.equal(suparcoInventory.api_ingestion.waterways.embankments.layers.indus_z9.features, 87);
assert.equal(suparcoInventory.api_ingestion.waterways.exposed_settlements.larkana_z8.features, 5);
assert.equal(suparcoInventory.api_ingestion.waterways.exposed_settlements.larkana_z9.features, 3);
assert(suparcoInventory.api_ingestion.waterways.limitations.some((x) => x.includes("area_sqkm")), "Do not omit the unresolved exposed-settlement area attribute warning");
assert.equal(suparcoInventory.api_ingestion.waterways.raw_field_observations_imported, 0, "Mapped vector tiles must not become physical field observations");
for (const artifact of [...waterwaysEmbankments.artifacts, ...waterwaysSettlements.artifacts]) {
  assert(read(artifact).length > 0, `Geo-Waterways PBF artifact missing or empty: ${artifact}`);
}
assert(sourceRegistry.sources.some((source) => source.id === "suparco_geowaterways_vector_tile_samples" && source.state === "partially_processed"), "SUPARCO Geo-Waterways vector samples must be registered");

assert(districtBoundaryProduct.districts.every((d) => d.geometry_type === "MultiPolygon" && d.boundary_vertices > 1000), "District boundaries must remain administrative MultiPolygons");
assert(read("data/suparco/api_responses/geoforestry_district_boundaries_chagai.json").includes('"district":"Chagai"'), "Chagai administrative geometry is missing");
assert(read("data/suparco/api_responses/geoforestry_district_boundaries_washuk.json").includes('"district":"Washuk"'), "Washuk administrative geometry is missing");
assert(sourceRegistry.sources.some((source) => source.id === "suparco_geoforestry_portal_stats" && source.state === "partially_processed"), "GeoForestry summary data must be registered");

assert.equal(suparcoInventory.api_ingestion.geoforestry.national_forest_stats.status, "retrieved_json");
assert.equal(suparcoInventory.api_ingestion.geoforestry.top_districts_2025.count, 10);
assert.equal(suparcoInventory.api_ingestion.raw_project_field_observations_added, 0, "SUPARCO portal statistics must not be converted into in-situ observations");
assert(sourceRegistry.sources.some((source) => source.id === "suparco_geoforestry_portal_stats" && source.state === "partially_processed"), "SUPARCO GeoForestry portal statistics must be registered as partially processed");

assert.equal(suparcoInventory.field_activity_documentation.raw_values_available, false, "Do not imply SUPARCO field activity photos are raw data");
const apscoFieldCorroboration = suparcoInventory.field_activity_documentation.apsco_project_corroboration;
assert.equal(apscoFieldCorroboration.status, "institutional_field_measurement_activity_confirmed");
assert.equal(apscoFieldCorroboration.project_field_ledger_changed, false);
assert.equal(apscoFieldCorroboration.raw_plot_values_imported, false);
assert(suparcoInventory.field_activity_documentation.published_sources.some((source) => source.id === "apsco_2021_forest_carbon_project_completion"), "APSCO's independent field-measurement corroboration must be cited in the inventory");
assert(sourceRegistry.sources.some((source) => source.id === "apsco_suparco_forest_carbon_field_measurement_project" && source.state === "reference_only"), "APSCO documentary field evidence must remain reference-only without raw values");

assert.equal(suparcoInventory.ingestion_decision.field_ledger_changed, false, "SUPARCO context must not fabricate project field observations");
const suparcoMay20 = suparcoInventory.products.find((p) => p.id === "glof_status_snapshots_2026")?.may_20_2026_identified_lake_time_series;
assert.equal(suparcoMay20.reported_inventory_total, 84, "The May 2026 identified lake series belongs to the 84-lake cohort");
assert.equal(suparcoMay20.lake_records.length, 15, "SUPARCO's 15 identified lake records must be preserved");
assert(suparcoMay20.lake_records.every((lake) => lake.lake_id && lake.area_km2_by_date && Object.hasOwn(lake.area_km2_by_date, "2026-05-18")), "SUPARCO lake series require stable lake ID and dated observations");
assert.equal(suparcoMay20.spatial_join_allowed, false, "Do not infer lake coordinates from district labels");
assert.equal(suparcoInventory.api_ingestion.atmospheric_feature_collection.feature_count, 2363, "Full SUPARCO EMIS WFS feature count changed");
assert.equal(suparcoInventory.api_ingestion.atmospheric_feature_collection.unique_city_or_location_count, 17);
assert.equal(suparcoInventory.api_ingestion.atmospheric_feature_collection.monthly_structure.unique_calendar_months, 139);
assert.equal(suparcoInventory.api_ingestion.atmospheric_feature_collection.monthly_structure.duplicate_location_month_rows, 0);
assert.equal(suparcoInventory.api_ingestion.raw_project_field_observations_added, 0, "Portal observations must not be mislabeled as project field measurements");
const suparcoApiReport = JSON.parse(read("data/suparco/api_ingest_report.json"));
const suparcoAtmosphere = suparcoApiReport.results.find((entry) => entry.id === "emis_wfs_full_atmospheric_data");
assert.equal(suparcoAtmosphere.status, "retrieved_full_feature_collection");
assert.equal(suparcoAtmosphere.number_matched, 2363);
assert.equal(suparcoAtmosphere.summary.unique_city_count, 17);
assert.equal(suparcoAtmosphere.summary.unique_month_count, 139);
assert.equal(suparcoAtmosphere.summary.city_month_pair_count, 2363);
assert.equal(suparcoAtmosphere.summary.duplicate_city_month_records, 0);
assert.equal(suparcoAtmosphere.summary.records_per_city_min, 139);
assert.equal(suparcoAtmosphere.summary.records_per_city_max, 139);
assert.equal(suparcoAtmosphere.summary.measurement_provenance_fields_present.length, 0, "The WFS schema does not expose instrument/station provenance");
assert.equal(suparcoAtmosphere.summary.record_cadence_interpretation, "one record per location label per calendar month in this collection");
assert(sourceRegistry.sources.some((source) => source.id === "suparco_emis_wfs_atmospheric_points" && source.state === "partially_processed"), "Retrieved SUPARCO EMIS WFS dataset must be registered as partially processed");
assert(sourceRegistry.sources.some((source) => source.id === "suparco_glacial_lake_satellite_area_84_cohort" && source.state === "reference_only"), "SUPARCO lake-area transcriptions must retain satellite/reference-only status");
const suparcoPortalAudit = JSON.parse(read("data/suparco/portal_access_audit.json"));
assert.equal(suparcoPortalAudit.pages.length, 11, "All five legacy and five current SUPARCO pages plus updates must be audited");
const currentSuparcoPages = suparcoPortalAudit.pages.filter((page) => !page.id.startsWith("legacy_"));
const legacySuparcoPages = suparcoPortalAudit.pages.filter((page) => page.id.startsWith("legacy_"));
assert.equal(currentSuparcoPages.length, 6, "Five current theme pages plus the updates page must be audited");
assert(currentSuparcoPages.every((page) => page.status === "accessible" && page.http_status === 200), "All current SUPARCO / Space 4 Climate pages must remain publicly retrievable");
const isDocumentedLegacyTransportFailure = (page) => (
  page.status === "unavailable"
  && page.http_status === null
  && /ConnectionError:.*(?:RemoteDisconnected|Connection refused|Connection reset|timed out|Temporary failure in name resolution)/i.test(page.error || "")
);
assert(legacySuparcoPages.every((page) => (
  (page.status === "accessible" && page.http_status === 200)
  || (page.status === "unavailable" && /certificate has expired/i.test(page.error || ""))
  || isDocumentedLegacyTransportFailure(page)
)), "Legacy SUPARCO pages may be unavailable only for an expired certificate or an explicitly recorded no-response transport failure; HTTP errors and unknown failures require review");
const expiredLegacyCount = legacySuparcoPages.filter((page) => page.status === "unavailable" && /certificate has expired/i.test(page.error || "")).length;
const transientLegacyFailures = legacySuparcoPages.filter(isDocumentedLegacyTransportFailure);
if (expiredLegacyCount > 0) {
  console.warn(`SUPARCO legacy portal TLS warning: ${expiredLegacyCount}/5 old portal pages have expired certificates; the archived data and newer public portal remain separately verified.`);
}
if (transientLegacyFailures.length > 0) {
  console.warn(`SUPARCO legacy portal transient reachability warning: ${transientLegacyFailures.map((page) => page.id).join(", ")} returned no HTTP response. This is recorded as unavailable, not accessible; retry the audit before changing source status.`);
}
assert(read("suparco-evidence.html").includes("atmosCity"), "SUPARCO atmospheric data explorer must be present");
assert(read("suparco-evidence.html").includes("emis_atmospheric_data_2363.csv"), "SUPARCO atmospheric explorer must load the archived CSV");
assert(read("data/suparco/api_responses/emis_atmospheric_data_2363.csv").startsWith("feature_id,longitude,latitude"), "SUPARCO atmospheric CSV export is missing");

assert(read("suparco-evidence.html").includes("public_product_inventory.json"), "SUPARCO evidence workspace must load its provenance inventory");
assert(sourceRegistry.sources.some((source) => source.id === "suparco_space4climate_public_products" && source.state === "reference_only"), "SUPARCO public report summaries must remain reference-only until raw science files are processed");

assert(["planned", "partially_processed", "processed"].includes(registryStates.get("copernicus_glo90_global")), "GLO-90 state must reflect actual global run progress");
assert(["planned", "partially_processed", "processed", "unavailable"].includes(registryStates.get("io_lulc_global")), "Global land-cover evidence state must be explicit");
assert(["planned", "partially_processed", "processed", "unavailable"].includes(registryStates.get("nasa_power_global")), "Global NASA POWER evidence state must be explicit");
assert(read("scripts/build_reproducibility_manifest.py").includes("sha256"), "SHA-256 manifest generator missing");
assert(read("scripts/validate_evidence_inventory.py").includes("processed state needs artifact path"), "Evidence state integrity validator missing");
assert(read("docs/COMPETITIVE_CAPABILITY_RESPONSE.md").includes("not independent-data validation"), "Competitive methods note must state independent validation limits");


const readinessHtml = read("mission-readiness.html");
const reviewHtml = read("independent-review.html");
const operationalDoc = read("docs/OPERATIONAL_READINESS_AND_VALIDATION.md");
const reviewerGuide = read("docs/INDEPENDENT_REVIEWER_GUIDE.md");
const validationReport = JSON.parse(read("data/validation/quantitative_validation.json"));
const blindPacket = JSON.parse(read("data/validation/independent_analog_review_packet.json"));
const releaseGateReport = JSON.parse(read("data/validation/independent_review_release_readiness.json"));
const spaceIntelligenceHtml = read("space-intelligence.html");
assert(readinessHtml.includes("operational suitability not established"), "Mission readiness page must state the current rover-suitability boundary");
assert(readinessHtml.includes("releaseGateData") && readinessHtml.includes("releaseGateStatus") && readinessHtml.includes("independent_review_release_readiness.json"), "Mission readiness page must surface the fail-closed owner-notice release gate");
assert.equal(releaseGateReport.readiness.owner_notice_complete, false, "Current owner notice must remain incomplete until the project owner supplies all required fields");
assert.equal(releaseGateReport.readiness.external_invitations_allowed, false, "External invitations must remain blocked while the owner notice is incomplete");
assert.equal(releaseGateReport.readiness.independent_binary_labels_received, 0, "No independent labels may be fabricated");
assert.equal(releaseGateReport.readiness.project_field_observations_received, 0, "No project field observations may be fabricated");
assert(spaceIntelligenceHtml.includes("4/6/8-candidate sweep") && spaceIntelligenceHtml.includes("hash-seed reruns") && spaceIntelligenceHtml.includes("No QPU / advantage claim"), "Quantum portal card must describe the bounded reproducible synthetic scaling study and its limits");
const spaceAgentRegistry = JSON.parse(read("data/ai/agent_registry.json"));
const spaceEvaluationSpec = JSON.parse(read("data/ai/space_intelligence_eval_spec.json"));
assert.equal(spaceAgentRegistry.agents.length, 14, "Space Intelligence agent registry must report fourteen registered roles");
assert.equal(spaceEvaluationSpec.cases.length, 15, "Space Intelligence evaluation specification must retain fifteen cases");
assert.equal(spaceEvaluationSpec.status, "specification_only_not_run", "Evaluation cases must not be presented as scored model results");
assert(spaceIntelligenceHtml.includes('<strong>12</strong>') && spaceIntelligenceHtml.includes('<strong>377</strong>') && spaceIntelligenceHtml.includes('<strong>14</strong>') && spaceIntelligenceHtml.includes('<strong>15</strong>'), "Space Intelligence portal inventory must match its 12-tool, 377-passage, 14-role and 15-case source registers");
assert(spaceIntelligenceHtml.includes("A credible path to much stronger scientific AI") && spaceIntelligenceHtml.includes("not a current capability or a claim of AGI"), "Space Intelligence portal must distinguish the frontier research ambition from current AGI/superintelligence capability");
assert(spaceIntelligenceHtml.includes("30–50 expert-reviewed questions") && spaceIntelligenceHtml.includes("same model") && spaceIntelligenceHtml.includes("No AGI or superintelligence milestone"), "Frontier AI roadmap must state measurable evidence gates and same-model independence limits");
assert(readinessHtml.includes("50.53%") && readinessHtml.includes("9.154%"), "Mission readiness page must preserve MOLA and LOLA coverage caveats");
assert(readinessHtml.includes("nili_patera_hirise") && readinessHtml.includes("marsHiriseData") && readinessHtml.includes("data/mars/nili_patera_hirise_local.json"), "Mission readiness terrain explorer must expose the processed HiRISE/MOLA local study");
assert(read("service-worker.js").includes("./data/mars/nili_patera_hirise_local.json"), "Offline cache must include the processed HiRISE/MOLA local terrain report");

const divinerPolar = lunarPolar.diviner_polar_resource_product || {};
const wacPolar = lunarPolar.lroc_wac_illumination || {};
assert.equal(divinerPolar.status, "processed", "Historical Diviner polar resource summary must remain processed");
assert.equal(divinerPolar.aoi?.selected_triangle_count, 6823, "Unexpected Diviner Shackleton AOI triangle count");
assert.equal(wacPolar.time_weighted?.resolution_m_per_pixel, 100, "Expected 100 m time-weighted WAC illumination product");
assert.equal(wacPolar.percentage_based?.resolution_m_per_pixel, 100, "Expected 100 m percentage-based WAC illumination product");
assert(wacPolar.time_weighted?.illumination_percent?.pixels_at_or_below_5_percent_area_fraction > 60, "WAC low-illumination proxy summary missing");
assert(readinessHtml.includes("renderLunarPolar") && readinessHtml.includes("lunarPolarMetrics"), "Mission readiness dashboard must display the processed lunar environment evidence");
assert(["awaiting_source_processing", "mapped_psr_intersects_study_window", "no_source_psr_intersects_study_window"].includes(lunarPsr.status), "PGDA PSR report must use an explicit processing/intersection state");
assert.equal(lunarPsr.source.product, "LPSR_80S_20MPP_ADJ", "PSR report must use the full mapped south-polar inventory");
assert.equal(lunarPsr.analysis.feature_count_in_source, 506349, "Full PGDA PSR inventory feature count changed; re-audit before release");
assert.equal(lunarPsr.analysis.attribute_traceability.nonempty_source_id_count, 506349, "Every PGDA PSR source ID must be traceable");
assert.equal(lunarPsr.analysis.attribute_traceability.duplicate_source_id_count, 0, "PGDA PSR source IDs must be unique");
assert.equal(lunarPsr.analysis.intersecting_polygon_count_within_source, 1421, "Shackleton PGDA PSR intersection count changed; re-audit before release");
assert.equal(lunarPsr.analysis.geometry_repair_count, 10, "PGDA PSR geometry-repair count changed; re-audit before release");
assert(readinessHtml.includes("506,349 source polygons") && readinessHtml.includes("The full NASA PGDA LPSR_80S_20MPP_ADJ vector inventory"), "Mission readiness must disclose the full PSR source inventory and limitations");
assert(read("scripts/process_lunar_psr_vectors.py").includes('PRODUCT_ID = "LPSR_80S_20MPP_ADJ"') && read("scripts/process_lunar_psr_vectors.py").includes("def analyze_psr_features") && read("scripts/process_lunar_psr_vectors.py").includes("iter_features()"), "Full NASA PGDA LOLA PSR vector processor is missing");
assert(read("scripts/process_lroc_psr_mosaic_vectors.py").includes("def polygon_comparison") && read("scripts/process_lroc_psr_mosaic_vectors.py").includes("NAC_POLE_PSR_SOUTH.ZIP"), "LROC companion PSR polygon cross-check processor is missing");
assert(read("tests/test_lroc_psr_mosaic_crosscheck.py").includes("test_atlas_centroid_is_reported_as_a_point_not_a_polygon_intersection"), "LROC PSR Atlas centroid-versus-boundary regression test is missing");
const lrocPsrComparison = JSON.parse(read("data/moon/lroc_psr_mosaic_site_overlap.json"));
assert.equal(lrocPsrComparison.status, "processed_lroc_companion_psr_geometry_crosscheck", "LROC companion PSR spatial comparison must be committed");
assert.equal(lrocPsrComparison.source.source_feature_count, 653, "LROC companion shapefile feature count changed; re-audit before release");
assert.equal(lrocPsrComparison.lroc_vs_pgda_geometry_comparison.lroc_positive_area_intersection_count, 3, "LROC Shackleton AOI intersection count changed; re-audit before release");
assert(Math.abs(lrocPsrComparison.lroc_vs_pgda_geometry_comparison.pgda_lroc_union_jaccard_iou - 0.954261) < 1e-6, "LROC/PGDA PSR union agreement changed; re-audit before release");
assert.equal(lrocPsrComparison.lroc_atlas_reference.psr_id, "SP_896450_1282030", "Shackleton LROC Atlas record is missing");
assert.equal(lrocPsrComparison.lroc_atlas_reference.centroid_inside_aoi, true, "Shackleton Atlas centroid-in-AOI cross-reference changed");
assert(read("service-worker.js").includes("./data/moon/lroc_psr_mosaic_site_overlap.json"), "Offline cache must include the LROC/PGDA PSR geometry comparison");
assert(readinessHtml.includes("lrocPsrData") && readinessHtml.includes("pgda_lroc_union_jaccard_iou"), "Mission readiness must surface the LROC/PGDA PSR geometry comparison");

assert(read(".github/workflows/process-lroc-psr-mosaic-vectors.yml").includes("python scripts/process_lroc_psr_mosaic_vectors.py"), "LROC companion PSR cross-check workflow is missing");

assert(readinessHtml.includes("lola_psr_site_overlap.json") && readinessHtml.includes("mapped_psr_intersects_study_window") && readinessHtml.includes("not a water-ice detection"), "Mission readiness must show the PGDA PSR boundary result with the ice-evidence limitation");
assert(read("tests/test_lunar_psr_intersection.py").includes("test_detects_psr_intersection_and_reports_clipped_geometry"), "Lunar PSR AOI-intersection regression tests are missing");
assert(read(".github/workflows/process-lunar-psr-vectors.yml").includes("python scripts/process_lunar_psr_vectors.py") && read(".github/workflows/process-lunar-psr-vectors.yml").includes("tests.test_lunar_psr_intersection"), "Lunar PSR vector processing and tests must be in the dedicated science workflow");
assert(read("service-worker.js").includes("./data/moon/lola_psr_site_overlap.json"), "Offline cache must include the processed lunar PSR intersection result");
assert(readinessHtml.includes("low-illumination proxy is not a formal PSR boundary"), "Dashboard must distinguish low-illumination screening from formal PSR geometry");
const divinerReadinessHtml = read("mission-readiness.html");
assert(divinerReadinessHtml.includes("divinerQaData.spatial_representativeness") && divinerReadinessHtml.includes("spatial_block_bootstrap_95pct_interval"), "Mission readiness must surface Diviner spatial representativeness intervals when the QA artifact provides them");
assert(divinerReadinessHtml.includes("not uncertainty bounds for the thermal model"), "Mission readiness must distinguish spatial sampling intervals from thermal-model parameter uncertainty");
assert(read("scripts/process_diviner_prp.py").includes("def spatial_block_bootstrap") && read("scripts/process_diviner_prp.py").includes("block_size_km: float = 5.0"), "Diviner source processor must provide deterministic occupied-block spatial bootstrap diagnostics");

assert(!readinessHtml.includes("The product does not establish illumination"), "Dashboard must not hide the separately processed historical illumination evidence");
assert(operationalDoc.includes("**LROC WAC, 100 m:** historical") && operationalDoc.includes("103.786 K"), "Operational readiness documentation must describe the historical lunar evidence and limits");
const readmeEvidenceDate = read("README.md").match(/^## Evidence snapshot — (.+)$/m)?.[1];
const evidenceDateMs = readmeEvidenceDate ? Date.parse(`${readmeEvidenceDate} 00:00:00 UTC`) : NaN;
const todayUtc = new Date();
const todayUtcMs = Date.UTC(todayUtc.getUTCFullYear(), todayUtc.getUTCMonth(), todayUtc.getUTCDate());
const evidenceUtc = new Date(evidenceDateMs);
const evidenceUtcMs = Number.isFinite(evidenceDateMs)
  ? Date.UTC(evidenceUtc.getUTCFullYear(), evidenceUtc.getUTCMonth(), evidenceUtc.getUTCDate())
  : NaN;
const evidenceAgeDays = (todayUtcMs - evidenceUtcMs) / 86400000;
assert(
  Number.isFinite(evidenceAgeDays) && evidenceAgeDays >= 0,
  "README evidence snapshot must contain a valid date that is not in the future",
);
if (evidenceAgeDays <= 7) {
  console.log(`PASS: README evidence snapshot is current (${evidenceAgeDays} day(s) old).`);
} else {
  console.warn(
    `WARN: README evidence snapshot is ${evidenceAgeDays} days old; this is a documentation-review reminder, not a backend or release blocker.`,
  );
}
assert(read("README.md").includes("NASA LROC WAC"), "README must disclose NASA LROC WAC historical illumination evidence");
const serviceWorkerSource = read("service-worker.js");
const fieldPassportAssetVersion = read("index.html").match(/\.\/assets\/analogx-field-passport\.js\?v=([A-Za-z0-9_-]+)/)?.[1];
assert(/const CACHE_VERSION="analogx-offline-v\d+";/.test(serviceWorkerSource), "Offline app cache must use an explicitly versioned cache namespace");
assert(fieldPassportAssetVersion && serviceWorkerSource.includes("./assets/analogx-field-passport.js?v=" + fieldPassportAssetVersion), "Offline cache must reference the same current Field Passport asset version as index.html");
assert(read("service-worker.js").includes('"./data/planetary/archive_discovery.json"'), "Offline cache must include planetary archive discovery evidence");
assert(read("transferability.html").includes("GoogleMapsCompatible_Level9") && !read("transferability.html").includes("GoogleMapsCompatible_Level8"), "NASA GIBS VIIRS overlay must use the supported Level9 tile matrix set");
assert(read("demo.html").includes(".deck{padding:0;grid-template-columns:minmax(0,1fr)}.slide{width:100%;min-width:0") && read("demo.html").includes(".topline{flex-wrap:wrap}"), "Seven-slide demo must constrain grid slides and wrap its header on mobile");
assert(!read("demo.html").includes("A live shared API/database still requires owner-provisioned hosting"), "Demo must not describe the already deployed shared API as undeployed");
assert(reviewHtml.includes("independent_of_analogx_score") && reviewHtml.includes("Export review JSON"), "Blind reviewer desk is missing provenance/export safeguards");
assert(reviewHtml.includes('type="datetime-local"') && reviewHtml.includes("review_date_utc:date"), "Reviewer desk must capture an explicit UTC date-time");
assert(reviewHtml.includes("function toUtcIso") && reviewHtml.includes("actual review clock time in UTC"), "Reviewer desk must not infer a review time from a date-only value");
assert(!reviewHtml.includes('d.reviewDate+"T12:00:00Z"'), "Reviewer desk must not invent a noon UTC review timestamp");
assert(reviewHtml.includes("validUtcIso(r.review_date_utc)"), "Reviewer exports must validate canonical UTC timestamps");
assert(reviewHtml.includes('if(saveCurrent())exportPacket()'), "Reviewer export must save the active case before generating the response JSON");
assert(read("scripts/import_independent_review_labels.py").includes("def valid_utc_datetime"), "Reviewer importer must enforce explicit UTC timestamps");
assert(read("scripts/import_independent_review_labels.py").includes("CRITERION_VERSION = \"terrain_morphology_transfer_v1\""), "Reviewer importer must enforce the predeclared criterion version");
assert(read("tests/test_independent_review_importer.py").includes("test_rejects_boolean_confidence"), "Independent-review importer security regression tests are missing");
assert(read("tests/test_independent_review_importer.py").includes("test_rejects_non_numeric_or_nonfinite_private_candidate_scores"), "Private reviewer key score validation tests are missing");
assert(read("scripts/import_independent_review_labels.py").includes("criterion_version must be"), "Reviewer importer must enforce the criterion version");
assert(read("scripts/validate_analog_labels.py").includes("MIN_HELD_OUT_GROUPS_PER_CLASS = 2"), "Independent label AUC must require both classes in multiple held-out groups");
assert(read("tests/test_analog_label_validation.py").includes("test_auc_is_withheld_when_one_class_occurs_in_only_one_held_out_group"), "AUC class-per-group replication regression test is missing");
assert(read("tests/test_analog_label_validation.py").includes("test_auc_is_withheld_when_only_one_held_out_spatial_group_exists"), "AUC spatial-group minimum regression test is missing");
assert(read("scripts/validate_analog_labels.py").includes("MIN_HELD_OUT_SPATIAL_GROUPS = 5"), "Independent label AUC must require five held-out spatial groups");

assert(!reviewHtml.includes("core_terrain_index") && !reviewHtml.includes("candidate_id"), "Reviewer interface must not expose candidate scores or IDs");
for (const source of [readinessHtml, reviewHtml]) {
  const match = source.match(/<script>([\s\S]*?)<\/script>/);
  assert(match, "New evidence module is missing its inline application script");
  new Function(match[1]);
}
assert(blindPacket.cases.length === 96, "Blind review packet must retain 96 cases");
assert(blindPacket.cases.every((row) => !row.independent_review?.label), "No reviewer labels may be fabricated");
assert.equal((validationReport.independent_analog_label_validation?.targets?.moon?.n_total || 0), 0, "Moon expert labels must remain absent until returned");
assert.equal((validationReport.independent_analog_label_validation?.targets?.mars?.n_total || 0), 0, "Mars expert labels must remain absent until returned");
assert.equal(fieldLedger.status, "not_started", "Field observations must remain not_started until real records are supplied");
assert.equal((fieldLedger.observations || []).length, 0, "No physical field observations may be fabricated");
assert(operationalDoc.includes("Do not convert generic slope thresholds"), "Operational evidence policy must prohibit unsupported safety claims");
assert(reviewerGuide.includes("This is an invitation template"), "Reviewer guide must not imply experts were contacted");
assert(idxIncludesReadiness(read("index.html")), "Main portal must expose the mission readiness workbench");
assert(read("service-worker.js").includes("./independent-review.html") && read("service-worker.js").includes("./mission-readiness.html"), "Offline cache must include new validation modules");
function idxIncludesReadiness(source) {
  return source.includes("./mission-readiness.html");
}

// Generated-data publishers share one queued lock and always rebuild from the latest main.
// This prevents stale push-event SHAs and parallel publishers from racing on shared evidence files.
const publisherWorkflowPaths = [
  ".github/workflows/build-lunar-lola-80m.yml",
  ".github/workflows/build-lunar-reference.yml",
  ".github/workflows/build-lunar-resource-profile.yml",
  ".github/workflows/build-provenance-manifest.yml",
  ".github/workflows/build-terrain-comparison.yml",
  ".github/workflows/build-transferability.yml",
  ".github/workflows/diagnose-diviner-prp.yml",
  ".github/workflows/diagnose-lola-access.yml",
  ".github/workflows/diagnose-lola-mit.yml",
  ".github/workflows/fetch-nasa-cmr.yml",
  ".github/workflows/fetch-nasa-power.yml",
  ".github/workflows/fetch-public-evidence.yml",
  ".github/workflows/global-discovery.yml",
  ".github/workflows/global-environment-enrichment.yml",
  ".github/workflows/global-ranking-release.yml",
  ".github/workflows/process-sentinel-evidence.yml"
];
for (const workflowPath of publisherWorkflowPaths) {
  const workflow = read(workflowPath);
  assert(
    workflow.includes("analogx-repository-data-publish"),
    `Generated-data publisher is missing the shared concurrency group: ${workflowPath}`
  );
  if (workflowPath === ".github/workflows/global-ranking-release.yml") {
    assert(
      workflow.includes("cancel-in-progress: ${{ github.event_name == 'pull_request' }}") && !workflow.includes("queue: max"),
      "Global ranking PR validation must supersede stale PR runs while main data publishers remain serialized"
    );
  } else {
    assert(
      workflow.includes("queue: max") && workflow.includes("cancel-in-progress: false"),
      `Generated-data publisher must queue all runs without cancelling the active publisher: ${workflowPath}`
    );
  }
  assert(
    workflow.includes("ref: main"),
    `Generated-data publisher must check out the current main branch before building: ${workflowPath}`
  );
}

const demoHtml = read("demo.html");
const demoSlideCount = (demoHtml.match(/<section class="slide(?: active)?">/g) || []).length;
assert.equal(demoSlideCount, 7, "The NASA Space Apps walkthrough must remain exactly seven slides");
assert(demoHtml.includes("Lunar terrain + environment") && demoHtml.includes("100 m WAC") && demoHtml.includes("103.786 K"), "Seven-slide demo must include the processed historical lunar environment evidence");
assert(demoHtml.includes("at least five groups") && demoHtml.includes("at least two groups supporting each class"), "Seven-slide demo must disclose the independent spatial holdout gate");

// Keep institutional SUPARCO fieldwork documentation distinct from ANALOG-X field observations.
assert.equal(suparcoInventory.field_activity_documentation?.activities?.length, 5, "SUPARCO/APSCO documented field-activity types changed; re-audit before release");
assert(readinessHtml.includes('id="statField"') && readinessHtml.includes('id="statSupActivities"') && readinessHtml.includes('id="statSupEmis"'), "Mission readiness must display separate project-ledger, institutional field-activity and EMIS counts");
assert(readinessHtml.includes("suparcoData.field_activity_documentation?.activities") && readinessHtml.includes("./data/suparco/public_product_inventory.json"), "Mission readiness must derive institutional evidence counts from the committed SUPARCO inventory");
assert(suparcoEvidenceHtml.includes('id="documentedActivityCount"') && suparcoEvidenceHtml.includes('id="projectFieldCount"') && suparcoEvidenceHtml.includes('./data/field_validation/observations.json'), "SUPARCO workspace must separate documented field activities from the ANALOG-X field ledger");
assert(fieldValidationHtml.includes("five activity types") && fieldValidationHtml.includes("must not be entered here as ANALOG-X observations"), "Field kit must distinguish SUPARCO documentation from project observations");
assert(fieldLedger.statement.includes("No project-specific, site-level physical field observations") && fieldLedger.statement.includes("five SUPARCO/APSCO field-activity types"), "Canonical empty-ledger statement must explain its project-specific scope");
assert(read("README.md").includes("5 activity types documented") && read("README.md").includes("0 project-specific site records"), "README must distinguish institutional fieldwork from project-owned observations");
assert(read("index.html").includes("zero project-specific physical site records") && read("index.html").includes("five institutional field-activity types"), "Main portal evidence explainer must distinguish the two field-evidence classes");
assert(demoHtml.includes("0 project-specific site observations") && demoHtml.includes("5 field-activity types"), "Seven-slide demo must disclose both the project ledger and institutional fieldwork documentation");

console.log("ANALOG-X validation passed:");
console.log(`- ${sites.length} candidate records and ${power.record_count} NASA POWER snapshots`);
console.log("- Four Pakistan terrain profiles plus Mars MOLA and lunar LOLA inputs");
console.log("- Unique UI IDs, Agent Bay controls, Field School, and decision-engine code");
console.log("- Cloud Agent model binding, target-specific comparisons and evidence-policy wiring");
