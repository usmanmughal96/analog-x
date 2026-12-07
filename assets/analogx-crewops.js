(function(){
"use strict";
var $=function(id){return document.getElementById(id);};
var state={manifest:null,scenario:null,selected:new Set(),completed:new Set(),started:false,startedAt:null,taskEvents:[],incidentLog:[],currentIncident:null,sequence:[]};
function esc(v){return String(v==null?"":v).replace(/[&<>"']/g,function(c){return({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]);});}
function scenario(){return state.manifest.scenarios.find(function(s){return s.id===$("scenario").value;})||state.manifest.scenarios[0];}
function selectedTasks(){var ids=state.selected;return state.sequence.filter(function(t){return ids.has(t.id);});}
function load(){
fetch("./data/crewops/scenario_manifest.json",{cache:"no-store"}).then(function(r){if(!r.ok)throw new Error("Scenario manifest could not be loaded");return r.json();}).then(function(m){
state.manifest=m;var select=$("scenario");select.innerHTML=m.scenarios.map(function(s){return '<option value="'+esc(s.id)+'">'+esc(s.title)+'</option>';}).join("");
select.addEventListener("change",changeScenario);$("timeBudget").addEventListener("change",renderAll);$("start").addEventListener("click",start);$("reorder").addEventListener("click",reorder);$("incident").addEventListener("click",injectIncident);$("export").addEventListener("click",exportDebrief);
changeScenario();
}).catch(function(e){$("scenarioScope").textContent="Unable to load the versioned rehearsal scenarios: "+e.message;});
}
function changeScenario(){
state.scenario=scenario();state.sequence=state.scenario.tasks.slice();state.selected=new Set(state.sequence.map(function(t){return t.id;}));state.completed.clear();state.started=false;state.startedAt=null;state.taskEvents=[];state.incidentLog=[];state.currentIncident=null;
$("objective").value=state.scenario.default_objective;$("siteContext").value=state.scenario.default_training_context;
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
var payload={schema_version:"1.0.0",project:"ANALOG-X CrewOps",record_type:"tabletop_rehearsal_debrief",simulation_only:true,not_flight_software:true,created_at_utc:new Date().toISOString(),rehearsal_started_at_utc:state.startedAt,task_events:state.taskEvents.slice(),scenario_id:state.scenario.id,scenario_title:state.scenario.title,target_body:state.scenario.target_body,training_context:$("siteContext").value,crew_configuration:$("crewConfig").value,science_objective:$("objective").value,time_budget_minutes:Number($("timeBudget").value),selected_tasks:selectedTasks().map(function(t){return{id:t.id,title:t.title,planned_minutes:t.minutes,completed:state.completed.has(t.id),tools:t.tools};}),completed_task_count:state.completed.size,planned_task_count:selectedTasks().length,interruption_log:state.incidentLog,lessons_learned:$("lessons").value,interpretation_limit:"A tabletop rehearsal does not establish astronaut proficiency, EVA safety, mission readiness, scientific validity or operational approval."};
var blob=new Blob([JSON.stringify(payload,null,2)],{type:"application/json"}),url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download="analogx-crewops-debrief.json";a.click();URL.revokeObjectURL(url);
}
load();
})();