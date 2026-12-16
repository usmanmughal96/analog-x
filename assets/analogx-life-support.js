(function(){
"use strict";
var $=function(id){return document.getElementById(id);};
var catalogue=null;
var esc=function(value){return String(value==null?"":value).replace(/[&<>"']/g,function(c){return({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]);});};
function safeUrl(value){
 var raw=String(value||"").trim();
 if(/^https:\/\/osdr\.nasa\.gov\//i.test(raw))return raw;
 if(/^https:\/\/doi\.org\//i.test(raw))return raw;
 return "";
}
function evidenceKind(study){
 var value=String(study.relation_type||"");
 if(value.indexOf("ground")>=0||value.indexOf("earth_habitat")>=0)return "ground";
 if(value.indexOf("suborbital")>=0)return "suborbital";
 return "spaceflight";
}
function inventoryBadge(study){
 var inventory=study.file_inventory||{};
 if(inventory.state==="complete"&&inventory.pagination_complete)return "API file inventory complete · "+Number(inventory.file_records_extracted||0)+" files indexed";
 if(inventory.state==="unavailable")return "File inventory unavailable";
 if(inventory.state)return "Inventory "+String(inventory.state).replace(/_/g," ");
 return "Live API inventory pending";
}
function card(study){
 var targets=Array.isArray(study.mission_relevance)?study.mission_relevance:[];
 var assays=Array.isArray(study.assay_topics)?study.assay_topics:[];
 var tags=Array.isArray(study.thematic_tags)?study.thematic_tags:[];
 var inventory=study.file_inventory||{};
 var files=Array.isArray(inventory.files)?inventory.files:[];
 var official=safeUrl(study.official_url);
 var meta=safeUrl(study.metadata_api_url);
 var fileApi=safeUrl(study.files_api_url);
 var doi=safeUrl(study.doi?"https://doi.org/"+study.doi:"");
 var type=evidenceKind(study);
 var typeLabel=type==="ground"?"Ground / Earth analogue":(type==="suborbital"?"Suborbital":"Spaceflight");
 var links=[];
 if(official)links.push('<a href="'+esc(official)+'" target="_blank" rel="noopener">NASA study record</a>');
 if(meta)links.push('<a href="'+esc(meta)+'" target="_blank" rel="noopener">Metadata API</a>');
 if(fileApi)links.push('<a href="'+esc(fileApi)+'" target="_blank" rel="noopener">Files API</a>');
 if(doi)links.push('<a href="'+esc(doi)+'" target="_blank" rel="noopener">DOI</a>');
 var filesHtml=files.slice(0,4).map(function(file){return '<li>'+esc(file.file_name||"Unnamed file")+'</li>';}).join("");
 return '<article class="study" data-targets="'+esc(targets.join(","))+'" data-kind="'+type+'" data-search="'+esc([study.accession,study.title,study.organism,study.study_setting,study.relevance_summary,tags.join(" "),assays.join(" ")].join(" ").toLowerCase())+'">'+
 '<div class="studyhead"><div><div class="accession">'+esc(study.accession)+(study.gene_lab_id?" · "+esc(study.gene_lab_id):"")+'</div><h3>'+esc(study.title)+'</h3></div><span class="status">'+esc(typeLabel)+'</span></div>'+
 '<div class="tagrow">'+targets.map(function(t){return '<span class="tag green">'+esc(t)+'</span>';}).join("")+tags.slice(0,4).map(function(t){return '<span class="tag">'+esc(t.replace(/-/g," "))+'</span>';}).join("")+'</div>'+
 '<p><b>Study context</b><br>'+esc(study.study_setting||"Context to verify from the NASA study record")+'</p>'+
 '<p>'+esc(study.relevance_summary||"Source-linked study record for further review.")+'</p>'+
 '<div class="cols"><div class="detail"><h4>What it can support</h4><p>'+esc(study.what_it_supports||"A bounded experiment-design reference.")+'</p></div><div class="detail"><h4>Does not establish</h4><p>'+esc(study.what_it_does_not_support||"Planetary crop viability or mission safety.")+'</p></div></div>'+
 '<div class="detail"><h4>Assay and data context</h4><p>'+esc(assays.length?assays.join(" · "):"Assay labels pending API verification")+'</p><p class="api">'+esc(inventoryBadge(study))+'</p>'+
 (files.length?'<ul>'+filesHtml+'</ul>':'')+'</div>'+
 '<div class="links">'+links.join("")+'</div></article>';
}
function render(){
 var studies=Array.isArray(catalogue.studies)?catalogue.studies:[];
 var target=$("target").value,kind=$("kind").value,query=$("search").value.trim().toLowerCase();
 var visible=studies.filter(function(study){
  var targets=Array.isArray(study.mission_relevance)?study.mission_relevance:[];
  return (target==="all"||targets.indexOf(target)>=0)&&(kind==="all"||evidenceKind(study)===kind)&&(!query||[study.accession,study.title,study.organism,study.study_setting,study.relevance_summary,(study.thematic_tags||[]).join(" "),(study.assay_topics||[]).join(" ")].join(" ").toLowerCase().indexOf(query)>=0);
 });
 $("studies").innerHTML=visible.length?visible.map(card).join(""):'<div class="empty">No studies match these filters.</div>';
}
function setSummary(catalog){
 var studies=Array.isArray(catalog.studies)?catalog.studies:[];
 var metadata=Number(catalog.metadata_success_count||0);
 var inventories=Number(catalog.file_inventory_complete_count||0);
 var fileTotal=studies.reduce(function(sum,s){return sum+Number((s.file_inventory||{}).file_records_extracted||0);},0);
 $("studyCount").textContent=studies.length;
 $("metadataCount").textContent=metadata?metadata+"/"+studies.length:"Pending";
 $("fileCount").textContent=inventories?fileTotal.toLocaleString()+" indexed":"Pending";
 var state=String(catalog.catalogue_state||"curated_seed_pending_live_osdr_api_refresh");
 var badge=$("catalogueStatus");
 if(state==="complete_metadata_inventory"){badge.textContent="NASA API metadata + file inventory verified";badge.className="status ready";}
 else if(state==="partial_metadata_inventory"){badge.textContent="Partial API inventory · review coverage";badge.className="status partial";}
 else{badge.textContent="Curated seed · live API refresh pending";badge.className="status partial";}
 $("inventoryNote").textContent=state==="complete_metadata_inventory"
  ?"NASA metadata and paginated file-list responses were retrieved and checksummed. Raw API responses are preserved in data/osdr/life_support_api_raw.json.gz; raw science files remain on NASA OSDR."
  :"This page is showing the curated five-study shortlist. Live API metadata/file counts are not yet available or have not passed completeness checks; use the official OSDR links for the current record.";
}
function load(){
 Promise.all([
  fetch("./data/osdr/life_support_studies.json",{cache:"no-store"}).then(function(r){if(!r.ok)throw new Error("No generated API snapshot");return r.json();}),
  fetch("./data/osdr/life_support_study_seed.json",{cache:"no-store"}).then(function(r){if(!r.ok)throw new Error("No curated seed catalogue");return r.json();})
 ]).then(function(values){catalogue=values[0];if(!Array.isArray(catalogue.studies)||!catalogue.studies.length)throw new Error("Generated catalogue contained no studies");})
 .catch(function(){return fetch("./data/osdr/life_support_study_seed.json").then(function(r){if(!r.ok)throw new Error("OSDR seed unavailable");return r.json();}).then(function(seed){catalogue=seed;});})
 .then(function(){setSummary(catalogue);render();})
 .catch(function(error){$("studies").innerHTML='<div class="empty">OSDR seed catalogue could not be loaded. Open <a href="https://osdr.nasa.gov/bio/repo/">NASA OSDR</a> directly. '+esc(error.message)+'</div>';});
}
["search","target","kind"].forEach(function(id){$(id).addEventListener(id==="search"?"input":"change",function(){if(catalogue)render();});});
load();
})();