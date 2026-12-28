#!/usr/bin/env python3
"""Download an explicit small NASA OSDR CSV subset and group byte-identical aliases."""
from __future__ import annotations
import hashlib,json,re,sys
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin,urlparse

ROOT=Path(__file__).resolve().parents[1]
SNAPSHOT_DIR=ROOT/"data/biology/osdr_challenge_api_snapshots"
OUTPUT_DIR=ROOT/"data/biology/osdr_challenge_downloads"
REPORT_PATH=ROOT/"data/biology/osdr_challenge_download_manifest.json"
BASE_URL="https://osdr.nasa.gov"
MAX_FILE_SIZE=100_000
MAX_TOTAL_BYTES=200_000
ALLOWLIST={
 "OSD-655":{
  "OSD-655_dictionary_DataDictionary_OSD-655.csv",
  "LSDS-63_InductivelyCoupledPlasmaOpticalEmissionSpectroscopy_Bunchek2024_ICPOES_TRANSFORMED.csv",
  "LSDS-63_Oxygen Radical Absorbance Capacity_Bunchek2024_ORAC_TRANSFORMED.csv",
  "LSDS-63_Phenolic_Content_Bunchek2024_TotalPhenolic_TRANSFORMED.csv",
  "OSD-655_sup_Veg-04A_B_Master Chem_csv format.csv",
  "OSD-655_sup_VEG-04-Flight-Mass.csv",
  "OSD-655_sup_VEG-04-GroundControl-Mass.csv",
  "OSD-655_sup_Veg-04-FlightWater.csv",
  "OSD-655_sup_VEG-04-GroundControlWater.csv",
 },
 "OSD-780":{
  "OSD-780_dictionary_DataDictionary_OSD-780.csv",
  "LSDS-128_Plate Count_Aerobic_Plate_Count_TRANSFORMED.csv",
  "LSDS-128_Plate Count_Yeast_Mold_Plate_Count_Transformed.csv",
 },
 "OSD-745":{
  "OSD-745_dictionary_DataDictionary_OSD-745.csv",
  "LSDS-109_Anthocyanin Content_Elemental-Phenolic-Anthocyanin-ORAC-VEG-01A.csv",
  "LSDS-109_Anthocyanin Content_Elemental-Phenolic-Anthocyanin-ORAC-VEG-01B.csv",
  "LSDS-109_Anthocyanin Content_Elemental-Phenolic-Anthocyanin-ORAC-VEG-03A.csv",
  "LSDS-109_Oxygen Radical Absorbance Capacity_Elemental-Phenolic-Anthocyanin-ORAC-VEG-01A.csv",
  "LSDS-109_Oxygen Radical Absorbance Capacity_Elemental-Phenolic-Anthocyanin-ORAC-VEG-01B.csv",
  "LSDS-109_Oxygen Radical Absorbance Capacity_Elemental-Phenolic-Anthocyanin-ORAC-VEG-03A.csv",
  "LSDS-109_Phenolic_Content_Elemental-Phenolic-Anthocyanin-ORAC-VEG-01A.csv",
  "LSDS-109_Phenolic_Content_Elemental-Phenolic-Anthocyanin-ORAC-VEG-01B.csv",
  "LSDS-109_Phenolic_Content_Elemental-Phenolic-Anthocyanin-ORAC-VEG-03A.csv",
  "LSDS-109_InductivelyCoupledPlasmaOpticalEmissionSpectroscopy_ICPOESpectroscopy_Elemental-Phenolic-Anthocyanin-ORAC-VEG-01A.csv",
  "LSDS-109_InductivelyCoupledPlasmaOpticalEmissionSpectroscopy_ICPOESpectroscopy_Elemental-Phenolic-Anthocyanin-ORAC-VEG-01B.csv",
  "LSDS-109_InductivelyCoupledPlasmaOpticalEmissionSpectroscopy_ICPOESpectroscopy_Elemental-Phenolic-Anthocyanin-ORAC-VEG-03A.csv",
 }
}
PAYLOAD_BY_FILE={
 "OSD-655_sup_Veg-04A_B_Master Chem_csv format.csv":"VEG-04A/VEG-04B; separate rows by Experiment",
 "OSD-655_sup_VEG-04-Flight-Mass.csv":"VEG-04 flight",
 "OSD-655_sup_VEG-04-GroundControl-Mass.csv":"VEG-04 ground control",
 "OSD-655_sup_Veg-04-FlightWater.csv":"VEG-04 flight",
 "OSD-655_sup_VEG-04-GroundControlWater.csv":"VEG-04 ground control",
}
class DownloadError(RuntimeError): pass

def sha256_bytes(data:bytes)->str:
 return hashlib.sha256(data).hexdigest()

def annotate_content_duplicates(files:list[dict[str,Any]])->dict[str,Any]:
 groups={}
 for record in files:
  digest=str(record.get("file_sha256") or "")
  if not re.fullmatch(r"[0-9a-f]{64}",digest):
   raise DownloadError(f"Missing/invalid SHA-256 for {record.get('file_name')}")
  groups.setdefault(digest,[]).append(record)
 duplicate_groups=[]
 duplicate_refs=0
 for digest,members in sorted(groups.items()):
  canonical=sorted(members,key=lambda r:(str(r.get("accession","")),str(r.get("file_name",""))))[0]
  for row in members:
   row["content_sha256_group"]=digest
   row["content_duplicate_group_size"]=len(members)
   row["is_duplicate_content_alias"]=row is not canonical
   row["canonical_content_reference"]=None if row is canonical else {
    "accession":canonical.get("accession"),"file_name":canonical.get("file_name")}
  if len(members)>1:
   duplicate_refs+=len(members)-1
   duplicate_groups.append({
    "file_sha256":digest,"reference_count":len(members),
    "canonical_reference":{"accession":canonical.get("accession"),"file_name":canonical.get("file_name")},
    "references":[{"accession":r.get("accession"),"file_name":r.get("file_name")} for r in members],
   })
 return {
  "unique_content_sha256_count":len(groups),
  "duplicate_file_reference_count":duplicate_refs,
  "duplicate_content_group_count":len(duplicate_groups),
  "duplicate_content_groups":duplicate_groups,
 }

def load_file_records(accession:str):
 snapshot=json.loads((SNAPSHOT_DIR/f"{accession}.json").read_text(encoding="utf-8"))
 if snapshot.get("files",{}).get("inventory_status")!="verified_file_inventory":
  raise DownloadError(f"{accession} file inventory is not verified")
 records=[];page_hashes=[]
 for page in snapshot.get("files",{}).get("pages",[]):
  digest=page.get("response_sha256")
  if not digest: raise DownloadError(f"{accession} page missing SHA-256")
  page_hashes.append(digest)
  payload=page.get("payload") or {}
  studies=payload.get("studies") if isinstance(payload,dict) else {}
  study=studies.get(accession) if isinstance(studies,dict) else None
  if isinstance(study,dict) and isinstance(study.get("study_files"),list):
   records.extend(study["study_files"])
 if len(records)!=snapshot["files"].get("declared_file_count"):
  raise DownloadError(f"{accession} file records do not match declared API count")
 metadata_sha=snapshot.get("metadata",{}).get("response_sha256")
 if not metadata_sha: raise DownloadError(f"{accession} metadata SHA-256 missing")
 return records,{"metadata_response_sha256":metadata_sha,"file_inventory_page_sha256":page_hashes,"declared_file_count":len(records)}

def select_records():
 selected=[];provenance={}
 for accession,wanted in ALLOWLIST.items():
  records,prov=load_file_records(accession);provenance[accession]=prov
  by_name={str(r.get("file_name")):r for r in records}
  missing=sorted(wanted-set(by_name))
  if missing: raise DownloadError(f"{accession} allow-list records missing: {missing}")
  for name in sorted(wanted):
   row=by_name[name]
   if row.get("restricted") not in (False,0,"false","False",None):
    raise DownloadError(f"Refusing restricted file {accession}/{name}")
   if row.get("visible") is not True: raise DownloadError(f"Refusing hidden/unverified-visible file {accession}/{name}")
   if not name.lower().endswith(".csv"): raise DownloadError(f"Refusing non-CSV file {name}")
   size=int(row.get("file_size") or 0)
   if size<=0 or size>MAX_FILE_SIZE: raise DownloadError(f"File size outside policy: {name} ({size})")
   selected.append((accession,row))
 return selected,provenance

def download_selected(session=None):
 if session is None:
  import requests
  session=requests.Session()
 selected,provenance=select_records()
 files=[];total=0
 retrieved=datetime.now(timezone.utc).replace(microsecond=0).isoformat()
 for accession,row in selected:
  name=str(row["file_name"]);remote=str(row["remote_url"])
  url=urljoin(BASE_URL,remote);parsed=urlparse(url)
  if parsed.scheme!="https" or parsed.hostname!="osdr.nasa.gov":
   raise DownloadError(f"Unexpected OSDR download host: {url}")
  response=session.get(url,headers={"Accept":"*/*","User-Agent":"ANALOG-X-OSDR-OpenScience-Client/1.0"},timeout=(10,120))
  response.raise_for_status();data=response.content;expected=int(row["file_size"])
  if len(data)!=expected: raise DownloadError(f"{name}: {len(data)} bytes; NASA inventory declares {expected}")
  if len(data)>MAX_FILE_SIZE or total+len(data)>MAX_TOTAL_BYTES: raise DownloadError(f"Download budget exceeded at {name}")
  destination=OUTPUT_DIR/accession/name;destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(data)
  digest=sha256_bytes(data);total+=len(data)
  files.append({
   "accession":accession,"file_name":name,"payload_hint":PAYLOAD_BY_FILE.get(name) or _payload_hint(name),
   "category":str(row.get("category") or "").strip(),"subcategory":str(row.get("subcategory") or "").strip(),
   "source_url":url,"remote_url":remote,"http_status":response.status_code,
   "declared_file_size_bytes":expected,"downloaded_bytes":len(data),"file_sha256":digest,
   "restricted":bool(row.get("restricted")),"visible":row.get("visible"),
   "repository_path":destination.relative_to(ROOT).as_posix(),
  })
 content_identity=annotate_content_duplicates(files)
 report={
  "schema_version":"1.1.0","project":"ANALOG-X NASA Data to Discovery processed-table pilot",
  "retrieved_at_utc":retrieved,"status":"downloaded_and_sha256_verified",
  "selected_studies":sorted(ALLOWLIST),"selected_file_count":len(files),"total_downloaded_bytes":total,
  **content_identity,"inventory_provenance":provenance,
  "policy":{
   "only_explicitly_allowlisted_files":True,"only_visible_nonrestricted_records":True,
   "tabular_formats_only":["csv"],"maximum_single_file_bytes":MAX_FILE_SIZE,"maximum_total_bytes":MAX_TOTAL_BYTES,
   "raw_fastq_bam_and_large_omics_archives_downloaded":False,"OSD_412_raw_16S_files_downloaded":False,
   "content_deduplication":"Retain source file references, but byte-identical SHA-256 aliases are not independent datasets or replications.",
  },
  "study_boundaries":{
   "OSD-655":"VEG-04 mizuna nutrition and supporting flight/ground mass/water tables; published study.",
   "OSD-780":"VEG-04 plant/hardware aerobic and yeast/mould plate-count assays; published study.",
   "OSD-745":"VEG-01A/01B/03A lettuce nutrition; each payload remains a separate block.",
   "OSD-412":"Metadata only; raw 16S FASTQ and amplicon processing excluded.",
  },
  "interpretation_limits":[
   "VEG-04 nutrition and plate-count outputs are published; reproducing the same single-study result is not a novel finding.",
   "Do not join files across payloads, assays, harvests, tissue or controls without protocol/sample evidence.",
   "OSD-655 master chemistry file spans VEG-04A/04B; split by source experiment/sample fields.",
   "OSD-745 multi-payload exports must remain payload-stratified.",
   "Byte-identical OSD-745 assay-named CSVs are aliases of combined-content tables, not independent assays.",
   "Plate counts measure culturable burden under assay methods, not pathogen detection or food-safety certification.",
   "No cross-study pooling, treatment effect, causal inference or new biological result is produced by acquisition.",
   "SHA-256 verifies downloaded bytes, not biological validity.",
  ],
  "files":files,
 }
 REPORT_PATH.parent.mkdir(parents=True,exist_ok=True)
 REPORT_PATH.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 print(json.dumps({
  "status":report["status"],"selected_file_count":report["selected_file_count"],
  "unique_content_sha256_count":report["unique_content_sha256_count"],
  "duplicate_file_reference_count":report["duplicate_file_reference_count"],
  "total_downloaded_bytes":report["total_downloaded_bytes"],
  "manifest":REPORT_PATH.relative_to(ROOT).as_posix(),
 },indent=2))
 return report

def _payload_hint(name:str)->str:
 match=re.search(r"VEG[-_ ]?0[134][A-Z]",name,re.IGNORECASE)
 return match.group(0) if match else "not_identified_from_file_name; check ISA metadata"

if __name__=="__main__":
 try: download_selected()
 except Exception as exc:
  print(f"OSDR D2D table download failed: {type(exc).__name__}: {exc}",file=sys.stderr);raise
