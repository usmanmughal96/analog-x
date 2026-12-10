(() => {
  "use strict";

  const $ = id => document.getElementById(id);
  const ENDPOINT_KEY = "analogx.space-intelligence.endpoint.v1";
  const SITE_NAMES = {
    chagai_small_playas: "Chagai small playas",
    hamun_i_mashkel: "Hamun-i-Mashkel",
    koh_i_sultan: "Koh-i-Sultan",
    hispar_glacier: "Hispar Glacier",
    dallol: "Dallol",
    atacama: "Atacama",
    mcmurdo: "McMurdo",
    haughton: "Haughton",
    iceland: "Iceland",
    death: "Death Valley"
  };

  let catalogue = null;
  let lastResult = null;
  let health = null;
  let busy = false;

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    }[char]));
  }

  function normaliseEndpoint(value) {
    const raw = String(value || "").trim().replace(/\/+$/, "");
    if (!raw) throw new Error("Enter the Worker base URL.");
    const url = new URL(raw);
    const local = ["localhost", "127.0.0.1"].includes(url.hostname);
    if (url.protocol !== "https:" && !local) throw new Error("Use an HTTPS Worker URL. Only localhost may use HTTP.");
    if (url.username || url.password || url.search || url.hash) throw new Error("Use a base URL only. Credentials, query strings and fragments are not accepted.");
    return url.origin + url.pathname.replace(/\/+$/, "");
  }

  async function loadJson(path) {
    const response = await fetch(path, { cache: "no-store", headers: { Accept: "application/json" } });
    if (!response.ok) throw new Error(path + " returned HTTP " + response.status);
    return response.json();
  }

  function setBusy(value) {
    busy = value;
    $("runButton").disabled = value;
    $("connectButton").disabled = value;
    $("runButton").textContent = value ? "RUNNING…" : "RUN " + modeButtonLabel();
  }

  function modeButtonLabel() {
    const mode = $("runMode").value;
    return mode === "offline" ? "OFFLINE EVIDENCE REVIEW" :
      mode === "standard" ? "STANDARD MISSION DIRECTOR" : "MULTI-AGENT AI COUNCIL";
  }

  function setStatus(text, kind = "neutral") {
    $("resultStatus").textContent = text;
    $("resultStatus").className = "mini-tag " + kind;
  }

  function selectedIds() {
    return [...document.querySelectorAll("#candidateList input:checked")].map(input => input.value).slice(0, 5);
  }

  function renderCandidates() {
    const list = catalogue?.candidate_sites || [];
    $("candidateList").innerHTML = list.map(site =>
      '<label class="candidate-pill"><input type="checkbox" value="' + escapeHtml(site.id) + '"><span>' +
      escapeHtml(SITE_NAMES[site.id] || site.name || site.id) + '</span></label>'
    ).join("");
  }

  function countByState(sources) {
    return (sources || []).reduce((counts, source) => {
      const key = source.state || "unknown";
      counts[key] = (counts[key] || 0) + 1;
      return counts;
    }, {});
  }

  function textReport(title, status, text) {
    return { title, status, text };
  }

  async function runOffline(input) {
    const paths = {
      sourceRegistry: "./data/source_registry.json",
      blindReview: "./data/validation/independent_analog_review_packet.json",
      atfa: "./data/validation/atfa_external_review_packet.json",
      labels: "./data/validation/independent_analog_labels.json",
      observations: "./data/field_validation/observations.json",
      rag: "./data/science_library/index.json",
      roman: "./data/mission_knowledge/roman_technical_reference.json",
      quantum: "./data/quantum/qaoa_initialization_seed_study_12seed_2026-12-09.json",
      reviewReadiness: "./data/validation/independent_review_release_readiness.json"
    };
    const loaded = await Promise.allSettled(Object.entries(paths).map(async ([key, path]) => [key, await loadJson(path)]));
    const data = {};
    const unavailable = [];
    loaded.forEach(result => {
      if (result.status === "fulfilled") data[result.value[0]] = result.value[1];
      else unavailable.push(String(result.reason?.message || result.reason));
    });

    const sites = (catalogue?.candidate_sites || []).filter(site =>
      !input.candidateIds.length || input.candidateIds.includes(site.id)
    );
    const target = input.target;
    const matches = sites.filter(site => (site.mission_targets || []).includes(target) || target === "Both");
    const earthText = matches.map(site =>
      "- " + (SITE_NAMES[site.id] || site.name) + " [" + site.candidate_status + "]\n" +
      "  Task tags: " + (site.rehearsal_tasks || []).join("; ") + "\n" +
      "  Hypothesis: " + (site.hypothesis || "Not supplied.") + "\n" +
      "  Known break: " + (site.non_transferable || []).join("; ")
    ).join("\n\n");

    const sourceCounts = countByState(data.sourceRegistry?.sources || []);
    const labelsCount = Array.isArray(data.labels?.labels) ? data.labels.labels.length : Number(data.labels?.labels?.count || 0);
    const fieldCount = Array.isArray(data.observations?.observations) ? data.observations.observations.length : Number(data.observations?.observations?.count || 0);
    const blindCount = data.blindReview?.sampling?.cases_per_target ? data.blindReview.sampling.cases_per_target * 2 : (data.blindReview?.cases?.length || 0);
    const atfaCount = data.atfa?.case_count || (Array.isArray(data.atfa?.cases) ? data.atfa.cases.length : 0);
    const reviewCount = data.atfa?.review_summary?.reviews_received || 0;
    const qa = data.reviewReadiness?.readiness || {};
    const romanCount = data.roman?.source_count || 0;
    const ragChunks = data.rag?.chunk_count || 0;
    const qaoa = data.quantum?.summary || data.quantum || {};
    const init = qaoa.initialization_summary || {};
    const fixed = init.fixed || {};
    const random = init.seeded_random || {};

    const earth = textReport(
      "Earth Analog and Process Scientist",
      matches.length ? "deterministic evidence scan" : "no selected candidates for this target",
      "This offline role matches the requested target against the curated candidate inventory and exposes documented process hypotheses. It does not score or declare an analog.\n\n" +
      (earthText || "No candidate in the current selected subset declares this mission target.\n") +
      "\n\nSelected candidate records: " + matches.length + ". Global catalogue records: " + (catalogue?.candidate_sites?.length || 0) + "."
    );

    const planetarySources = (data.sourceRegistry?.sources || []).filter(source => {
      const q = (source.name + " " + source.data_type + " " + source.coverage).toLowerCase();
      return target === "Both" ? /moon|lunar|mars|mola|diviner|lola|mgs/.test(q) :
        target === "Moon" ? /moon|lunar|diviner|lola/.test(q) : /mars|mola|mgs|ctx|hi.?rise/.test(q);
    });
    const planetary = textReport(
      "Moon and Mars Domain Scientist",
      planetarySources.length ? "source-registry products located" : "no matching source records",
      "Target-specific product records are listed below. Their registry evidence states and limitations are preserved; this is not a new scientific calculation.\n\n" +
      planetarySources.map(source => "- " + source.name + " [" + source.state + "]\n  " + (source.resolution || "Support not specified") + "\n  Limits: " + (source.limitations || []).slice(0, 3).join("; ")).join("\n\n") +
      "\n\nMission-date SPICE illumination still requires an operator-declared UTC window. Diviner PRP is model-derived thermal context, not an in-situ ice measurement."
    );

    const evidence = textReport(
      "Evidence Quality and Uncertainty Auditor",
      "deterministic provenance and readiness audit",
      "Source registry: " + (data.sourceRegistry?.sources?.length || 0) + " records; state counts: " + JSON.stringify(sourceCounts) + ".\n" +
      "Science Library: " + ragChunks + " versioned BM25 chunks across " + (data.rag?.sources?.length || 0) + " approved documents. Retrieval relevance is not evidence strength.\n" +
      "Roman mission engineering catalogue: " + romanCount + " commit-pinned entries, all reference_only.\n" +
      "Blind terrain review packet: " + blindCount + " cases prepared. ATFA experiment review: " + atfaCount + " cases; decisions received: " + reviewCount + ".\n" +
      "Independent binary labels: " + labelsCount + ". Project field observations: " + fieldCount + ".\n" +
      "External reviewer invitations allowed: " + String(qa.external_invitations_allowed ?? "unknown") + ". Owner notice complete: " + String(qa.owner_notice_complete ?? "unknown") + ".\n" +
      "Unresolved governance fields: " + (data.reviewReadiness?.owner_notice?.unresolved_fields || []).join(", ") + ".\n" +
      "QAOA fixed initialisation exact recoveries: " + (fixed.exact_energy_recovered_runs ?? "n/a") + "/" + (fixed.seed_count ?? "n/a") +
      "; seeded-random: " + (random.exact_energy_recovered_runs ?? "n/a") + "/" + (random.seed_count ?? "n/a") +
      ". One synthetic finite input; no IBM QPU job or quantum-advantage claim."
    );

    const skeptic = textReport(
      "Skeptic / Red-Team Checklist",
      "deterministic guardrail pass · not an LLM reviewer",
      [
        "Do not describe candidate proximity or task overlap as a validated planetary analog.",
        "Do not infer mineralogy, brine or ice accessibility from Sentinel-2 indices.",
        "Do not treat catalogue metadata, RGB browse products or Roman engineering references as planetary surface measurements.",
        "No independent labels, reviewer decisions or project physical field observations are present in the current ledgers.",
        "The five owner-controlled reviewer notice fields remain unresolved; external invitations must remain blocked.",
        "No mission-date SPICE run is possible without a declared UTC interval.",
        "The quantum result is an ideal local statevector experiment on one synthetic four-candidate input, not QPU performance."
      ].join("\n")
    );

    const decision = textReport(
      "Offline Mission Director",
      "deterministic synthesis · 0 LLM calls",
      "This run did not call a language model. It assembled reproducible role reports from the current local evidence files.\n\n" +
      "The selected question is: " + input.question + "\nTarget: " + target + ". Objective: " + input.objective + ".\n" +
      "There are " + matches.length + " selected candidate records matching the declared target. This is a task-research shortlist only.\n" +
      "Primary next evidence gates: permitted field observations with calibrated instruments; external expert decisions after the reviewer notice is completed; mission-window SPICE calculation after a declared UTC interval; source-specific lunar/Mars uncertainty review."
    );

    return {
      ok: true,
      mode: "offline-deterministic",
      orchestration_mode: "offline",
      model_calls: 0,
      question: input.question,
      mission_target: target,
      objective: input.objective,
      candidates: sites.map(site => site.id),
      agents: [earth, planetary, evidence, skeptic, decision],
      unavailable_inputs: unavailable,
      disclaimer: "Offline deterministic report, not an LLM simulation, independent expert review or mission approval."
    };
  }

  function renderCards(agents) {
    $("resultCards").innerHTML = (agents || []).map(agent =>
      '<article class="result-card"><h3>' + escapeHtml(agent.title || agent.name || agent.agent || "Council report") +
      '</h3><span class="small-status">' + escapeHtml(agent.status || "reported") +
      '</span><p>' + escapeHtml(agent.text || agent.analysis || "") + '</p></article>'
    ).join("");
  }

  function renderCloudResult(result, mode) {
    $("resultSummary").textContent = result.analysis || result.error || "The provider returned no final analysis. Inspect the trace and partial role reports.";
    const cards = [];
    if (Array.isArray(result.agents)) {
      result.agents.forEach(agent => cards.push({
        title: agent.agent || "Deterministic evidence report",
        status: agent.status || "prepared",
        text: agent.result ? JSON.stringify(agent.result, null, 2) : ""
      }));
    }
    if (result.council) {
      (result.council.specialist_reports || []).forEach(agent => cards.push({
        title: agent.name || agent.role,
        status: agent.status,
        text: agent.analysis || ""
      }));
      if (result.council.skeptic_report) cards.push({
        title: "Skeptic / Red Team",
        status: result.council.skeptic_report.status,
        text: result.council.skeptic_report.analysis
      });
      cards.push({
        title: "Council execution",
        status: result.council.status || result.status,
        text: "Model: " + (result.council.model || result.model || "n/a") +
          "\nCalls used: " + (result.council.calls_used ?? "n/a") + "/" + (result.council.maximum_model_calls ?? "n/a") +
          "\nModel diversity: " + (result.council.model_diversity || "not provided") +
          "\nSynthesis performed: " + String(result.council.synthesis_performed) +
          "\nHuman review required: " + String(result.council.human_review_required)
      });
    }
    renderCards(cards);
    const calls = result.council?.calls_used ?? (result.model_usage ? 2 : "not reported");
    $("traceText").textContent = JSON.stringify({
      mode,
      orchestration_mode: result.orchestration_mode,
      model: result.model,
      calls_used: calls,
      mission_reference_status: result.mission_reference_status,
      tool_trace: result.tool_trace || [],
      data_generated_at_utc: result.data_generated_at_utc || null,
      agents: result.agents || [],
      council: result.council || null,
      disclaimer: result.disclaimer || null
    }, null, 2);
    $("resultSummary").textContent += "\n\nCloud status: " + (result.status || "completed") +
      ". Model: " + (result.model || "not reported") +
      ". Calls used: " + calls + ".";
  }

  async function run() {
    if (busy) return;
    const input = {
      question: $("question").value.trim(),
      target: $("target").value,
      objective: $("objective").value,
      evidenceMode: $("evidenceMode").value,
      mode: $("runMode").value,
      candidateIds: selectedIds()
    };
    if (input.question.length < 8 || input.question.length > 800) {
      setStatus("QUESTION LENGTH INVALID", "error");
      $("resultSummary").textContent = "Use a research question between 8 and 800 characters.";
      return;
    }
    setBusy(true);
    setStatus("RUNNING", "neutral");
    $("resultSummary").textContent = "Preparing the selected execution path…";
    $("resultCards").innerHTML = "";
    try {
      let result;
      if (input.mode === "offline") {
        result = await runOffline(input);
        renderCards(result.agents);
        $("resultSummary").textContent = result.agents.at(-1).text;
        $("traceText").textContent = JSON.stringify({
          mode: result.mode,
          model_calls: 0,
          candidates: result.candidates,
          unavailable_inputs: result.unavailable_inputs,
          disclaimer: result.disclaimer
        }, null, 2);
        setStatus("OFFLINE / 0 LLM CALLS", "success");
      } else {
        const base = normaliseEndpoint($("endpoint").value);
        if (!health) await connect();
        const route = input.mode === "council" ? "/council" : "/analyze";
        const response = await fetch(base + route, {
          method: "POST",
          mode: "cors",
          headers: { "Content-Type": "application/json", Accept: "application/json" },
          body: JSON.stringify({
            question: input.question,
            mission_target: input.target,
            objective: input.objective,
            evidence_mode: input.evidenceMode,
            orchestration_mode: input.mode,
            candidate_ids: input.candidateIds
          })
        });
        result = await response.json();
        if (!response.ok || !result.ok) throw new Error(result.detail || result.error || ("Worker returned HTTP " + response.status));
        renderCloudResult(result, input.mode);
        setStatus(input.mode === "council" ? "AI COUNCIL / 5-CALL BUDGET" : "STANDARD CLOUD DIRECTOR", "success");
      }
      lastResult = {
        schema_version: "1.0.0",
        project: "ANALOG-X",
        created_at_utc: new Date().toISOString(),
        request: input,
        result
      };
      $("exportButton").disabled = false;
    } catch (error) {
      health = null;
      $("resultSummary").textContent = "The selected execution mode failed: " + String(error.message || error) +
        "\n\nNo automatic switch to a paid provider or a different mode was attempted. The offline deterministic mode remains separately available.";
      $("traceText").textContent = JSON.stringify({ error: String(error.stack || error), selected_mode: input.mode }, null, 2);
      setStatus("EXECUTION FAILED / NO FALLBACK", "error");
    } finally {
      setBusy(false);
      $("runButton").textContent = "RUN " + modeButtonLabel();
    }
  }

  async function connect() {
    const base = normaliseEndpoint($("endpoint").value);
    $("healthResult").textContent = "Testing " + base + "/health …";
    const response = await fetch(base + "/health", { method: "GET", mode: "cors", headers: { Accept: "application/json" } });
    const payload = await response.json();
    if (!response.ok || !payload.ok) throw new Error(payload.error || ("Worker health returned HTTP " + response.status));
    health = payload;
    localStorage.setItem(ENDPOINT_KEY, base);
    $("providerStatus").textContent = payload.council_enabled ? "CONNECTED / COUNCIL ENABLED" : "CONNECTED / STANDARD ONLY";
    $("providerStatus").className = "mini-tag success";
    $("healthResult").textContent = "Connected · " + payload.service + " · model " + (payload.model || "unknown") +
      " · version " + (payload.version || "unknown") +
      " · Council enabled: " + String(payload.council_enabled) +
      " · max Council calls: " + (payload.council_max_model_calls ?? "n/a") +
      ". Provider quotas and pricing apply.";
    return payload;
  }

  function exportReport() {
    if (!lastResult) return;
    const blob = new Blob([JSON.stringify(lastResult, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "ANALOG-X_Space_Intelligence_Report.json";
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1200);
  }

  async function boot() {
    $("endpoint").value = localStorage.getItem(ENDPOINT_KEY) || "";
    try {
      catalogue = await loadJson("./data/agents/candidate_catalog.json");
      renderCandidates();
    } catch (error) {
      $("candidateList").textContent = "Candidate catalogue unavailable: " + String(error.message || error);
    }
    $("runMode").addEventListener("change", () => {
      $("runButton").textContent = "RUN " + modeButtonLabel();
      $("runNote").textContent = $("runMode").value === "offline"
        ? "Offline mode reads local, versioned project data. It does not call a language model or simulate model output."
        : $("runMode").value === "standard"
          ? "Standard mode uses the existing tool-using Mission Director. Up to two cloud model calls; provider quota applies."
          : "Council mode uses three parallel specialist calls, one skeptic and one synthesis call. Up to five calls on the same underlying model; provider quota applies.";
    });
    $("runButton").addEventListener("click", run);
    $("connectButton").addEventListener("click", async () => {
      if (busy) return;
      try {
        setBusy(true);
        await connect();
      } catch (error) {
        health = null;
        $("providerStatus").textContent = "NOT CONNECTED";
        $("providerStatus").className = "mini-tag error";
        $("healthResult").textContent = "Connection failed: " + String(error.message || error);
      } finally {
        setBusy(false);
        $("runButton").textContent = "RUN " + modeButtonLabel();
      }
    });
    $("exportButton").addEventListener("click", exportReport);
    $("runButton").textContent = "RUN " + modeButtonLabel();
  }

  boot();
})();