(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const MAX_CANDIDATES = 5;
  const OBJECTIVE_HINTS = {
    playa: ["playa", "evaporite", "salt", "sediment", "paleolake"],
    volcanic: ["volcanic", "outcrop", "alteration", "lava", "tuff"],
    cryosphere: ["ice", "snow", "glacier", "cryosphere", "debris"],
    terrain: ["terrain", "morphology", "slope", "relief", "traverse"]
  };
  let endpoint = "";
  let connectedHealth = null;
  let catalog = null;

  function setText(id, value) {
    const el = $(id);
    if (el) el.textContent = String(value ?? "");
  }

  function setStatus(message, state = "neutral") {
    const status = $("axAgentStatus");
    if (!status) return;
    status.textContent = message;
    status.dataset.state = state;
    status.style.color = state === "error" ? "#f19a9a" : state === "success" ? "#9ee4ca" : "#a9c2ce";
  }

  function formatContext(value) {
    if (value === null || value === undefined) return "not available";
    if (typeof value === "number" && Number.isFinite(value)) return Number(value.toFixed(3)).toString();
    return String(value);
  }

  function selectedCandidateIds() {
    const selected = [...document.querySelectorAll("#axAgentCandidates input[type=checkbox]:checked")]
      .map(input => input.value);
    return selected.slice(0, MAX_CANDIDATES);
  }

  function renderCandidates() {
    const host = $("axAgentCandidates");
    if (!host || !catalog) return;
    host.replaceChildren();
    (catalog.candidate_sites || []).forEach((site, index) => {
      const label = document.createElement("label");
      label.className = "axCandidate";
      label.style.cursor = "pointer";
      const check = document.createElement("input");
      check.type = "checkbox";
      check.value = site.id;
      check.checked = ["chagai_small_playas", "hamun_i_mashkel", "koh_i_sultan", "hispar_glacier"].includes(site.id);
      check.setAttribute("aria-label", "Select " + site.name);
      check.addEventListener("change", () => {
        const checked = [...host.querySelectorAll("input[type=checkbox]:checked")];
        if (checked.length > MAX_CANDIDATES) {
          check.checked = false;
          setStatus("Select no more than five candidates.", "error");
        } else {
          const names = checked.map(input => catalog.candidate_sites.find(row => row.id === input.value)?.name).filter(Boolean);
          setStatus(names.length ? names.length + " candidate(s) selected for cloud context." : "No cloud candidates selected; the server will use its default Pakistan reference set.", "neutral");
        }
      });
      const name = document.createElement("span");
      name.textContent = site.name;
      const meta = document.createElement("small");
      meta.textContent = site.country + " · " + site.discovery_tier.replaceAll("_", " ");
      label.append(check, name, meta);
      host.append(label);
    });
    setStatus("Candidate catalogue ready · select up to five.", "success");
  }

  async function loadCandidateCatalogue() {
    try {
      const response = await fetch("./data/agents/candidate_catalog.json", { cache: "no-cache" });
      if (!response.ok) throw new Error("Candidate catalogue HTTP " + response.status);
      catalog = await response.json();
      renderCandidates();
    } catch (error) {
      setStatus("Candidate catalogue unavailable: " + error.message, "error");
      const host = $("axAgentCandidates");
      if (host) host.textContent = "Bundled candidate catalogue could not be loaded. The cloud agent may still use its default selection.";
    }
  }

  function normalizeEndpoint() {
    const raw = String($("axAgentEndpoint")?.value || "").trim().replace(/\/+$/, "");
    if (!raw) throw new Error("Paste the deployed Cloudflare Worker base URL first.");
    const parsed = new URL(raw);
    if (!["https:", "http:"].includes(parsed.protocol)) throw new Error("Worker endpoint must use HTTP or HTTPS.");
    if (parsed.pathname !== "" && parsed.pathname !== "/") throw new Error("Paste the Worker base URL only, without /analyze or /health.");
    return parsed.origin;
  }

  async function connectAndTest() {
    const button = $("axAgentConnect");
    if (button) button.disabled = true;
    setStatus("Checking the Worker health endpoint…", "neutral");
    try {
      endpoint = normalizeEndpoint();
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 12000);
      let response;
      try {
        response = await fetch(endpoint + "/health", {
          method: "GET",
          headers: { "Accept": "application/json" },
          signal: controller.signal,
          mode: "cors"
        });
      } finally {
        clearTimeout(timer);
      }
      if (!response.ok) throw new Error("Health endpoint returned HTTP " + response.status);
      const health = await response.json();
      if (!health.ok) throw new Error("Worker did not report a healthy status.");
      connectedHealth = health;
      try { localStorage.setItem("analogx-agent-worker-endpoint", endpoint); } catch {}
      const mode = health.ai_enabled ? "hosted LLM enabled" : "data Scout only; LLM binding unavailable";
      setStatus("Connected · " + mode + " · " + (health.model || "model not reported") + " · API v" + (health.version || "unknown"), health.ai_enabled ? "success" : "error");
      const run = $("axAgentRunCloud");
      if (run) run.disabled = !health.ai_enabled;
      const pill = $("axAgentModeStatus");
      if (pill) {
        pill.textContent = health.ai_enabled ? "CLOUD WORKER CONNECTED" : "SCOUT ONLY";
        pill.className = "statuspill " + (health.ai_enabled ? "blue" : "gold");
      }
      return health;
    } catch (error) {
      connectedHealth = null;
      endpoint = "";
      const run = $("axAgentRunCloud");
      if (run) run.disabled = true;
      const msg = error.name === "AbortError" ? "Worker health check timed out." : error.message;
      setStatus("Not connected · " + msg, "error");
      const pill = $("axAgentModeStatus");
      if (pill) {
        pill.textContent = "LOCAL MODE READY";
        pill.className = "statuspill gold";
      }
      throw error;
    } finally {
      if (button) button.disabled = false;
    }
  }

  function objectiveText() {
    const select = $("axAgentObjective");
    return select?.selectedOptions?.[0]?.textContent || "mission-specific field rehearsal";
  }

  function renderTrace(payload) {
    const trace = $("axAgentTraceText");
    if (!trace) return;
    const compact = {
      mode: payload.mode,
      model: payload.model,
      run_manifest: payload.run_manifest,
      agents: payload.agents,
      tool_trace: payload.tool_trace,
      parallel_specialist_reviews: payload.parallel_specialist_reviews,
      citation_audit: payload.citation_audit,
      data_generated_at_utc: payload.data_generated_at_utc
    };
    trace.textContent = JSON.stringify(compact, null, 2);
  }

  function renderAnalysis(payload) {
    const output = $("axAgentOutput");
    if (output) output.textContent = payload.analysis || "The model returned no analysis text.";
    renderTrace(payload);
    const status = $("axAgentOutputStatus");
    if (status) {
      status.textContent = payload.orchestration_mode === "deep" ? "DEEP REVIEW" : "STANDARD REVIEW";
      status.className = "statuspill " + (payload.citation_audit?.status === "unmatched_urls_need_human_check" ? "gold" : "blue");
    }
    const audit = payload.citation_audit?.status;
    const reviewCount = (payload.parallel_specialist_reviews || []).filter(row => row.status === "advisory_response").length;
    const modelCalls = payload.run_manifest?.budgets?.model_calls_completed ?? payload.model_calls ?? "unknown";
    setStatus("Completed · " + modelCalls + " model call(s) · " + reviewCount + " parallel review(s) · citation audit: " + (audit || "not returned") + ". Human review remains required.", "success");
  }

  async function runCloudAnalysis() {
    if (!endpoint || !connectedHealth?.ai_enabled) {
      setStatus("Connect and test a Worker with its LLM binding enabled before running cloud analysis.", "error");
      return;
    }
    const question = String($("axAgentQuestion")?.value || "").trim();
    if (question.length < 8 || question.length > 800) {
      setStatus("The research question must contain 8–800 characters.", "error");
      return;
    }
    const selected = selectedCandidateIds();
    const orchestrationMode = $("axAgentOrchestrationMode")?.value === "deep" ? "deep" : "standard";
    const payload = {
      question,
      mission_target: $("axAgentMission")?.value || "Mars",
      objective: objectiveText(),
      evidence_mode: $("axAgentEvidenceMode")?.value === "exploratory" ? "exploratory" : "strict",
      orchestration_mode: orchestrationMode,
      candidate_ids: selected
    };
    const button = $("axAgentRunCloud");
    if (button) button.disabled = true;
    setStatus(orchestrationMode === "deep" ? "Running three role-specialist reviews in parallel, then reconciling evidence… This uses up to five model calls." : "Running bounded Mission Director analysis…", "neutral");
    try {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), orchestrationMode === "deep" ? 90000 : 60000);
      let response;
      try {
        response = await fetch(endpoint + "/analyze", {
          method: "POST",
          headers: { "Content-Type": "application/json", "Accept": "application/json" },
          body: JSON.stringify(payload),
          mode: "cors",
          signal: controller.signal
        });
      } finally {
        clearTimeout(timer);
      }
      const result = await response.json();
      if (!response.ok || !result.ok) throw new Error(result.detail || result.error || "Worker analysis failed with HTTP " + response.status);
      renderAnalysis(result);
    } catch (error) {
      const message = error.name === "AbortError" ? "Analysis timed out. No result was confirmed." : error.message;
      setStatus("Cloud analysis failed · " + message + " · Offline evidence review remains available.", "error");
      const status = $("axAgentOutputStatus");
      if (status) {
        status.textContent = "ANALYSIS FAILED";
        status.className = "statuspill gold";
      }
    } finally {
      if (button) button.disabled = !(connectedHealth?.ai_enabled);
    }
  }

  function localEvidenceReview() {
    if (!catalog) {
      setStatus("The offline candidate catalogue has not loaded yet.", "error");
      return;
    }
    const target = $("axAgentMission")?.value || "Mars";
    const objective = $("axAgentObjective")?.value || "playa";
    const hints = OBJECTIVE_HINTS[objective] || [];
    const selected = selectedCandidateIds();
    let sites = (catalog.candidate_sites || []).filter(site =>
      target === "Both"
        ? ["Moon", "Mars"].some(body => (site.mission_targets || []).includes(body))
        : (site.mission_targets || []).includes(target)
    );
    if (selected.length) sites = sites.filter(site => selected.includes(site.id));
    if (!sites.length) {
      setStatus("No candidates match this target and selection. Select at least one eligible candidate.", "error");
      return;
    }
    const scored = sites.map(site => {
      const text = [...(site.environment_tags || []), ...(site.rehearsal_tasks || []), site.hypothesis || ""].join(" ").toLowerCase();
      const matched = hints.filter(term => text.includes(term));
      return { site, matched };
    }).sort((a, b) => b.matched.length - a.matched.length || a.site.name.localeCompare(b.site.name));
    const lines = [
      "DETERMINISTIC OFFLINE EVIDENCE REVIEW",
      "This is a rule-based evidence summary, not an LLM response, model prediction, field validation or calibrated analog score.",
      "",
      "Target: " + target + (target === "Both" ? " (Moon and Mars tags are reported per site; they are not combined into one analogue judgment)" : ""),
      "Experiment objective: " + objectiveText(),
      "Candidates inspected: " + scored.length,
      "Objective phrase matches are simple keyword overlap, not probability or validation.",
      ""
    ];
    for (const { site, matched } of scored) {
      const context = site.measured_context || {};
      const terrain = context.terrain || {};
      const s2 = context.sentinel2_scene || {};
      lines.push(site.name + " [" + site.discovery_tier.replaceAll("_", " ") + "]");
      lines.push("  Mission targets: " + (site.mission_targets || []).join(", "));
      lines.push("  Objective terms matched: " + (matched.join(", ") || "none"));
      lines.push("  Candidate state: " + site.candidate_status);
      lines.push("  Mission tasks: " + (site.rehearsal_tasks || []).join("; "));
      lines.push("  NASA POWER: " + (site.evidence_status?.nasa_power || "not recorded"));
      lines.push("  Sentinel-2: " + (site.evidence_status?.sentinel2 || "not recorded"));
      lines.push("  Terrain support: " + (terrain.analysis_support_m ? terrain.analysis_support_m + " m" : "not recorded") +
        (Number.isFinite(terrain.p90_slope_deg) ? " · P90 slope " + formatContext(terrain.p90_slope_deg) + "°" : ""));
      lines.push("  Spectral sample: " + (s2.datetime || "no scene date") +
        (Number.isFinite(s2.valid_pixel_count) ? " · " + s2.valid_pixel_count + " valid pixels" : ""));
      lines.push("  Historical hypothesis: " + site.hypothesis);
      lines.push("  Known transfer breaks: " + (site.non_transferable || []).join("; "));
      lines.push("  Field validation: " + (site.evidence_status?.field_validation || "required"));
      for (const source of site.source_references || []) {
        lines.push("  Source: " + source.title + " · " + source.url);
      }
      lines.push("");
    }
    lines.push("NEXT MEASUREMENTS");
    lines.push("Use the Field Operations Planner and equipment/method matrix. GNSS, sampling, grain-size lab work, mineralogy, biocrust, roughness, moisture/temperature and repeat calibration remain uncollected until permitted field observations are imported.");
    lines.push("No site is upgraded to a confirmed planetary analog by this offline report.");
    const output = $("axAgentOutput");
    if (output) output.textContent = lines.join("\n");
    const trace = $("axAgentTraceText");
    if (trace) trace.textContent = JSON.stringify({
      mode: "deterministic_offline_evidence_review",
      candidates: scored.map(row => ({ id: row.site.id, matched_objective_terms: row.matched })),
      source: "./data/agents/candidate_catalog.json",
      llm_called: false,
      model_inference: false,
      physical_field_observations_created: false
    }, null, 2);
    const pill = $("axAgentOutputStatus");
    if (pill) {
      pill.textContent = "OFFLINE REVIEW";
      pill.className = "statuspill blue";
    }
    setStatus("Offline evidence review complete · rule-based, no LLM or API call.", "success");
  }

  function bind() {
    $("axAgentConnect")?.addEventListener("click", () => connectAndTest().catch(() => {}));
    $("axAgentRunCloud")?.addEventListener("click", runCloudAnalysis);
    $("axAgentRunLocal")?.addEventListener("click", localEvidenceReview);
    $("axAgentExport")?.addEventListener("click", () => {
      const content = $("axAgentOutput")?.textContent || "";
      if (!content.trim()) {
        setStatus("Run an offline or cloud review before exporting.", "error");
        return;
      }
      const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "ANALOG-X_Mission_Evidence_Brief.txt";
      link.click();
      URL.revokeObjectURL(url);
      setStatus("Evidence brief exported. Verify the run trace and sources before use.", "success");
    });
    $("axAgentOrchestrationMode")?.addEventListener("change", event => {
      if (event.target.value === "deep") {
        setStatus("Deep mode uses up to five hosted model calls, including three concurrent role reviews. Check account quota before public use.", "neutral");
      }
    });
  }

  async function init() {
    bind();
    try {
      const savedEndpoint = localStorage.getItem("analogx-agent-worker-endpoint");
      if (savedEndpoint && $("axAgentEndpoint")) $("axAgentEndpoint").value = savedEndpoint;
    } catch {}
    await loadCandidateCatalogue();
    const runButton = $("axAgentRunCloud");
    if (runButton) runButton.disabled = true;
    setStatus("Local evidence engine ready · Cloudflare endpoint not yet connected.", "neutral");
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init, { once: true });
  else init();
})();
