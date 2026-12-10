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
      const unique = new Set(tokens(JSON.stringify(record)));
      const score = terms.reduce((sum, token) => sum + (unique.has(token) ? 1 : 0), 0);
      if (score > 0) entries.push({ record, score });
    }
  }
  const ranked = entries.sort((a, b) => b.score - a.score || a.record.id.localeCompare(b.record.id))
    .slice(0, limit);
  return {
    status: ranked.length ? "catalogue_matches" : "no_catalogue_match",
    query,
    requested_target: target,
    total_catalogued_model_count: totalModelCount,
    matched_model_count: entries.length,
    results: ranked.map(({ record, score }) => ({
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
      selected_candidate_count: candidates.length
    },
    phases: [
      { id: "request_and_scope_gate", status: "completed", execution: "deterministic" },
      { id: "evidence_context_load", status: "completed", execution: "read_only" },
      { id: "specialist_analysis", status: "completed", execution: "deterministic_roles", agent_names: specialistNames },
      { id: "llm_tool_selection_and_synthesis", status: "completed", execution: "bounded_hosted_llm", model_calls: calls },
      { id: "citation_membership_audit", status: "completed", execution: "deterministic", semantic_truth_check: false },
      { id: "independent_human_review", status: "not_performed", execution: "human_required" }
    ],
    budgets: {
      maximum_selected_candidates: maxCandidates,
      maximum_tool_rounds: 1,
      maximum_tool_calls: 3,
      maximum_model_calls: 2,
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
