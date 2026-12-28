"use strict";
const CACHE_VERSION="analogx-offline-v54";
const APP_CACHE=CACHE_VERSION+"-app";
const DATA_CACHE=CACHE_VERSION+"-data";
const APP_FILES=[
 "./","./index.html","./demo.html","./space-intelligence.html","./jepa-lab.html","./mission-architecture.html","./award-readiness.html","./research-impact.html","./biological-analogs.html","./transferability.html","./discovery.html","./global-discovery.html","./field-validation.html","./mission-readiness.html","./aeolian-process.html","./independent-review.html","./suparco-evidence.html","./manifest.webmanifest",
 "./assets/analogx-labs.js?v=20261115-offline",
 "./assets/analogx-labs.css?v=20261115-offline",
 "./assets/analogx-scout.css?v=20261114-portalfix",
 "./assets/analogx-field-passport.js?v=20261128-vercel-api3",
 "./assets/analogx-analytics.js?v=20261128",
 "./assets/analogx-field-passport.css?v=20261115-offline",
 "./crewops.html","./analog-scouts.html",
 "./assets/analogx-crewops.js","./assets/analogx-crewops.css",
 "./assets/analogx-scouts.js","./assets/analogx-scouts.css"
];
const DATA_FILES=[
 "./data/biology/osdr_study_registry.json","./data/biology/osdr_acquisition_report.json","./data/biology/osdr_study_metadata_summary.json","./data/biology/osdr_processed_download_manifest.json","./data/biology/osdr_processed_data_profile.json","./data/biology/osdr_lunar_potato_analysis.json","./data/crewops/scenario_manifest.json","./data/citizen_science/task_manifest.json","./data/citizen_science/nasa_companion_projects.json","./data/field_validation/paired_site_experiment_protocol.json","./data/validation/lees_ferry_longitudinal_response.json","./data/quantum/local_qaoa_ci_benchmark_2026-12-07.json","./data/quantum/qaoa_robustness_sweep_2026-12-07.json",
 "./data/suparco/public_product_inventory.json","./data/suparco/api_ingest_report.json","./data/suparco/portal_access_audit.json","./data/suparco/api_responses/emis_atmospheric_data_2363.csv","./data/suparco/api_responses/geoforestry_forest_coverage_stats.json","./data/suparco/api_responses/geoforestry_top_districts_2025.json","./data/suparco/api_responses/geoforestry_forest_coverage_balochistan.json","./data/suparco/api_responses/geoforestry_top_districts_balochistan_2025.json","./data/suparco/api_responses/geoforestry_top_districts_sindh_2025.json","./data/suparco/api_responses/geoforestry_district_boundaries_chagai.json","./data/suparco/api_responses/geoforestry_district_boundaries_washuk.json","./data/agents/candidate_catalog.json","./data/ai/foundation_model_registry.json","./data/ai/jepa_readiness.json","./data/ai/jepa_research_registry.json","./data/ai/space_intelligence_eval_spec.json","./data/provenance/evidence_graph.json","./data/pakistan/hls_temporal_inventory.json","./data/pakistan/hls_candidate_chip_manifest.json","./data/pakistan/hls_candidate_chip_spectral_summary.json","./data/ai/nasa_space_intelligence_playbooks.json","./data/awards/2026_global_award_alignment.json","./data/mission_architecture/nasa_moon_base_analog_crosswalk_2026.json","./data/ai/space_research_software_catalog.json","./data/field_validation/geotechnical_trial_schema.json","./data/ai/foundation_model_readiness.json","./data/ai/agent_registry.json","./data/field_validation/equipment_method_matrix.json","./data/mission_knowledge/roman_technical_reference.json","./data/science_library/index.json","./data/transferability/transferability.json","./data/field_validation/campaign_plan.json","./data/analog_benchmark/regional_window_scan.json","./data/source_registry.json","./science/field_validation_protocol.json","./data/field_validation/observations.json","./data/validation/quantitative_validation.json","./data/validation/usgs_aeolian_process_reference_analysis.json","./data/validation/sciencebase_priority_data/usgs_lees_ferry_aeolian_threshold_velocity_2022/AeolianThresholdFrictionVelocity_Related_Data.csv","./data/validation/independent_review_release_readiness.json","./data/validation/independent_analog_review_packet.json","./data/validation/independent_analog_label_validation.json","./data/validation/rover_mobility_assessment.json","./data/validation/atfa_external_review_packet.json",
 "./data/planetary/pds_search.json","./data/planetary/archive_discovery.json","./data/nasa/modis_browse_index.json","./data/power/index.json",
 "./data/power/koh.json","./data/power/dallol.json","./data/power/atacama.json",
 "./data/power/mcmurdo.json","./data/power/haughton.json","./data/power/iceland.json",
 "./data/power/death.json","./data/power/hispar_glacier.json",
 "./data/power/chagai_small_playas.json","./data/power/hamun_i_mashkel.json",
 "./data/pakistan/imagery/index.json","./data/pakistan/quicklooks/index.json",
 "./data/terrain/terrain_comparison.json","./data/mars/nili_patera_hirise_local.json","./data/moon/shackleton_lola_80m.json","./data/moon/lola_5m_reproducibility.json","./data/moon/shackleton_polar_evidence.json",
 "./data/moon/shackleton_diviner_prp.json","./data/moon/shackleton_diviner_qa.json","./data/moon/lola_psr_site_overlap.json","./data/moon/lroc_psr_mosaic_site_overlap.json","./data/nasa/earthdata_cmr_catalog.json",
 "./data/pakistan/quicklooks/chagai_small_playas.png",
 "./data/pakistan/quicklooks/hamun_i_mashkel.png",
 "./data/pakistan/quicklooks/hispar_glacier.png",
 "./data/pakistan/quicklooks/koh_i_sultan.png",
 "./data/terrain/chagai_small_playas_copdem_hillshade.png",
 "./data/terrain/hamun_i_mashkel_copdem_hillshade.png",
 "./data/terrain/hispar_glacier_copdem_hillshade.png",
 "./data/terrain/koh_i_sultan_copdem_hillshade.png",
 "./data/terrain/nili_patera_mola_hillshade.png",
 "./data/moon/shackleton_lola_80m_elevation_preview.png",
 "./data/nasa/modis_browse/atacama_1.jpg",
 "./data/nasa/modis_browse/atacama_2.jpg",
 "./data/nasa/modis_browse/chagai_small_playas_1.jpg",
 "./data/nasa/modis_browse/chagai_small_playas_2.jpg",
 "./data/nasa/modis_browse/dallol_1.jpg",
 "./data/nasa/modis_browse/dallol_2.jpg",
 "./data/nasa/modis_browse/death_1.jpg",
 "./data/nasa/modis_browse/death_2.jpg",
 "./data/nasa/modis_browse/hamun_i_mashkel_1.jpg",
 "./data/nasa/modis_browse/hamun_i_mashkel_2.jpg",
 "./data/nasa/modis_browse/haughton_1.jpg",
 "./data/nasa/modis_browse/haughton_2.jpg",
 "./data/nasa/modis_browse/hispar_glacier_1.jpg",
 "./data/nasa/modis_browse/hispar_glacier_2.jpg",
 "./data/nasa/modis_browse/iceland_1.jpg",
 "./data/nasa/modis_browse/iceland_2.jpg",
 "./data/nasa/modis_browse/koh_i_sultan_1.jpg",
 "./data/nasa/modis_browse/koh_i_sultan_2.jpg",
 "./data/nasa/modis_browse/mcmurdo_1.jpg",
 "./data/nasa/modis_browse/mcmurdo_2.jpg"
];
self.addEventListener("install",(event)=>{
 event.waitUntil((async()=>{
  const app=await caches.open(APP_CACHE); await app.addAll(APP_FILES);
  const data=await caches.open(DATA_CACHE);
  await Promise.all(DATA_FILES.map(async path=>{try{const response=await fetch(path,{cache:"reload"});if(response.ok)await data.put(path,response);}catch{}}));
  await self.skipWaiting();
 })());
});
self.addEventListener("activate",(event)=>{
 event.waitUntil((async()=>{
  const keys=await caches.keys();
  await Promise.all(keys.filter(key=>key.startsWith("analogx-")&&!key.startsWith(CACHE_VERSION)).map(key=>caches.delete(key)));
  await self.clients.claim();
 })());
});
self.addEventListener("fetch",(event)=>{
 const request=event.request;if(request.method!=="GET")return;
 const url=new URL(request.url);if(url.origin!==self.location.origin)return;
 if(request.mode==="navigate"){
  event.respondWith((async()=>{try{const response=await fetch(request);const cache=await caches.open(APP_CACHE);cache.put("./index.html",response.clone());return response;}catch{return (await caches.match(request))||(await caches.match("./index.html"))||Response.error();}})());return;
 }
 event.respondWith((async()=>{
  const cached=await caches.match(request)||await caches.match(url.pathname);if(cached)return cached;
  try{const response=await fetch(request);if(response.ok){const cache=await caches.open(url.pathname.includes("/data/")?DATA_CACHE:APP_CACHE);cache.put(request,response.clone());}return response;}
  catch{return request.destination==="image"?new Response("",{status:504,statusText:"Offline image not cached"}):Response.error();}
 })());
});
