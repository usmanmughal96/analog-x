(function(){
"use strict";
var $=function(id){return document.getElementById(id);};
var state={file:null,image:null,annotations:[],pending:null,objectUrl:null,taskManifest:null};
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
var file=state.file,license=$("license").value;
digest(file).then(function(hash){
var record={schema_version:"1.0.0",project:"ANALOG-X Analog Scouts",record_type:"provisional_citizen_science_image_annotation",official_nasa_project:false,created_at_utc:new Date().toISOString(),target_body_or_environment:$("body").value,task_id:$("task").value,source:{dataset_or_accession_id:$("sourceId").value.trim()||null,title:$("sourceTitle").value.trim()||null,url:$("sourceUrl").value.trim()||null,acquired_date:$("acquired").value||null,license_status:license,file_name:file.name,mime_type:file.type,size_bytes:file.size,sha256:hash},image_not_embedded:true,annotations:state.annotations.map(function(a){return Object.assign({},a);}),observer_notes:$("notes").value,quality_control:{independent_replicates_received:1,consensus_status:"not_established",expert_adjudication_status:"not_reviewed",source_rights_status:license==="unknown"||license==="restricted"?"provisional_do_not_redistribute":"declared_by_contributor_not_independently_verified"},interpretation_limit:"Volunteer annotations are provisional observations. They are not scientific labels, expert classifications or planetary analog validation. Keep original imagery, rights evidence and independent reviews separate."};
download("analog-scouts-"+Date.now()+".json",record);
});
}
$("task").addEventListener("change",function(){refreshLabels();});
$("imageFile").addEventListener("change",function(){loadFile(this.files&&this.files[0]);});
$("undo").addEventListener("click",function(){state.annotations.pop();state.pending=null;draw();update();});
$("clear").addEventListener("click",function(){state.annotations=[];state.pending=null;draw();update();});
$("export").addEventListener("click",exportRecord);
$("reset").addEventListener("click",function(){state.annotations=[];state.pending=null;state.file=null;state.image=null;if(state.objectUrl)URL.revokeObjectURL(state.objectUrl);state.objectUrl=null;$("imageFile").value="";setStatus("imageStatus","No image loaded · maximum 20 MB");draw();update();});
["sourceId","sourceTitle","sourceUrl","license","body","acquired"].forEach(function(id){$(id).addEventListener("change",update);$(id).addEventListener("input",update);});
refreshLabels();draw();update();
})();