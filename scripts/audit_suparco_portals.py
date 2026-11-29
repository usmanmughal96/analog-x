#!/usr/bin/env python3
"""Discover public SUPARCO portal data/export endpoints without downloading bulk data."""
from __future__ import annotations
import json
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/suparco/portal_access_audit.json"
TIMEOUT = (8, 15)
SCRIPT_TIMEOUT = (4, 8)
HEADERS = {"User-Agent": "ANALOG-X public portal metadata audit/1.0 (+https://github.com/usmanmughal96/analog-x)"}
SOURCES = [
    ("legacy_emis", "https://saccs.sgs-suparco.gov.pk/emis/"),
    ("legacy_geoforestry", "https://saccs.sgs-suparco.gov.pk/geoforestry/"),
    ("legacy_glacier", "https://saccs.sgs-suparco.gov.pk/glacier/"),
    ("legacy_geo_waterways", "https://saccs.sgs-suparco.gov.pk/geo-waterways/"),
    ("legacy_coastal", "https://saccs.sgs-suparco.gov.pk/coastal/"),
    ("environment", "https://space4climate.gov.pk/environment/"),
    ("forestry", "https://space4climate.gov.pk/forestry/"),
    ("glaciers", "https://space4climate.gov.pk/glaciers/"),
    ("waterways", "https://space4climate.gov.pk/waterways/"),
    ("coastal_dynamics", "https://space4climate.gov.pk/coastal-dynamics/"),
    ("latest_updates", "https://space4climate.gov.pk/latest-updates/"),
]
DATA_PATTERN = re.compile(
    r"(arcgis|featureserver|mapserver|geoserver|/wms|/wfs|/wcs|/ogc|/stac|"
    r"/wp-json/|/api/|download|export|\.geojson(?:\?|$)|\.shp(?:\?|$)|"
    r"\.gpkg(?:\?|$)|\.zip(?:\?|$)|\.csv(?:\?|$)|\.tif(?:f)?(?:\?|$)|"
    r"\.nc(?:4)?(?:\?|$)|\.parquet(?:\?|$))", re.I
)
URL_IN_JS = re.compile(r"""['"]((?:https?:)?//[^'"]+|/[^'"]+)['"]""")
MAX_SCRIPTS_PER_PAGE = 8
MAX_CANDIDATES = 150
ROUTE_MARKERS = ("/api/raster/", "/api/tiles/", "/api/v1/waterways/tiles/",
                 "/api/glaciers/basins", "/api/lakes/basins",
                 "/api/geoserver.php", "raster-biomass", "forest-cover-",
                 "flood_", "api/stats/", "FeatureServer", "GetFeature")


def clean_url(value: str, base: str) -> str:
    absolute = urljoin(base, value.strip())
    absolute = re.sub(r"(/api/area/csv/)[^/]+(/)", r"\1[REDACTED]\2", absolute, flags=re.I)
    parts = urlsplit(absolute)
    # Keep public endpoint paths but avoid publishing fragments or query tokens.
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


class PortalParser(HTMLParser):
    """Collect only public link/script/frame/form hints from a page."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self.scripts: list[str] = []
        self.frames: list[str] = []
        self.forms: list[str] = []
        self.inline_scripts: list[str] = []
        self.in_script = False
        self.script_parts: list[str] = []
        self.title_parts: list[str] = []
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "script":
            src = a.get("src")
            if src:
                self.scripts.append(src)
            else:
                self.in_script = True
                self.script_parts = []
        if tag == "title":
            self.in_title = True
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag in {"iframe", "frame"} and a.get("src"):
            self.frames.append(a["src"])
        if tag == "form" and a.get("action"):
            self.forms.append(a["action"])
        for key in ("data-href", "data-url", "data-src"):
            if a.get(key):
                self.links.append(a[key])
        if a.get("onclick"):
            self.inline_scripts.append(a["onclick"])

    def handle_endtag(self, tag):
        if tag == "script" and self.in_script:
            self.inline_scripts.append("".join(self.script_parts))
            self.in_script = False
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_script:
            self.script_parts.append(data)
        if self.in_title:
            self.title_parts.append(data)


def is_candidate(url: str) -> bool:
    return bool(DATA_PATTERN.search(url))


def main() -> None:
    session = requests.Session()
    session.headers.update(HEADERS)
    pages = []
    candidates: dict[str, dict] = {}
    fetched_scripts = 0
    for source_id, url in SOURCES:
        page = {"id": source_id, "requested_url": url, "status": "unavailable", "http_status": None,
                "final_url": None, "content_type": None, "title": None, "error": None,
                "same_host_script_count": 0, "candidate_count": 0}
        try:
            response = session.get(url, timeout=TIMEOUT, allow_redirects=True)
            page.update(http_status=response.status_code, final_url=response.url,
                        content_type=response.headers.get("Content-Type", "").split(";")[0],
                        status="accessible" if response.ok else "http_error")
            parser = PortalParser()
            if "html" in response.headers.get("Content-Type", "").lower() or response.text.lstrip().lower().startswith("<!doctype html"):
                parser.feed(response.text)
                page["title"] = "".join(parser.title_parts).strip() or None
                page["frame_urls"] = [clean_url(x, response.url) for x in parser.frames]
                page["form_actions"] = [clean_url(x, response.url) for x in parser.forms]
                discovered = []
                for item in parser.links + parser.frames + parser.forms:
                    absolute = clean_url(item, response.url)
                    if absolute.startswith(("http://", "https://")):
                        discovered.append(absolute)
                        if is_candidate(absolute):
                            candidates.setdefault(absolute, {"url": absolute, "found_on": [], "kind": "link_or_form"})
                            candidates[absolute]["found_on"].append(source_id)
                same_host_scripts = []
                for item in parser.scripts:
                    absolute = clean_url(item, response.url)
                    if urlsplit(absolute).netloc == urlsplit(response.url).netloc:
                        same_host_scripts.append(absolute)
                page["same_host_script_count"] = len(same_host_scripts)
                page["same_host_script_urls"] = same_host_scripts[:MAX_SCRIPTS_PER_PAGE]
                page["candidate_count"] = sum(1 for x in discovered if is_candidate(x))
                page["client_route_contexts"] = []
                for js in same_host_scripts[:MAX_SCRIPTS_PER_PAGE]:
                    if fetched_scripts >= MAX_SCRIPTS_PER_PAGE * len(SOURCES):
                        break
                    fetched_scripts += 1
                    try:
                        js_response = session.get(js, timeout=SCRIPT_TIMEOUT)
                        if not js_response.ok:
                            continue
                        for raw in URL_IN_JS.findall(js_response.text):
                            absolute = clean_url(raw, js)
                            if is_candidate(absolute):
                                candidates.setdefault(absolute, {"url": absolute, "found_on": [], "kind": "same_host_script"})
                                candidates[absolute]["found_on"].append(source_id)
                        for route in ROUTE_MARKERS:
                            matches_for_route = 0
                            for match in re.finditer(re.escape(route), js_response.text, re.I):
                                if matches_for_route >= 6:
                                    break
                                matches_for_route += 1
                                start, end = max(0, match.start() - 500), min(len(js_response.text), match.end() + 700)
                                context = re.sub(r"\s+", " ", js_response.text[start:end])
                                context = re.sub(
                                    r"""(?i)(api[_-]?key|token|access[_-]?token)(\s*[:=]\s*)(['"])[^'"]+\3""",
                                    r"\1\2\3[REDACTED]\3",
                                    context
                                )
                                page["client_route_contexts"].append({
                                    "script": js,
                                    "route": route,
                                    "context": context[:1200]
                                })
                    except requests.RequestException:
                        continue
                for block in parser.inline_scripts:
                    for raw in URL_IN_JS.findall(block):
                        absolute = clean_url(raw, response.url)
                        if is_candidate(absolute):
                            candidates.setdefault(absolute, {"url": absolute, "found_on": [], "kind": "inline_script"})
                            candidates[absolute]["found_on"].append(source_id)
                # A small safe record of ordinary public pages, not their full HTML.
                page["outbound_link_count"] = len(discovered)
            else:
                page["note"] = "Non-HTML response; no body downloaded beyond the metadata audit request."
        except requests.RequestException as exc:
            page["error"] = f"{type(exc).__name__}: {str(exc)[:400]}"
        pages.append(page)
    candidate_rows = sorted(candidates.values(), key=lambda x: x["url"])[:MAX_CANDIDATES]
    payload = {
        "schema_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "purpose": "Discover public portal endpoints only; this workflow does not download bulk data or bypass authentication.",
        "pages": pages,
        "candidate_data_endpoints": candidate_rows,
        "candidate_count": len(candidate_rows),
        "reuse_license_verified": False,
        "bulk_data_downloaded": False,
        "ingestion_policy": "Do not ingest candidates until endpoint ownership, public access, schema, coordinate reference system, timestamps, QA, licensing and data-volume constraints are reviewed.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    accessible = sum(p["status"] == "accessible" for p in pages)
    print(f"SUPARCO public portal audit: {accessible}/{len(pages)} pages accessible; {len(candidate_rows)} candidate data endpoints.")
    print(f"Report: {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
