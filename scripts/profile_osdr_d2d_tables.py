#!/usr/bin/env python3
"""Profile CSV data records, blank placeholders, headers and duplicate file content."""
from __future__ import annotations
import csv,hashlib,json,math,statistics
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
from typing import Any

ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/"data/biology/osdr_challenge_download_manifest.json"
OUTPUT=ROOT/"data/biology/osdr_challenge_processed_data_profile.json"

def numeric(value:Any)->float|None:
 if value is None or isinstance(value,bool):return None
 try:v=float(str(value).strip().replace(",",""))
 except (TypeError,ValueError):return None
 return v if math.isfinite(v) else None

def identifier_like(name:str)->bool:
 key=name.strip().lower().replace(" ","_")
 return any(token in key for token in ("sample","subject","specimen","experiment","payload","harvest","treatment","organism_part","tissue","flight","control","plate","replicate","id","barcode"))

def normalise_headers(raw_headers:list[str|None])->tuple[list[str],list[dict[str,Any]]]:
 used=Counter();headers=[];audit=[]
 for index,raw in enumerate(raw_headers,start=1):
  original="" if raw is None else str(raw).strip()
  base=original or f"__unnamed_column_{index}"
  used[base]+=1
  name=base if used[base]==1 else f"{base}__duplicate_{used[base]}"
  headers.append(name)
  if name!=original:
   audit.append({"column_index_1based":index,"original_header":original,"normalized_header":name})
 return headers,audit

def profile_csv(path:Path)->dict[str,Any]:
 with path.open("r",encoding="utf-8-sig",newline="") as handle:
  sample=handle.read(4096);handle.seek(0)
  try:dialect=csv.Sniffer().sniff(sample,delimiters=",;\t")
  except csv.Error:dialect=csv.excel
  reader=csv.reader(handle,dialect=dialect)
  try:raw_headers=next(reader)
  except StopIteration:
   return {"format":"csv","physical_data_row_count":0,"row_count":0,"blank_placeholder_row_count":0,"column_count":0,"columns":[],"identifier_like_columns":[],"header_normalization":[]}
  headers,header_audit=normalise_headers(raw_headers)
  parsed=list(reader)
 physical=len(parsed);blank=0;rows=[]
 for raw in parsed:
  padded=list(raw[:len(headers)])
  if len(padded)<len(headers):padded.extend([""]*(len(headers)-len(padded)))
  if not any(str(v).strip() for v in padded):blank+=1;continue
  rows.append({headers[i]:str(padded[i]).strip() for i in range(len(headers))})
 columns=[]
 for name in headers:
  vals=[row.get(name,"") for row in rows]
  populated=[v for v in vals if v.strip()!=""]
  nums=[x for x in (numeric(v) for v in populated) if x is not None]
  distinct=Counter(populated)
  col={
   "name":name,"nonblank_count":len(populated),
   "missing_count":len(rows)-len(populated),
   "physical_missing_count":physical-len(populated),
   "distinct_count":len(distinct),
   "non_numeric_nonblank_count":len(populated)-len(nums),
   "identifier_like_name":identifier_like(name),
  }
  if populated and len(nums)/len(populated)>=.8:
   col["type"]="numeric_like"
   col["numeric_summary"]={
    "count":len(nums),"mean":round(statistics.fmean(nums),8) if nums else None,
    "median":round(statistics.median(nums),8) if nums else None,
    "minimum":min(nums) if nums else None,"maximum":max(nums) if nums else None,
   }
  else:
   col["type"]="categorical_or_text"
   if len(distinct)<=30:
    col["top_values"]=[{"value":v,"count":n} for v,n in distinct.most_common(20)]
  columns.append(col)
 return {
  "format":"csv","physical_data_row_count":physical,"row_count":len(rows),
  "blank_placeholder_row_count":blank,"column_count":len(headers),
  "columns":columns,
  "identifier_like_columns":[c["name"] for c in columns if c["identifier_like_name"]],
  "header_normalization":header_audit,
 }

def build_content_identity(records:list[dict[str,Any]])->dict[str,Any]:
 groups={}
 for r in records:
  sha=str(r.get("file_sha256") or "")
  if len(sha)!=64:raise ValueError(f"Invalid SHA-256 in manifest: {r.get('file_name')}")
  groups.setdefault(sha,[]).append(r)
 duplicates=[
  {"file_sha256":sha,"reference_count":len(rows),"references":[{"accession":r.get("accession"),"file_name":r.get("file_name")} for r in rows]}
  for sha,rows in sorted(groups.items()) if len(rows)>1
 ]
 return {
  "file_reference_count":len(records),"unique_content_sha256_count":len(groups),
  "duplicate_file_reference_count":sum(len(rows)-1 for rows in groups.values() if len(rows)>1),
  "duplicate_content_group_count":len(duplicates),"duplicate_content_groups":duplicates,
 }

def build_profile()->dict[str,Any]:
 manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
 if manifest.get("status")!="downloaded_and_sha256_verified":raise ValueError("D2D manifest must be downloaded_and_sha256_verified")
 files=[]
 for record in manifest.get("files",[]):
  path=ROOT/record["repository_path"]
  if not path.is_file():raise FileNotFoundError(path)
  data=path.read_bytes();digest=hashlib.sha256(data).hexdigest()
  if digest!=record["file_sha256"] or len(data)!=record["downloaded_bytes"]:
   raise ValueError(f"Downloaded table checksum/size changed: {record['file_name']}")
  files.append({
   **{k:record.get(k) for k in ("accession","file_name","payload_hint","category","subcategory","repository_path","file_sha256","downloaded_bytes","is_duplicate_content_alias","content_duplicate_group_size","canonical_content_reference")},
   "profile":profile_csv(path),
  })
 identity=build_content_identity(manifest.get("files",[]))
 columns_by_study={}
 for record in files:
  columns_by_study.setdefault(record["accession"],set()).update(c["name"].strip().lower() for c in record["profile"]["columns"])
 common={};studies=sorted(columns_by_study)
 for i,a in enumerate(studies):
  for b in studies[i+1:]:
   names=sorted(columns_by_study[a]&columns_by_study[b])
   if names:common[f"{a}__{b}"]=names
 per_study={}
 for accession in sorted({x["accession"] for x in files}):
  subset=[x for x in files if x["accession"]==accession]
  unique_by_sha={}
  for record in subset:
   unique_by_sha.setdefault(record["file_sha256"],record)
  unique_records=list(unique_by_sha.values())
  per_study[accession]={
   "file_reference_count":len(subset),
   "unique_content_count":len(unique_records),
   "duplicate_file_reference_count":len(subset)-len(unique_records),
   "physical_data_rows_unique_content_only":sum(x["profile"]["physical_data_row_count"] for x in unique_records),
   "nonblank_data_rows_unique_content_only":sum(x["profile"]["row_count"] for x in unique_records),
   "blank_placeholder_rows_unique_content_only":sum(x["profile"]["blank_placeholder_row_count"] for x in unique_records),
  }
 return {
  "schema_version":"1.1.0","generated_at_utc":datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
  "status":"descriptive_profiles_complete_inference_not_started",
  "source_manifest":"data/biology/osdr_challenge_download_manifest.json",
  **identity,"study_count":len(per_study),"studies":sorted(per_study),
  "per_study_record_profile":per_study,"files":files,
  "potential_shared_header_names":common,
  "join_policy":"Matching header names are only candidate metadata keys. No sample join is performed until identifier semantics, ISA metadata, assay units, payload, tissue and harvest correspondence are independently verified.",
  "interpretation_limits":[
   "row_count means nonblank data records; physical_data_row_count includes blank placeholder rows.",
   "Files with identical SHA-256 are byte-identical aliases, not independent datasets or assay replications.",
   "This is structural/descriptive profiling only, not treatment-effect estimation or causal inference.",
   "OSD-655/OSD-780 VEG-04 data are published and must not be re-presented as a novel single-study result.",
   "OSD-745 payload tables remain separate; no payload-level pooling is performed.",
   "Plate counts are culturable burden under the method, not pathogen identification or food-safety certification.",
   "No row-level join is performed between nutrition and plate-count files.",
   "OSD-412 remains metadata-only; no raw FASTQ/16S processing is performed.",
   "No unpublished D2D proposal hypothesis or result is included in this public profile.",
  ],
 }

if __name__=="__main__":
 report=build_profile()
 OUTPUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 print(json.dumps({
  "status":report["status"],"file_reference_count":report["file_reference_count"],
  "unique_content_sha256_count":report["unique_content_sha256_count"],
  "duplicate_file_reference_count":report["duplicate_file_reference_count"],
  "study_count":report["study_count"],
 },indent=2))
