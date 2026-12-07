(function(){
"use strict";
var $=function(id){return document.getElementById(id);};
var state={file:null,image:null,annotations:[],pending:null,objectUrl:null,taskManifest:null,imported:[],reviewReport:null};
var canvas=$("imageCanvas"),ctx=canvas.getContext("2d");
var labels={
 aeolian:[["crestline","Bedform crestline"],["ripple_train","Ripple train"],["slip_face","Possible slip face"],["shadow_boundary","Shadow boundary"],["uncertain","Uncertain / cannot classify"]],
 surface_units:[["unit_boundary","Visible surface-unit boundary"],["texture_change","Texture change"],["albedo_boundary","Albedo boundary"],["uncertain","Uncertain / cannot classify"]],
 obstacle:[["boulder","Visible boulder"],["block_cluster","Block or clast cluster"],["crater_edge","Crater or depression edge"],["uncertain","Uncertain / cannot classify"]]
};
function esc(v){return String(v==null?"":v).replace(/[&<>"']/g,function(c){return({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]);});}
function setStatus(id,text){$(id).textContent=text;}
function refreshLabels(){var list=labels[$("task").value]||labels.aeolian;$("featureLabel").innerHTML=list.map(function(x){return '<option value="'+x[0]+'">'+x[1]+'</option>';}).join("");}
function draw(){
if(!state.image){ctx.clearRect(0,0,canvas.width,canvas.height);canvas.hidden=true;$("canvasPlaceholder").hidden=false;return;}
canvas.hidden=false;$("canvasPlaceholder").hidden=true;ctx.clearRect(0,0,canvas.width,canvas.height);ctx.drawImage(state.image,0,0,canvas.width,canvas.height);
ctx.lineWidth=Math.max(2,canvas.width/450);ctx.font="bold "+Math.max(12,canvas.width/65)+"px sans-serif";
state.annotations.forEach(function(a,i){ctx.strokeStyle="#70e4d0";ctx.fillStyle="#70e4d0";ctx.beginPath();
if(a.geometry==="point"){var px=a.coordinates[0][0]*canvas.width,py=a.coordinates[0][1]*canvas.height;ctx.arc(px,py,Math.max(5,canvas.width/100),0,Math.PI*2);ctx.fill();ctx.fillText(String(i+1),px+7,py-7);}
else{ctx.moveTo(a.coordinates[0][0]*canvas.width,a.coordinates[0][1]*canvas.height);ctx.lineTo(a.coordinates[1][0]*canvas.width,a.coordinates[1][1]*canvas.height);ctx.stroke();var mx=(a.coordinates[0][0]+a.coordinates[1][0])*canvas.width/2,my=(a.coordinates[0][1]+a.coordinates[1][1])*canvas.height/2;ctx.fillText(String(i+1),mx+5,my-5);}
});
if(state.pending){ctx.strokeStyle="#f0c879";ctx.beginPath();ctx.arc(state.pending.x*canvas.width,state.pending.y*canvas.height,Math.max(5,canvas.width/100),0,Math.PI*2);ctx.stroke();}
}
function update(){
$("annotationCount").textContent=state.annotations.length+" annotations";$("undo").disabled=state.annotations.length===0;$("clear").disabled=state.annotations.length===0;
$("export").disabled=!state.file||state.annotations.length===0;
$("sourceState").textContent=$("sourceId").value.trim()?"Source identifier supplied":"Not described";
$("licenseState").textContent=$("license").selectedOptions[0].textContent;
$("geometryState").textContent="Normalized image coordinates (0–1)";
setStatus("drawStatus",state.pending?"First endpoint recorded. Click the second endpoint to finish the line.":(state.file?"Click the image to add an annotation.":"No image loaded."));
}
function loadFile(file){
if(!file)return;
if(file.size>20*1024*1024){setStatus("imageStatus","Image exceeds the 20 MB pilot limit.");return;}
if(!/^image\/(png|jpeg|webp)$/.test(file.type)){setStatus("imageStatus","Unsupported image type.");return;}
var url=URL.createObjectURL(file),img=new Image();
img.onload=function(){
if(state.objectUrl)URL.revokeObjectURL(state.objectUrl);
state.objectUrl=url;state.file=file;state.image=img;state.annotations=[];state.pending=null;
var scale=Math.min(1,1800/img.naturalWidth,1200/img.naturalHeight);
canvas.width=Math.max(1,Math.round(img.naturalWidth*scale));canvas.height=Math.max(1,Math.round(img.naturalHeight*scale));
setStatus("imageStatus",file.name+" · "+Math.round(file.size/1024)+" KB · "+canvas.width+" × "+canvas.height);draw();update();
};
img.onerror=function(){URL.revokeObjectURL(url);setStatus("imageStatus","The selected image could not be decoded.");};
img.src=url;
}
function pointFromEvent(ev){var r=canvas.getBoundingClientRect();return{x:Math.max(0,Math.min(1,(ev.clientX-r.left)/r.width)),y:Math.max(0,Math.min(1,(ev.clientY-r.top)/r.height))};}
canvas.addEventListener("click",function(ev){
if(!state.image)return;var p=pointFromEvent(ev),mode=$("geometry").value;
if(mode==="point"){state.annotations.push(makeAnnotation("point",[ [p.x,p.y] ]));}
else if(!state.pending){state.pending=p;}
else{state.annotations.push(makeAnnotation("line",[[state.pending.x,state.pending.y],[p.x,p.y]]));state.pending=null;}
draw();update();
});
function makeAnnotation(geometry,coords){return{id:"AS-"+String(state.annotations.length+1).padStart(4,"0"),geometry:geometry,label:$("featureLabel").value,confidence:Number($("confidence").value),coordinates:coords,observed_at_utc:new Date().toISOString(),notes:""};}
function digest(file){if(!window.crypto||!crypto.subtle)return Promise.resolve(null);return file.arrayBuffer().then(function(b){return crypto.subtle.digest("SHA-256",b);}).then(function(hash){return Array.from(new Uint8Array(hash)).map(function(x){return x.toString(16).padStart(2,"0");}).join("");}).catch(function(){return null;});}
function download(name,body){var blob=new Blob([JSON.stringify(body,null,2)],{type:"application/json"}),url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download=name;a.click();URL.revokeObjectURL(url);}
function exportRecord(){
var file=state.file,license=$("license").value,contributorCode=$("contributorCode").value.trim(),campaignId=$("campaignId").value.trim();
var opaqueCode=/^[A-Za-z0-9_-]{1,40}$/;
if(contributorCode&&!opaqueCode.test(contributorCode)){setStatus("drawStatus","Use only the opaque study-issued contributor code (letters, numbers, underscore or hyphen; max 40 characters).");return;}
if(campaignId&&!opaqueCode.test(campaignId)){setStatus("drawStatus","Use only the opaque campaign code (letters, numbers, underscore or hyphen; max 40 characters).");return;}
digest(file).then(function(hash){
var record={schema_version:"1.0.0",project:"ANALOG-X Analog Scouts",record_type:"provisional_citizen_science_image_annotation",official_nasa_project:false,contribution_id:(window.crypto&&crypto.randomUUID)?crypto.randomUUID():("AS-"+Date.now()+"-"+Math.random().toString(16).slice(2)),created_at_utc:new Date().toISOString(),campaign_id:campaignId||null,contributor_code:contributorCode||null,target_body_or_environment:$("body").value,task_id:$("task").value,source:{dataset_or_accession_id:$("sourceId").value.trim()||null,title:$("sourceTitle").value.trim()||null,url:$("sourceUrl").value.trim()||null,acquired_date:$("acquired").value||null,license_status:license,mime_type:file.type,size_bytes:file.size,sha256:hash},image_not_embedded:true,annotations:state.annotations.map(function(a){return Object.assign({},a);}),observer_notes:$("notes").value,quality_control:{independent_replicates_received:1,consensus_status:"not_established",expert_adjudication_status:"not_reviewed",source_rights_status:license==="unknown"||license==="restricted"?"provisional_do_not_redistribute":"declared_by_contributor_not_independently_verified"},interpretation_limit:"Volunteer annotations are provisional observations. They are not scientific labels, expert classifications or planetary analog validation. Keep original imagery, rights evidence and independent reviews separate."};
download("analog-scouts-"+Date.now()+".json",record);
});
}

function reviewStatus(message){$("contributionImportStatus").textContent=message;}
function normalizeContribution(record,index){
 if(!record||record.schema_version!=="1.0.0"||record.record_type!=="provisional_citizen_science_image_annotation")throw new Error("File "+(index+1)+" is not an ANALOG-X annotation export.");
 if(!record.source||!record.source.sha256||!/^[a-f0-9]{64}$/i.test(record.source.sha256))throw new Error("File "+(index+1)+" has no valid source image SHA-256.");
 if(!Array.isArray(record.annotations)||!record.task_id||!record.target_body_or_environment)throw new Error("File "+(index+1)+" is missing annotations, task or target provenance.");
 record.annotations.forEach(function(a){
  if(!a||!["point","line"].includes(a.geometry)||!Array.isArray(a.coordinates)||!a.label)throw new Error("File "+(index+1)+" contains an invalid annotation.");
  if(a.geometry==="point"&&(!Array.isArray(a.coordinates[0])||a.coordinates[0].length!==2||!a.coordinates[0].every(Number.isFinite)))throw new Error("File "+(index+1)+" contains an invalid point.");
  if(a.geometry==="line"&&(!Array.isArray(a.coordinates[0])||!Array.isArray(a.coordinates[1])||!a.coordinates.every(function(p){return p.length===2&&p.every(Number.isFinite);})))throw new Error("File "+(index+1)+" contains an invalid line.");
 });
 return {record:record,response_id:record.contribution_id||("legacy-"+index),contributor_key:record.contributor_code?("code:"+record.contributor_code):("uncoded:"+index)};
}
function pointDistance(a,b){return Math.hypot(a[0]-b[0],a[1]-b[1]);}
function summarizeGroup(group,tolerance){
 var points=[],lines=0,labelCounts={},geometryCounts={point:0,line:0};
 group.responses.forEach(function(response){
  response.record.annotations.forEach(function(annotation){
   labelCounts[annotation.label]=(labelCounts[annotation.label]||0)+1;
   geometryCounts[annotation.geometry]=(geometryCounts[annotation.geometry]||0)+1;
   if(annotation.geometry==="line"){lines++;return;}
   var point=annotation.coordinates[0],best=null,bestDistance=Infinity;
   points.forEach(function(cluster){
    if(cluster.members.some(function(member){return member.contributor_key===response.contributor_key;}))return;
    var d=pointDistance(point,cluster.centroid);
    if(d<=tolerance&&d<bestDistance){best=cluster;bestDistance=d;}
   });
   if(!best){best={centroid:[point[0],point[1]],members:[]};points.push(best);}
   best.members.push({contributor_key:response.contributor_key,contributor_code:response.record.contributor_code||null,label:annotation.label,confidence:annotation.confidence,coordinates:point});
   var n=best.members.length;
   best.centroid=[best.members.reduce(function(sum,m){return sum+m.coordinates[0];},0)/n,best.members.reduce(function(sum,m){return sum+m.coordinates[1];},0)/n];
  });
 });
 var pointGroups=points.map(function(cluster){
  var votes={},codes=[];
  cluster.members.forEach(function(m){votes[m.label]=(votes[m.label]||0)+1;if(m.contributor_code&&codes.indexOf(m.contributor_code)<0)codes.push(m.contributor_code);});
  return {centroid_normalized:cluster.centroid,observation_count:cluster.members.length,coded_contributor_count:codes.length,label_votes:votes,labels_disagree:Object.keys(votes).length>1,observations:cluster.members.map(function(m){return{contributor_code:m.contributor_code,label:m.label,confidence:m.confidence,coordinates:m.coordinates};}),review_state:cluster.members.length>=2?"candidate_overlap_for_expert_review":"single_observation"};
 });
 return {campaign_id:group.campaign_id,target_body_or_environment:group.target,task_id:group.task,source_image_sha256:group.sha,source_dataset_or_accession_ids:group.source_ids,contribution_file_count:group.responses.length,coded_contributor_count:group.coded_contributors.length,uncoded_contribution_count:group.uncoded_count,duplicate_contributor_codes:group.duplicate_codes,annotation_count:group.responses.reduce(function(n,r){return n+r.record.annotations.length;},0),geometry_counts:geometryCounts,label_counts:labelCounts,point_proximity_tolerance_normalized_coordinate_distance:tolerance,candidate_point_proximity_groups:pointGroups,line_annotations_retained_unclustered:lines,interpretation_limit:"Point groups are heuristic normalized-image-coordinate proximity clusters with at most one observation per contributor code in each group. They are not object matching, validated agreement, expert adjudication or analog labels. Lines remain unclustered."};
}
function renderReview(){
 $("clearReview").disabled=state.imported.length===0;$("exportReview").disabled=!state.reviewReport;
 if(!state.reviewReport){$("contributionReport").innerHTML='<p class="muted">No validated contribution batch loaded.</p>';return;}
 $("contributionReport").innerHTML=state.reviewReport.groups.map(function(g,i){
  var labels=Object.keys(g.label_counts).sort().map(function(k){return "<span>"+esc(k)+": "+g.label_counts[k]+"</span>";}).join("");
  var overlap=g.candidate_point_proximity_groups.filter(function(c){return c.observation_count>=2;}).length;
  return '<article class="review-card"><b>Image batch '+(i+1)+' · '+esc(g.task_id)+' · '+esc(g.target_body_or_environment)+'</b><small>'+g.contribution_file_count+' contribution(s) · '+g.coded_contributor_count+' coded contributor(s) · '+g.uncoded_contribution_count+' uncoded response(s) · SHA-256 '+esc(g.source_image_sha256.slice(0,16))+'…</small><div class="review-pills">'+labels+'</div><p>'+g.annotation_count+' annotation(s) · '+overlap+' point group(s) with multiple observations · '+g.line_annotations_retained_unclustered+' line(s) retained unclustered.</p>'+(g.duplicate_contributor_codes.length?'<p class="review-warning">Duplicate codes: '+esc(g.duplicate_contributor_codes.join(", "))+'</p>':'')+(g.candidate_point_proximity_groups.some(function(x){return x.labels_disagree;})?'<p class="review-warning">Potential label disagreement detected. Preserve for adjudication.</p>':'')+'</article>';
 }).join("");
}
async function importContributionFiles(fileList){
 if(!fileList||!fileList.length)return;
 try{
  var additions=[],seen=new Set(state.imported.map(function(r){return r.response_id;}));
  for(var i=0;i<fileList.length;i++){
   var raw=JSON.parse(await fileList[i].text()),item=normalizeContribution(raw,state.imported.length+i);
   if(seen.has(item.response_id))throw new Error("Duplicate contribution ID detected.");
   seen.add(item.response_id);additions.push(item);
  }
  var all=state.imported.concat(additions),map=new Map();
  all.forEach(function(response){
   var r=response.record,key=[r.campaign_id||"unspecified-campaign",r.target_body_or_environment,r.task_id,r.source.sha256.toLowerCase()].join("|");
   if(!map.has(key))map.set(key,{campaign_id:r.campaign_id||null,target:r.target_body_or_environment,task:r.task_id,sha:r.source.sha256.toLowerCase(),source_ids:[],responses:[],coded_contributors:[],uncoded_count:0,duplicate_codes:[]});
   var g=map.get(key),sourceId=r.source.dataset_or_accession_id||null;
   if(sourceId&&g.source_ids.indexOf(sourceId)<0)g.source_ids.push(sourceId);
   g.responses.push(response);
   if(r.contributor_code){if(g.coded_contributors.indexOf(r.contributor_code)>=0){if(g.duplicate_codes.indexOf(r.contributor_code)<0)g.duplicate_codes.push(r.contributor_code);}else g.coded_contributors.push(r.contributor_code);}else g.uncoded_count++;
  });
  state.imported=all;
  var groups=Array.from(map.values()).map(function(g){return summarizeGroup(g,0.015);});
  state.reviewReport={schema_version:"1.0.0",project:"ANALOG-X Analog Scouts",report_type:"provisional_multi_contributor_annotation_comparison",created_at_utc:new Date().toISOString(),input_response_count:all.length,unique_contribution_file_count:new Set(all.map(function(r){return r.response_id;})).size,groups:groups,scientific_status:"provisional_descriptive_comparison_not_validated_consensus",interpretation_limit:"Coordinator-issued codes are pseudonyms, not verified identities. Uncoded responses cannot be counted as proven independent people. Proximity groups are heuristic and cannot be promoted to labels without preregistered evaluation and expert adjudication."};
  reviewStatus(all.length+" contribution file(s) loaded · "+groups.length+" image/task batch(es) · local only");renderReview();
 }catch(error){reviewStatus("Import stopped: "+error.message);}
}
function exportReview(){
 if(!state.reviewReport)return;
 var blob=new Blob([JSON.stringify(state.reviewReport,null,2)],{type:"application/json"}),url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download="analog-scouts-provisional-comparison.json";a.click();URL.revokeObjectURL(url);
}
$("contributionFiles").addEventListener("change",function(){importContributionFiles(this.files);this.value="";});
$("exportReview").addEventListener("click",exportReview);
$("clearReview").addEventListener("click",function(){state.imported=[];state.reviewReport=null;reviewStatus("Imported contributions cleared from this page.");renderReview();});

$("task").addEventListener("change",function(){refreshLabels();});
$("imageFile").addEventListener("change",function(){loadFile(this.files&&this.files[0]);});
$("undo").addEventListener("click",function(){state.annotations.pop();state.pending=null;draw();update();});
$("clear").addEventListener("click",function(){state.annotations=[];state.pending=null;draw();update();});
$("export").addEventListener("click",exportRecord);
$("reset").addEventListener("click",function(){state.annotations=[];state.pending=null;state.file=null;state.image=null;if(state.objectUrl)URL.revokeObjectURL(state.objectUrl);state.objectUrl=null;$("imageFile").value="";setStatus("imageStatus","No image loaded · maximum 20 MB");draw();update();});
["sourceId","sourceTitle","sourceUrl","license","body","acquired","campaignId","contributorCode"].forEach(function(id){$(id).addEventListener("change",update);$(id).addEventListener("input",update);});
refreshLabels();draw();update();
})();