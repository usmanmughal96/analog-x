(function(){
"use strict";
var $=function(id){return document.getElementById(id);};
var state={manifest:null,catalog:null,scenario:null,selected:new Set(),completed:new Set(),started:false,startedAt:null,taskEvents:[],incidentLog:[],currentIncident:null,sequence:[]};
function esc(v){return String(v==null?"":v).replace(/[&<>"']/g,function(c){return({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]);});}
function safeEvidenceHref(value){
var raw=String(value||'').trim();
if(raw.startsWith('./')&&/^[A-Za-z0-9_./-]+$/.test(raw)&&!raw.split('/').includes('..'))return raw;
if(raw.startsWith('https://')&&/^[A-Za-z0-9.-]+(?:\/[A-Za-z0-9_./?&=%#:+-]*)?$/.test(raw.slice(8)))return raw;
return '';
}
function renderScenarioEvidence(){
var panel=$('scenarioEvidencePanel'),grid=$('scenarioEvidenceCards'),count=$('scenarioEvidenceCount');
if(!panel||!grid||!count)return;
var sources=state.scenario&&Array.isArray(state.scenario.evidence_sources)?state.scenario.evidence_sources:[];
panel.hidden=sources.length===0;
count.textContent=sources.length+' source'+(sources.length===1?'':'s');
grid.innerHTML=sources.map(function(source){
var artifacts=Array.isArray(source.local_artifacts)?source.local_artifacts:[];
var links=artifacts.map(function(path){var href=safeEvidenceHref(path);return href?'<a href="'+esc(href)+'" target="_blank" rel="noopener">Open local evidence</a>':'';}).filter(Boolean);
var external=safeEvidenceHref(source.source_url);
if(external)links.push('<a href="'+esc(external)+'" target="_blank" rel="noopener">Open source product</a>');
return '<article class="mission-evidence"><span class="evidence-class">'+esc(source.evidence_class||'Source evidence')+'</span><h3>'+esc(source.title)+'</h3><p class="evidence-product">'+esc(source.source_product||'')+'</p><p><b>Spatial support</b><br>'+esc(source.spatial_support||'Not stated')+'</p><p><b>Supports</b><br>'+esc(source.what_it_supports||'Not stated')+'</p><p class="evidence-limit"><b>Does not support</b><br>'+esc(source.what_it_does_not_support||'Not stated')+'</p><div class="evidence-links">'+links.join('')+'</div></article>';
}).join('');
}
function scenario(){return state.manifest.scenarios.find(function(s){return s.id===$("scenario").value;})||state.manifest.scenarios[0];}
function selectedTasks(){var ids=state.selected;return state.sequence.filter(function(t){return ids.has(t.id);});}
function load(){
Promise.all([
fetch("./data/crewops/scenario_manifest.json",{cache:"no-store"}).then(function(r){if(!r.ok)throw new Error("Scenario manifest could not be loaded");return r.json();}),
fetch("./data/agents/candidate_catalog.json",{cache:"no-store"}).then(function(r){if(!r.ok)throw new Error("Candidate catalogue unavailable");return r.json();}).catch(function(){return null;})
]).then(function(values){
state.manifest=values[0];state.catalog=values[1];
var select=$("scenario");select.innerHTML=state.manifest.scenarios.map(function(s){return '<option value="'+esc(s.id)+'">'+esc(s.title)+'</option>';}).join("");
populateCandidateSites();
select.addEventListener("change",changeScenario);
$("candidateSite").addEventListener("change",function(){renderCandidateEvidence(true);});
$("timeBudget").addEventListener("change",renderAll);$("start").addEventListener("click",start);$("reorder").addEventListener("click",reorder);$("incident").addEventListener("click",injectIncident);$("export").addEventListener("click",exportDebrief);
changeScenario();
}).catch(function(e){$("scenarioScope").textContent="Unable to load the versioned rehearsal scenarios: "+e.message;});
}
function selectedCandidate(){
var id=$("candidateSite").value;
return state.catalog&&Array.isArray(state.catalog.candidate_sites)?state.catalog.candidate_sites.find(function(site){return site.id===id;})||null:null;
}
function populateCandidateSites(){
var select=$("candidateSite");
if(!state.catalog||!Array.isArray(state.catalog.candidate_sites)){select.disabled=true;$("candidateEvidence").textContent="Candidate catalogue unavailable. You can still run an unlinked generic tabletop rehearsal.";return;}
select.innerHTML='<option value="">Unlinked tabletop scenario</option>'+state.catalog.candidate_sites.map(function(site){
return '<option value="'+esc(site.id)+'">'+esc(site.name)+' · '+esc(site.country||"")+'</option>';
}).join("");
}
function renderCandidateEvidence(syncContext){
var site=selectedCandidate(),node=$("candidateEvidence");
if(!site){
node.innerHTML="<b>No candidate linked</b><p>This is a generic tabletop scenario. No Earth candidate, access approval or field observation is implied.</p>";
if(syncContext&&state.scenario)$("siteContext").value=state.scenario.default_training_context;
return;
}
var mission=(site.mission_targets||[]).join(", ")||"Not specified";
var tags=(site.environment_tags||[]).join(" · ")||"No environment tags supplied";
var tasks=(site.rehearsal_tasks||[]);
var evidence=site.evidence_status||{};
var evidenceKeys=Object.keys(evidence).slice(0,4);
var evidenceHtml=evidenceKeys.map(function(key){return "<li><b>"+esc(key.replace(/_/g," "))+"</b>: "+esc(evidence[key])+"</li>";}).join("");
node.innerHTML="<b>"+esc(site.name)+" · "+esc(site.country)+"</b><p>Catalogue status: <strong>"+esc(site.candidate_status||"unspecified")+"</strong> · Target context: "+esc(mission)+"</p><p>"+esc(tags)+"</p>"+(tasks.length?"<p><b>Documented rehearsal context (advisory only)</b></p><ul>"+tasks.map(function(t){return "<li>"+esc(t)+"</li>";}).join("")+"</ul>":"")+(evidenceHtml?"<p><b>Catalogue evidence notes</b></p><ul>"+evidenceHtml+"</ul>":"")+"<p class=\"site-warning\">Candidate research lead only. This selection does not verify site access, permits, safety, field conditions, material properties or planetary analog transferability. It is not a field observation.</p>";
if(syncContext)$("siteContext").value=site.name+" · candidate research lead selected for tabletop rehearsal only";
}
function renderCommunicationProfile(){
var profile=state.scenario.communications_profile;
var panel=$("communicationProfilePanel");
if(!profile){panel.hidden=true;return;}
var oneWay=Number(profile.exercise_one_way_delay_minutes);
var range=profile.nasa_reference_one_way_delay_minutes||{};
panel.hidden=false;
$("commsOneWay").textContent=oneWay+" min";
$("commsRoundTrip").textContent=(oneWay*2)+" min";
$("commsRange").textContent=range.minimum+"–"+range.maximum+" min";
}
function changeScenario(){
state.scenario=scenario();state.sequence=state.scenario.tasks.slice();state.selected=new Set(state.sequence.map(function(t){return t.id;}));state.completed.clear();state.started=false;state.startedAt=null;state.taskEvents=[];state.incidentLog=[];state.currentIncident=null;
$("objective").value=state.scenario.default_objective;renderCandidateEvidence(true);renderScenarioEvidence();renderCommunicationProfile();
$("scenarioScope").textContent=state.scenario.scope_note; $("runState").textContent="NOT STARTED";$("incidentBox").hidden=true;$("export").disabled=true;renderAll();
}
function renderTasks(){
$("taskCount").textContent=state.selected.size+" of "+state.sequence.length+" tasks selected";
$("taskList").innerHTML=state.sequence.map(function(t){
var checked=state.selected.has(t.id),done=state.completed.has(t.id);
return '<article class="task"><input type="checkbox" data-task="'+esc(t.id)+'" '+(checked?"checked":"")+' '+(state.started?"disabled":"")+' aria-label="Include '+esc(t.title)+'"><div><h3>'+esc(t.title)+(done?' · complete':'')+'</h3><p>'+esc(t.purpose)+'</p><small>Role: '+esc(t.primary_role)+' · Tools: '+esc(t.tools.join(", "))+'</small></div><span class="minutes">'+Number(t.minutes)+' min</span></article>';
}).join("");
Array.prototype.forEach.call(document.querySelectorAll("[data-task]"),function(el){el.addEventListener("change",function(){if(el.checked)state.selected.add(el.dataset.task);else state.selected.delete(el.dataset.task);renderAll();});});
}
function renderBudget(){
var tasks=selectedTasks(),minutes=tasks.reduce(function(a,t){return a+Number(t.minutes);},0),budget=Number($("timeBudget").value),tools=[];
tasks.forEach(function(t){t.tools.forEach(function(x){if(tools.indexOf(x)<0)tools.push(x);});});
$("plannedMinutes").textContent=minutes;$("remainingMinutes").textContent=budget-minutes;$("toolCount").textContent=tools.length;
$("budgetBar").style.width=Math.min(100,minutes/budget*100)+"%";
$("budgetStatus").textContent=minutes>budget?"Over budget by "+(minutes-budget)+" minutes. Remove tasks or increase the rehearsal window.":minutes===budget?"The selected tasks exactly fill the time budget.":"Within time budget · "+(budget-minutes)+" minutes unallocated.";
$("budgetStatus").style.color=minutes>budget?"var(--red)":"var(--mint)";
$("toolList").innerHTML=tools.map(function(x){return "<span>"+esc(x)+"</span>";}).join("")||'<span>No tools selected</span>';
$("start").disabled=state.started||tasks.length===0||minutes>budget;
}
function renderTimeline(){
var tasks=selectedTasks(),elapsed=0;
if(!state.started){$("timeline").innerHTML='<p class="muted">Select tasks and start the rehearsal to activate the task log.</p>';return;}
$("timeline").innerHTML=tasks.map(function(t){
var start=elapsed,end=elapsed+Number(t.minutes);elapsed=end;var done=state.completed.has(t.id);
return '<div class="timeline-row '+(done?"done":"")+'"><span class="time">'+start+'–'+end+' min</span><div><b>'+esc(t.title)+'</b><small>'+esc(t.purpose)+'</small></div><button data-complete="'+esc(t.id)+'">'+(done?"Completed":"Mark complete")+'</button></div>';
}).join("");
Array.prototype.forEach.call(document.querySelectorAll("[data-complete]"),function(b){b.addEventListener("click",function(){var id=b.dataset.complete,wasDone=state.completed.has(id),now=new Date().toISOString();if(wasDone)state.completed.delete(id);else state.completed.add(id);state.taskEvents.push({task_id:id,action:wasDone?"marked_incomplete":"marked_complete",recorded_at_utc:now,elapsed_seconds:state.startedAt?Math.max(0,Math.round((Date.parse(now)-Date.parse(state.startedAt))/1000)):null});renderTimeline();renderDebrief();});});
$("runState").textContent=state.completed.size+"/"+tasks.length+" TASKS COMPLETE";
}
function renderDebrief(){
var tasks=selectedTasks().length,done=state.completed.size;
$("completionSummary").textContent=state.started?done+" of "+tasks+" selected tasks completed":"No rehearsal run yet";
$("completionDetail").textContent=state.started?(Math.round(done/Math.max(tasks,1)*100)+"% task completion in this tabletop run · "+state.incidentLog.length+" interruption(s) recorded. This is a rehearsal log, not a crew-proficiency score."):"Start the rehearsal, mark tasks complete and record interruptions to create a debrief.";
$("export").disabled=!state.started;
}
function renderAll(){renderTasks();renderBudget();renderTimeline();renderDebrief();}
function start(){state.started=true;state.startedAt=new Date().toISOString();state.completed.clear();state.taskEvents=[];state.incidentLog=[];renderAll();}
function reorder(){
if(state.started)return;
state.sequence.sort(function(a,b){return Number(b.priority)-Number(a.priority)||a.id.localeCompare(b.id);});
renderAll();
}
function injectIncident(){
if(!state.started){$("incidentBox").hidden=false;$("incidentBox").innerHTML="<h3>Start the rehearsal first</h3><p>Interruption cards are part of the tabletop exercise log.</p>";return;}
var pool=state.scenario.interruptions,incident=pool[state.incidentLog.length%pool.length];state.currentIncident=incident;
$("incidentBox").hidden=false;
$("incidentBox").innerHTML="<h3>"+esc(incident.title)+"</h3><p>"+esc(incident.description)+"</p><div class=\"choices\">"+incident.choices.map(function(c,i){return '<button data-choice="'+i+'">'+esc(c.label)+'</button>';}).join("")+"</div><p class=\"record\" id=\"incidentResult\">Choose how the simulated crew records or responds to this event. Use actual mission procedures only in authorized training.</p>";
Array.prototype.forEach.call(document.querySelectorAll("[data-choice]"),function(b){b.addEventListener("click",function(){
var choice=incident.choices[Number(b.dataset.choice)];
state.incidentLog.push({incident_id:incident.id,title:incident.title,selected_choice:choice.label,recorded_at_utc:new Date().toISOString(),reflection:choice.reflection});
$("incidentResult").textContent="Recorded: "+choice.label+" — "+choice.reflection;
Array.prototype.forEach.call(document.querySelectorAll("[data-choice]"),function(x){x.disabled=true;});
renderDebrief();
});});
}
function exportDebrief(){
var site=selectedCandidate();
var payload={schema_version:"1.0.0",project:"ANALOG-X CrewOps",record_type:"tabletop_rehearsal_debrief",simulation_only:true,not_flight_software:true,created_at_utc:new Date().toISOString(),rehearsal_started_at_utc:state.startedAt,task_events:state.taskEvents.slice(),scenario_id:state.scenario.id,scenario_title:state.scenario.title,target_body:state.scenario.target_body,training_context:$("siteContext").value,candidate_catalog_generated_at_utc:state.catalog?state.catalog.generated_at_utc||null:null,candidate_site:site?{id:site.id,name:site.name,country:site.country,candidate_status:site.candidate_status,mission_targets:site.mission_targets||[],environment_tags:site.environment_tags||[],rehearsal_tasks:site.rehearsal_tasks||[],evidence_status:site.evidence_status||{},non_transferable:site.non_transferable||[]}:null,scenario_evidence_sources:(state.scenario.evidence_sources||[]).map(function(source){return{id:source.id,title:source.title,evidence_class:source.evidence_class,source_product:source.source_product,local_artifacts:source.local_artifacts||[],source_url:source.source_url||null,spatial_support:source.spatial_support,what_it_supports:source.what_it_supports,what_it_does_not_support:source.what_it_does_not_support};}),candidate_site_interpretation:"A linked site is an ANALOG-X candidate research lead only. It does not imply site access, permits, safety, field verification, planetary analog validation or astronaut mission approval.",crew_configuration:$("crewConfig").value,science_objective:$("objective").value,time_budget_minutes:Number($("timeBudget").value),selected_tasks:selectedTasks().map(function(t){return{id:t.id,title:t.title,planned_minutes:t.minutes,completed:state.completed.has(t.id),tools:t.tools};}),completed_task_count:state.completed.size,planned_task_count:selectedTasks().length,interruption_log:state.incidentLog,lessons_learned:$("lessons").value,science_handover_packet:{packet_status:($("decisionEnvelope").value.trim()&&$("openScienceQuestions").value.trim())?"local_draft_ready_for_ground_review":"local_draft_incomplete",transmission_status:"not_transmitted",decision_envelope:$("decisionEnvelope").value.trim(),unresolved_science_questions:$("openScienceQuestions").value.trim(),communication_profile:state.scenario.communications_profile||null,task_completion_chronology:state.taskEvents.slice(),interruption_chronology:state.incidentLog.slice(),evidence_source_manifest:(state.scenario.evidence_sources||[]).map(function(source){return{id:source.id,title:source.title,source_url:source.source_url||null,what_it_supports:source.what_it_supports,what_it_does_not_support:source.what_it_does_not_support};}),open_review_request:"Review source-linked observations, uncertainty, declared decision envelope and unresolved science questions. This packet does not request or confer mission authorization."},interpretation_limit:"A tabletop rehearsal does not establish astronaut proficiency, EVA safety, mission readiness, scientific validity or operational approval."};
var blob=new Blob([JSON.stringify(payload,null,2)],{type:"application/json"}),url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download="analogx-crewops-debrief.json";a.click();URL.revokeObjectURL(url);
}
load();
})();