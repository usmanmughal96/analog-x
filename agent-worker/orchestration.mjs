const STOP_WORDS = new Set([
  "about", "after", "also", "and", "are", "for", "from", "into", "its", "the",
  "their", "this", "with", "what", "when", "where", "which", "your"
]);

function tokens(value) {
  return String(value || "").toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim()
    .split(" ")
    .filter(token => token.length > 2 && !STOP_WORDS.has(token));
}

export function searchFoundationModels(registry, args) {
  const query = String(args?.query || "").trim();
  if (query.length < 4 || query.length > 320) {
    return { status: "invalid_query", results: [] };
  }
  const limit = Math.max(1, Math.min(5, Number.isInteger(args?.limit) ? args.limit : 3));
  const target = ["Earth", "Moon", "Mars", "Both"].includes(args?.mission_target)
    ? args.mission_target : "Earth";
  const terms = [...new Set(tokens(query))];
  const entries = [];
  const allRecords = [];
  let totalModelCount = 0;
  for (const family of registry?.families || []) {
    for (const model of [...(family.models || []), ...(family.task_models || [])]) {
      totalModelCount++;
      const record = {
        ...model,
        family_id: family.family_id,
        family_name: family.name,
        domain: family.domain,
        publisher: family.publisher,
        training_source: family.training_source,
        training_source_resolution_m: family.training_source_resolution_m || null,
        common_input_contract: family.common_input_contract || null,
        family_analogx_fit: family.analogx_fit || null
      };
      allRecords.push(record);
      const unique = new Set(tokens(JSON.stringify(record)));
      const score = terms.reduce((sum, token) => sum + (unique.has(token) ? 1 : 0), 0);
      if (score > 0) entries.push({ record, score });
    }
  }
  const ranked = entries.sort((a, b) => b.score - a.score || a.record.id.localeCompare(b.record.id))
    .slice(0, limit);
  const displayRows = target === "Earth"
    ? ranked
    : (ranked.length ? ranked : allRecords.sort((a, b) => a.id.localeCompare(b.id)).slice(0, limit))
      .map(item => ({ record: item.record || item, score: item.score || 0 }));
  return {
    status: target !== "Earth" ? "no_compatible_moon_mars_models" : ranked.length ? "catalogue_matches" : "no_catalogue_match",
    query,
    requested_target: target,
    total_catalogued_model_count: totalModelCount,
    matched_model_count: entries.length,
    compatible_model_count: target === "Earth" ? ranked.length : 0,
    results: displayRows.map(({ record, score }) => ({
      id: record.id,
      repo: record.repo,
      family_id: record.family_id,
      family_name: record.family_name,
      domain: record.domain,
      parameters: record.parameters || null,
      task: record.task || null,
      model_card: record.model_card || record.url || null,
      input_output_contract: record.input_output_contract || record.common_input_contract,
      analogx_fit: record.analogx_fit || record.recommended_scope || record.family_analogx_fit,
      license: record.license || record.license_status || "verify pinned model card",
      catalogue_match_score: score,
      status: "catalogued_not_downloaded_no_inference",
      target_compatibility: target === "Earth"
        ? "Earth-only candidate; task-specific preprocessing and independent evaluation still required."
        : "NOT a Moon/Mars model. Use only as Earth-side context or a ground-analysis tool; never label its output as lunar/Martian prediction."
    })),
    readiness: registry?.analogx_readiness || null,
    runtime_policy: registry?.runtime_policy || null,
    interpretation_limit: "Catalogue matching is metadata lookup only. No checkpoint is downloaded, no tensor is prepared and no inference or fine-tuning is run."
  };
}

export function searchFieldMethods(matrix, args) {
  const query = String(args?.query || "").trim();
  if (query.length < 3 || query.length > 320) {
    return { status: "invalid_query", results: [] };
  }
  const limit = Math.max(1, Math.min(5, Number.isInteger(args?.limit) ? args.limit : 3));
  const terms = [...new Set(tokens(query))];
  const domains = Array.isArray(matrix?.measurement_domains) ? matrix.measurement_domains : [];
  const ranked = domains.map(domain => {
    const unique = new Set(tokens(JSON.stringify(domain)));
    const score = terms.reduce((sum, token) => sum + (unique.has(token) ? 1 : 0), 0);
    return { domain, score };
  }).filter(item => item.score > 0)
    .sort((a, b) => b.score - a.score || a.domain.id.localeCompare(b.domain.id))
    .slice(0, limit);
  return {
    status: ranked.length ? "field_methods_found" : "no_field_method_match",
    query,
    source_status: matrix?.status || "unknown",
    results: ranked.map(({ domain, score }) => ({
      id: domain.id,
      name: domain.name,
      priority: domain.priority,
      equipment: domain.equipment || [],
      method: domain.method,
      calibration_or_check: domain.calibration_or_check,
      required_fields: domain.required_fields || [],
      repeat_design: domain.repeat_design,
      limits: domain.limits || [],
      catalogue_match_score: score
    })),
    observation_state: "planning_requirements_only_no_field_measurements_or_samples_implied"
  };
}

function collectEvidenceUrls(value, output = new Set(), depth = 0) {
  if (!value || depth > 10) return output;
  if (Array.isArray(value)) {
    for (const child of value) collectEvidenceUrls(child, output, depth + 1);
    return output;
  }
  if (typeof value !== "object") return output;
  for (const [key, child] of Object.entries(value)) {
    if (typeof child === "string" && /(url|uri|doi)/i.test(key) && /^https?:\/\//i.test(child)) {
      output.add(child.replace(/[.,;]+$/, ""));
    } else if (child && typeof child === "object") {
      collectEvidenceUrls(child, output, depth + 1);
    }
  }
  return output;
}

export function auditGeneratedCitations(analysis, agents, toolTrace) {
  const evidenceUrls = collectEvidenceUrls([agents, toolTrace]);
  const generatedUrls = [...new Set(
    String(analysis || "").match(/https?:\/\/[^\s)\]}>]+/g) || []
  )].map(url => url.replace(/[.,;]+$/, ""));
  const matched = generatedUrls.filter(url => evidenceUrls.has(url));
  const unmatched = generatedUrls.filter(url => !evidenceUrls.has(url));
  return {
    status: generatedUrls.length === 0
      ? "no_machine_readable_citations_detected"
      : unmatched.length === 0 ? "all_detected_urls_present_in_evidence_bundle" : "unmatched_urls_need_human_check",
    generated_url_count: generatedUrls.length,
    matched_evidence_urls: matched,
    unmatched_urls: unmatched,
    evidence_bundle_url_count: evidenceUrls.size,
    verification_scope: "Exact URL membership check only. This does not verify that a citation semantically supports a sentence, that the underlying source is correct, or that a model-generated claim is true.",
    scientific_truth_validation: "not_performed",
    independent_expert_review: "not_performed"
  };
}

export function buildRunManifest({ runId, startedAtMs, body, candidates, agents, modelResult, model, maxCandidates }) {
  const specialistNames = agents.map(item => item.agent);
  const calls = Number.isInteger(modelResult?.model_calls) ? modelResult.model_calls : 1;
  const maximumModelCalls = Number.isInteger(modelResult?.maximum_model_calls)
    ? modelResult.maximum_model_calls : 2;
  const parallelReviews = Array.isArray(modelResult?.parallel_specialist_reviews)
    ? modelResult.parallel_specialist_reviews : [];
  return {
    run_id: runId,
    workflow_version: "space-intelligence-orchestrator-1.0.0",
    created_at_utc: new Date(startedAtMs).toISOString(),
    completed_at_utc: new Date().toISOString(),
    duration_ms: Math.max(0, Date.now() - startedAtMs),
    provider: "Cloudflare Workers AI",
    model,
    request_scope: {
      mission_target: body.mission_target,
      objective: body.objective,
      evidence_mode: body.evidence_mode,
      orchestration_mode: body.orchestration_mode || "standard",
      selected_candidate_count: candidates.length
    },
    phases: [
      { id: "request_and_scope_gate", status: "completed", execution: "deterministic" },
      { id: "evidence_context_load", status: "completed", execution: "read_only" },
      { id: "specialist_analysis", status: "completed", execution: "deterministic_roles", agent_names: specialistNames },
      {
        id: "parallel_llm_specialist_reviews",
        status: body.orchestration_mode === "deep" ? (parallelReviews.every(x => x.status === "advisory_response") ? "completed" : "partial") : "not_requested",
        execution: body.orchestration_mode === "deep" ? "same_model_role_specialized_prompts_parallel" : "not_run",
        reviewer_count: parallelReviews.length,
        independent_human_review: false
      },
      { id: "llm_tool_selection_and_synthesis", status: "completed", execution: "bounded_hosted_llm", model_calls: calls },
      { id: "citation_membership_audit", status: "completed", execution: "deterministic", semantic_truth_check: false },
      { id: "independent_human_review", status: "not_performed", execution: "human_required" }
    ],
    budgets: {
      maximum_selected_candidates: maxCandidates,
      maximum_tool_rounds: 1,
      maximum_tool_calls: 3,
      maximum_model_calls: maximumModelCalls,
      tool_calls_completed: (modelResult?.tool_trace || []).length,
      model_calls_completed: calls
    },
    external_side_effects: {
      field_instruments_triggered: false,
      vehicle_or_mission_commands_sent: false,
      reviewer_invitations_sent: false,
      science_labels_created: false,
      files_or_datasets_published: false,
      qpu_job_submitted: false
    },
    execution_state: "completed",
    interpretation_limit: "This manifest records software execution and evidence references. It does not certify the scientific result, independent review, mission suitability or AGI-level capability."
  };
}


export function searchRomanEngineeringReference(catalog, args) {
  const query = String(args?.query || "").trim();
  if (query.length < 3 || query.length > 320) return { status: "invalid_query", results: [] };
  const limit = Math.max(1, Math.min(5, Number.isInteger(args?.limit) ? args.limit : 3));
  const terms = [...new Set(tokens(query))];
  const sources = Array.isArray(catalog?.sources) ? catalog.sources : [];
  const ranked = sources.map(source => {
    const searchable = new Set(tokens(JSON.stringify(source)));
    const score = terms.reduce((sum, term) => sum + (searchable.has(term) ? 1 : 0), 0);
    return { source, score };
  }).filter(item => item.score > 0)
    .sort((a, b) => b.score - a.score || a.source.id.localeCompare(b.source.id))
    .slice(0, limit);
  return {
    status: ranked.length ? "reference_matches" : "no_reference_match",
    source_count: catalog?.source_count || sources.length,
    upstream: catalog?.upstream || null,
    provenance_contract: catalog?.provenance_contract || null,
    results: ranked.map(({ source, score }) => ({
      id: source.id,
      category: source.category,
      title: String(source.path || "").split("/").pop(),
      format: source.format,
      use: source.use,
      limits: source.limits,
      url: source.url,
      evidence_state: source.evidence_state || "reference_only",
      source_revision: source.source_revision,
      license: source.license,
      catalogue_match_score: score,
      interpretation_limit: "Roman engineering reference only. Not Moon/Mars mission evidence, surface-terrain data, lunar illumination or field-instrument calibration."
    })),
    status_note: "Pinned Roman data are a reference-only engineering knowledge base. They are not loaded as current mission parameters for another spacecraft."
  };
}

export function buildDeepAgentTasks(body, agents) {
  const rows = Array.isArray(agents) ? agents : [];
  const select = names => rows.filter(row => names.some(name => row.agent === name));
  return [
    {
      id: "terrain_and_transferability_challenger",
      role: "Terrain and transferability challenger",
      objective: "Check spatial support, terrain evidence, reference comparability and where process transfer fails. Use only attached specialist records. Return supported points, caveats and unknowns with exact source IDs/URLs.",
      evidence: select(["TERRAIN MORPHOLOGY ANALYST", "EVIDENCE INTEGRITY OFFICER", "SCIENCE LIBRARY / BM25 RETRIEVAL"])
    },
    {
      id: "campaign_and_field_science_planner",
      role: "Campaign and field science planner",
      objective: "Assess the named experiment's campaign context and required next Earth-side field measurements. Do not claim fieldwork happened. Separate remote climatology from in-situ observations and list calibration/provenance requirements.",
      evidence: select(["CLIMATE & CAMPAIGN PLANNER", "SURFACE / PROCESS ANALYST", "FIELD OPERATIONS PLANNER"])
    },
    {
      id: "adversarial_evidence_reviewer",
      role: "Adversarial evidence reviewer",
      objective: "Attempt to falsify the proposed conclusion. Identify unsupported claims, missing source coverage, model/domain mismatch, contradictory evidence, uncertainty not propagated and human review required. Do not create a consensus label.",
      evidence: rows
    }
  ].map(task => ({
    ...task,
    task_context: {
      question: body.question,
      mission_target: body.mission_target,
      objective: body.objective,
      evidence_mode: body.evidence_mode || "strict",
      selected_candidates: body.selected_candidates || []
    }
  }));
}

/**
 * Recover a narrowly scoped JSON tool call when a model emits it as text
 * instead of a structured tool_calls response. Fenced JSON is accepted only
 * when the entire response is one closed JSON code block.
 */
export function parseLeakedToolCalls(text, allowedToolNames) {
  if (typeof text !== "string") return [];
  const source = text.trim();
  let candidate = source;
  if (source.startsWith("```")) {
    const fenced = source.match(/^```(?:json)?\\s*([\\s\\S]*?)\\s*```$/i);
    if (!fenced) return [];
    candidate = fenced[1].trim();
  }
  if (!candidate.startsWith("{") && !candidate.startsWith("[")) return [];
  let parsed;
  try { parsed = JSON.parse(candidate); } catch { return []; }
  const allowed = allowedToolNames instanceof Set
    ? allowedToolNames
    : new Set(Array.isArray(allowedToolNames) ? allowedToolNames : []);
  if (!allowed.size) return [];
  const items = Array.isArray(parsed) ? parsed : [parsed];
  return items.slice(0, 3).map(item => {
    if (!item || typeof item !== "object" || Array.isArray(item)) return null;
    const name = item.name || item.function?.name;
    if (typeof name !== "string" || !allowed.has(name)) return null;
    let args = item.arguments ?? item.function?.arguments ?? item.parameters;
    if (typeof args === "string") {
      try { args = JSON.parse(args); } catch { return null; }
    }
    if (args === undefined) {
      args = { ...item };
      delete args.name;
      delete args.id;
      delete args.type;
      delete args.function;
    }
    if (!args || typeof args !== "object" || Array.isArray(args)) return null;
    return { name, arguments: args, recovered_from_text: true };
  }).filter(Boolean);
}


const PDS_SEARCH_ENDPOINT = "https://pds.nasa.gov/api/search/1/products";
const PDS_CONTEXT_TYPES = new Set(["target", "instrument", "instrument_host", "investigation"]);
const PDS_RESULT_FIELDS = [
  "title",
  "lid",
  "product_class",
  "pds:Target.pds:type",
  "pds:Instrument.pds:type",
  "pds:Time_Coordinates.pds:start_date_time",
  "pds:Time_Coordinates.pds:stop_date_time",
  "ref_lid_target",
  "ref_lid_instrument",
  "ref_lid_instrument_host",
  "ref_lid_investigation",
  "ops:Label_File_Info.ops:file_ref"
];

function safePdsKeyword(value, maxLength = 100) {
  return String(value || "")
    .normalize("NFKC")
    .replace(/[^\p{L}\p{N} ._+-]/gu, " ")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, maxLength);
}

function pdsLimit(value, fallback = 5) {
  const number = Number(value);
  return Number.isInteger(number) ? Math.max(1, Math.min(10, number)) : fallback;
}

export function isValidPdsContextLid(value, expectedType) {
  if (!PDS_CONTEXT_TYPES.has(expectedType) || typeof value !== "string") return false;
  const lid = value.split("::", 1)[0];
  return new RegExp("^urn:nasa:pds:context:" + expectedType + ":[A-Za-z0-9._-]+$").test(lid);
}

export function buildPdsContextSearchUrl({ contextType, keywords, limit = 5 } = {}) {
  if (!PDS_CONTEXT_TYPES.has(contextType)) throw new Error("Unsupported PDS context type");
  const keyword = safePdsKeyword(keywords);
  if (!keyword) throw new Error("A PDS context search keyword is required");
  const url = new URL(PDS_SEARCH_ENDPOINT);
  url.searchParams.set("q", '(product_class eq "Product_Context" and lid like "urn:nasa:pds:context:' + contextType + ':*")');
  url.searchParams.set("keywords", keyword);
  url.searchParams.set("fields", contextType === "target"
    ? "title,lid,pds:Target.pds:type"
    : contextType === "instrument"
      ? "title,lid,pds:Instrument.pds:type"
      : "title,lid");
  url.searchParams.set("limit", String(pdsLimit(limit)));
  return url.toString();
}

function validLids(values, type) {
  return [...new Set((Array.isArray(values) ? values : [])
    .filter(value => isValidPdsContextLid(value, type))
    .map(value => value.split("::", 1)[0]))].slice(0, 3);
}

export function buildPdsCollectionSearchUrl({
  targetLids = [],
  instrumentLids = [],
  hostLids = [],
  investigationLids = [],
  keywords = "",
  limit = 5
} = {}) {
  const groups = [
    ["ref_lid_target", validLids(targetLids, "target")],
    ["ref_lid_instrument", validLids(instrumentLids, "instrument")],
    ["ref_lid_instrument_host", validLids(hostLids, "instrument_host")],
    ["ref_lid_investigation", validLids(investigationLids, "investigation")]
  ].filter(([, lids]) => lids.length).map(([field, lids]) => {
    const clauses = lids.map(lid => field + ' eq "' + lid + '"');
    return clauses.length === 1 ? "(" + clauses[0] + ")" : "(" + clauses.join(" or ") + ")";
  });
  if (!groups.length) throw new Error("At least one validated PDS context LID is required");
  const url = new URL(PDS_SEARCH_ENDPOINT);
  url.searchParams.set("q", '(product_class eq "Product_Collection" and ' + groups.join(" and ") + ")");
  const keyword = safePdsKeyword(keywords);
  if (keyword) url.searchParams.set("keywords", keyword);
  url.searchParams.set("fields", PDS_RESULT_FIELDS.join(","));
  url.searchParams.set("limit", String(pdsLimit(limit)));
  return url.toString();
}

function pdsFieldValue(value) {
  if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
    return String(value).slice(0, 1200);
  }
  if (Array.isArray(value)) {
    return value.slice(0, 8).map(item => pdsFieldValue(item)).filter(Boolean);
  }
  return null;
}

export function normalizePdsSearchResponse(payload, limit = 5) {
  const rows = Array.isArray(payload?.data) ? payload.data : [];
  return rows.slice(0, pdsLimit(limit)).map(row => {
    const result = {};
    for (const field of PDS_RESULT_FIELDS) {
      if (Object.prototype.hasOwnProperty.call(row || {}, field)) {
        const value = pdsFieldValue(row[field]);
        if (value !== null && value !== "") result[field] = value;
      }
    }
    return result;
  }).filter(row => row.lid || row.title);
}




const NTRS_SEARCH_ENDPOINT = "https://ntrs.nasa.gov/api/citations/search";

export function buildNtrsSearchUrl({ query, limit = 5 } = {}) {
  const text = String(query || "").normalize("NFKC").replace(/\\s+/g, " ").trim().slice(0, 240);
  if (text.length < 3) throw new Error("A focused NASA NTRS search query is required");
  const count = Number.isInteger(limit) ? Math.max(1, Math.min(10, limit)) : 5;
  const url = new URL(NTRS_SEARCH_ENDPOINT);
  url.searchParams.set("q", text);
  url.searchParams.set("page.size", String(count));
  url.searchParams.set("sort.field", "published");
  url.searchParams.set("sort.order", "desc");
  return url.toString();
}

function ntrsText(value, max = 1200) {
  return typeof value === "string" ? value.replace(/\\s+/g, " ").trim().slice(0, max) : null;
}

export function normalizeNtrsCitations(payload, limit = 5) {
  const count = Number.isInteger(limit) ? Math.max(1, Math.min(10, limit)) : 5;
  const rows = Array.isArray(payload?.results) ? payload.results : [];
  return rows.slice(0, count).map(row => {
    const rawId = row?.id;
    const id = rawId === undefined || rawId === null ? "" : String(rawId).slice(0, 80);
    if (!id) return null;
    const authorRows = Array.isArray(row?.authorAffiliations) ? row.authorAffiliations : [];
    const authors = [...new Set(authorRows.map(item => ntrsText(item?.meta?.author?.name, 160)).filter(Boolean))].slice(0, 8);
    const publications = Array.isArray(row?.publications) ? row.publications : [];
    const publicationDate = publications.map(item => ntrsText(item?.publicationDate, 80)).find(Boolean) || null;
    const center = row?.center && typeof row.center === "object" ? row.center : {};
    const reportNumbers = [
      ntrsText(row?.reportNumber, 120),
      ...(Array.isArray(row?.otherReportNumbers) ? row.otherReportNumbers.slice(0, 5).map(item => ntrsText(item, 120)) : [])
    ].filter(Boolean);
    return {
      id,
      title: ntrsText(row?.title, 500),
      abstract: ntrsText(row?.abstract, 1200),
      sti_type: ntrsText(row?.stiType, 100),
      sti_type_details: ntrsText(row?.stiTypeDetails, 160),
      publication_date: publicationDate,
      distribution_date: ntrsText(row?.distributionDate, 80),
      record_created: ntrsText(row?.created, 80),
      distribution: ntrsText(row?.distribution, 60),
      disseminated: ntrsText(row?.disseminated, 60),
      center_code: ntrsText(center?.code, 40),
      center_name: ntrsText(center?.name, 180),
      subject_categories: Array.isArray(row?.subjectCategories) ? row.subjectCategories.slice(0, 8).map(item => ntrsText(item, 120)).filter(Boolean) : [],
      authors,
      report_numbers: [...new Set(reportNumbers)],
      citation_url: "https://ntrs.nasa.gov/citations/" + encodeURIComponent(id)
    };
  }).filter(Boolean);
}

const USGS_PLANETARY_STAC_BASE = "https://stac.astrogeology.usgs.gov/api";

export function buildUsgsStacCollectionsUrl() {
  return USGS_PLANETARY_STAC_BASE + "/collections";
}

export function buildUsgsStacSearchUrl({ collectionId, limit = 5 } = {}) {
  const id = String(collectionId || "");
  if (!/^[A-Za-z0-9._-]{2,100}$/.test(id)) {
    throw new Error("A valid USGS planetary STAC collection ID is required");
  }
  const url = new URL(USGS_PLANETARY_STAC_BASE + "/search");
  url.searchParams.set("collections", id);
  url.searchParams.set("limit", String(pdsLimit(limit)));
  return url.toString();
}

export function normalizeUsgsStacCollections(payload, targetBody = "Mars", keywords = "", limit = 5) {
  const rows = Array.isArray(payload?.collections) ? payload.collections : [];
  const bodyTerms = targetBody === "Moon" ? ["moon", "lunar"] : targetBody === "Mars" ? ["mars"] : ["moon", "lunar", "mars"];
  const terms = tokens(keywords);
  return rows.map(collection => {
    const id = String(collection?.id || "");
    const title = String(collection?.title || "");
    const description = String(collection?.description || "");
    const haystack = (id + " " + title + " " + description + " " + (collection?.keywords || []).join(" ")).toLowerCase();
    const bodyMatch = bodyTerms.some(term => haystack.includes(term));
    const score = terms.reduce((sum, term) => sum + (haystack.includes(term) ? 1 : 0), 0);
    return { id, title, description, license: collection?.license || null, keywords: Array.isArray(collection?.keywords) ? collection.keywords.slice(0, 12) : [], body_match: bodyMatch, keyword_match_score: score };
  }).filter(collection => collection.id && collection.body_match)
    .sort((a, b) => b.keyword_match_score - a.keyword_match_score || a.id.localeCompare(b.id))
    .slice(0, pdsLimit(limit));
}

export function normalizeUsgsStacSearchResponse(payload, limit = 5) {
  const features = Array.isArray(payload?.features) ? payload.features : [];
  return features.slice(0, pdsLimit(limit)).map(feature => {
    const properties = feature?.properties || {};
    const projectedEpsg = properties["proj:epsg"];
    return {
      id: String(feature?.id || "").slice(0, 240),
      collection: String(feature?.collection || "").slice(0, 160),
      bbox: Array.isArray(feature?.bbox) ? feature.bbox.slice(0, 6).map(Number).filter(Number.isFinite) : null,
      geometry_type: feature?.geometry?.type || null,
      datetime: properties.datetime || null,
      start_datetime: properties.start_datetime || null,
      end_datetime: properties.end_datetime || null,
      platform: properties.platform || null,
      instruments: Array.isArray(properties.instruments) ? properties.instruments.slice(0, 8) : [],
      gsd_m: Number.isFinite(Number(properties.gsd)) ? Number(properties.gsd) : null,
      projection_epsg: projectedEpsg ?? null,
      cloud_cover_percent: Number.isFinite(Number(properties["eo:cloud_cover"])) ? Number(properties["eo:cloud_cover"]) : null,
      processing_level: properties["processing:level"] || null,
      asset_keys: Object.keys(feature?.assets || {}).slice(0, 20)
    };
  }).filter(feature => feature.id);
}
