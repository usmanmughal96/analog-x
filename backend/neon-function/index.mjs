import net from "node:net";
import tls from "node:tls";
import { randomBytes, pbkdf2Sync, createHmac, createHash, timingSafeEqual } from "node:crypto";

const DATABASE_URL = process.env.ANALOGX_DATABASE_URL || process.env.DATABASE_URL;
const WRITE_API_KEY = process.env.WRITE_API_KEY || "";
const ALLOWED_ORIGINS = (process.env.CORS_ORIGINS || "").split(",").map(x => x.trim()).filter(Boolean);
if (!DATABASE_URL) throw new Error("ANALOGX_DATABASE_URL is required");
if (!WRITE_API_KEY) throw new Error("WRITE_API_KEY is required");
if (!ALLOWED_ORIGINS.length) throw new Error("CORS_ORIGINS must contain the public site origin");
const CATALOG = {"schema_version":"1.0","title":"ANALOG-X Earth candidate discovery seeds","generated_at_utc":"2026-11-14T16:20:25.399Z","scope_note":"This is a curated, evidence-linked candidate seed set for reproducible screening, not a complete global search and not a claim that any site is a newly discovered or validated planetary analog. Locations are study-area reference points, not field boundaries or access permissions.","discovery_rules":["Separate well-known analog references from under-characterized candidate leads.","Use the planetary mission and process as the unit of comparison, not visual resemblance alone.","Display only measured variables with source, date, units, spatial support and quality warnings.","Do not interpret spectral indices as mineral identification, glacier outlines or brine confirmation.","Treat a candidate recommendation as a research lead until ground-truthed and reviewed by domain specialists."],"candidate_sites":[{"id":"chagai_small_playas","name":"Chagai small salt playas near Nok Kundi","country":"Pakistan","region":"Chagai District, Balochistan","latitude":28.583333,"longitude":62.633333,"study_bbox_wgs84":[62.54,28.53,62.73,28.64],"discovery_tier":"under_characterized_candidate","candidate_status":"historical_lead_pending_modern_validation","environment_tags":["salt playa","evaporite","closed-basin","volcaniclastic sediment transport","arid"],"mission_targets":["Mars"],"rehearsal_tasks":["evaporite and salt-crust field mapping","paleolake/playa sedimentology","orbital-to-ground spectral screening","field sampling and provenance workflows"],"hypothesis":"A pair of small salt-surfaced playas southwest of Nok Kundi may provide a focused Pakistan field site for rehearsing evaporite/salt-crust mapping, playa sedimentology and orbital-to-ground validation relevant to selected Martian sedimentary-process questions. The currently processed Sentinel-2 ratios are only screening context; no salt mineral or brine has been identified.","evidence_status":{"historical_geologic_context":"NASA NTRS report 19740023693 identifies two small salt-surfaced playas at the reported coordinates; historical lead only","nasa_power":"Integrated: 12-month NASA POWER climatology; fetched 2026-11-14T16:03:20+00:00; all 7 requested parameters valid","sentinel2":"Integrated: 20 m Sentinel-2 L2A spectral-context profile from 2025-11-02T06:30:41.025000Z; 569,772 valid pixels; no mineral/brine classification","sentinel2_true_colour":"Integrated: 2026-09-18T06:26:31.025000Z; 768×768 RGB browse preview","copernicus_dem":"Integrated: Copernicus DEM GLO-30 DSM; 30 km window resampled to ~925 m; 100% valid grid coverage","field_validation":"Required"},"coordinate_method":"Reference point is the midpoint of two coordinate locations printed in the NASA report (28°35′ N, 62°36′ E and 28°35′ N, 62°40′ E). The displayed bounding box is an analyst-defined search window, not a measured playa polygon.","source_references":[{"title":"Playas and possible related saline deposits","publisher":"NASA Technical Reports Server","report_id":"19740023693","url":"https://ntrs.nasa.gov/api/citations/19740023693/downloads/19740023693.pdf","supports":"Historical report describes two small salt-surfaced playas at the stated coordinates and discusses possible evaporite/brine sources; it does not provide modern site validation or a current mineral map."}],"non_transferable":["Earth's atmosphere and hydrologic cycle differ from Mars","A surface salt signature does not establish subsurface brine or present-day liquid water","No mineral chemistry, depth profile, surface strength or dust transport data are yet available"],"measured_context":{"nasa_power_fetched_at_utc":"2026-11-14T16:03:20+00:00","sentinel2_scene":{"item_id":"S2C_MSIL2A_20251102T063041_R077_T41RMM_20251102T092816","datetime":"2025-11-02T06:30:41.025000Z","valid_pixel_count":569772,"analysis_grid_m":20,"median_BSI":0.11355523020029068,"median_NDSI":-0.18791548907756805},"sentinel2_quicklook":{"scene_id":"S2C_MSIL2A_20260918T062631_R077_T41RMM_20260918T095054","capture_datetime":"2026-09-18T06:26:31.025000Z","cloud_cover_percent":0.000179},"terrain":{"median_slope_deg":0.3966543374317767,"p90_slope_deg":1.0095103718732363,"p90_local_relief_m":38.7901611328125,"coverage_percent":100,"analysis_support_m":925}}},{"id":"hamun_i_mashkel","name":"Hamun-i-Mashkel playa / Kharan Basin","country":"Pakistan","region":"Kharan Basin, Balochistan","latitude":28.25,"longitude":62.91667,"study_bbox_wgs84":[62.82,28.13,63.02,28.33],"discovery_tier":"under_characterized_candidate","candidate_status":"regional_reference_pending_site_characterization","environment_tags":["playa","intermittent lake","closed basin","evaporite","arid"],"mission_targets":["Mars"],"rehearsal_tasks":["playa sediment mapping","intermittent inundation and drying-process documentation","remote sensing / field validation","sediment and salt sampling"],"hypothesis":"Hamun-i-Mashkel is a regional closed-basin playa lead for rehearsing intermittent-lake/playa sediment mapping and wetting-drying process documentation. The current Sentinel-2 sample supports only a single-date spectral screen, not a brine, mineral or hydrologic classification.","evidence_status":{"historical_geologic_context":"NASA NTRS report 19740023693 discusses the playa and possible saline/evaporite context; basin-level facts need current local verification","nasa_power":"Integrated: 12-month NASA POWER climatology; fetched 2026-11-14T16:03:20+00:00; all 7 requested parameters valid","sentinel2":"Integrated: 20 m Sentinel-2 L2A spectral-context profile from 2026-08-09T06:26:31.025000Z; 109,692 valid pixels; no mineral/brine classification","sentinel2_true_colour":"Integrated: 2026-10-25T06:19:31.024000Z; 768×768 RGB browse preview","copernicus_dem":"Integrated: Copernicus DEM GLO-30 DSM; 30 km window resampled to ~925 m; 100% valid grid coverage","field_validation":"Required"},"coordinate_method":"Approximate place-reference coordinate used for data discovery; not a playa boundary. Confirm the AOI against a current hydrology/landform map before field use.","source_references":[{"title":"Playas and possible related saline deposits","publisher":"NASA Technical Reports Server","report_id":"19740023693","url":"https://ntrs.nasa.gov/api/citations/19740023693/downloads/19740023693.pdf","supports":"Historical geological and salt-transport context."},{"title":"Hamun-i-Mashkel lake-bed reference","publisher":"Mapcarta / OpenStreetMap-derived gazetteer","url":"https://mapcarta.com/15046968","supports":"Approximate point location only; not scientific landform boundary or material classification."}],"non_transferable":["An intermittent Earth playa is not a Martian climate replica","Surface reflectance cannot prove brine chemistry","No long-term inundation sequence or subsurface profile is included yet"],"measured_context":{"nasa_power_fetched_at_utc":"2026-11-14T16:03:20+00:00","sentinel2_scene":{"item_id":"S2C_MSIL2A_20260809T062631_R077_T41RNM_20260809T110108","datetime":"2026-08-09T06:26:31.025000Z","valid_pixel_count":109692,"analysis_grid_m":20,"median_BSI":0.12941667437553406,"median_NDSI":-0.20678364485502243},"sentinel2_quicklook":{"scene_id":"S2C_MSIL2A_20261025T061931_R034_T41RMM_20261025T094610","capture_datetime":"2026-10-25T06:19:31.024000Z","cloud_cover_percent":0.001989},"terrain":{"median_slope_deg":0.006523320375316654,"p90_slope_deg":0.09646678853970264,"p90_local_relief_m":4.9090820312500085,"coverage_percent":100,"analysis_support_m":925}}},{"id":"koh_i_sultan","name":"Koh-i-Sultan / Chagai","country":"Pakistan","region":"Chagai District, Balochistan","latitude":29.1,"longitude":62.8,"study_bbox_wgs84":[62.7,29,62.9,29.2],"discovery_tier":"established_reference","candidate_status":"partially_characterized","environment_tags":["volcanic field","andesitic lava","tuff","agglomerate","arid"],"mission_targets":["Mars"],"rehearsal_tasks":["volcanic outcrop logging","alteration reconnaissance","orbital-to-ground mapping"],"hypothesis":"Useful for volcanic-process field rehearsal; the mapped andesitic/tuff/agglomerate geology is not a basaltic composition match to Syrtis Major.","evidence_status":{"geology":"USGS OFR 75-550 regional map context","nasa_power":"Integrated","sentinel2":"Integrated","terrain":"Integrated","field_validation":"Required"},"coordinate_method":"Existing study reference point; not a field boundary.","source_references":[{"title":"Chagai Hills area geology, West Pakistan","publisher":"USGS","url":"https://pubs.usgs.gov/publication/ofr75550","supports":"Regional geological map context."}],"non_transferable":["No direct basaltic composition equivalence","No verified site mineral map or ground samples","Earth atmosphere, gravity and radiation differ from Mars"]},{"id":"hispar_glacier","name":"Hispar Glacier / Karakoram","country":"Pakistan","region":"Gilgit-Baltistan","latitude":36.10572,"longitude":75.23341,"study_bbox_wgs84":[75.12,36.02,75.34,36.22],"discovery_tier":"established_reference","candidate_status":"partially_characterized","environment_tags":["glacier","ice","debris-covered ice","high altitude","cryosphere"],"mission_targets":["Moon","Mars"],"rehearsal_tasks":["snow/ice spectral screening","debris mapping","cold-region sensor trials","remote field workflow"],"hypothesis":"Useful for cryosphere image interpretation, debris-boundary observation and cold-region instrument practice; it does not reproduce lunar permanently shadowed regions or the Martian atmosphere.","evidence_status":{"regional_inventory":"Existing EvK2CNR Pakistan Glacier Inventory","nasa_power":"Integrated","sentinel2":"Integrated","terrain":"Integrated","field_validation":"Required"},"coordinate_method":"Approximate gazetteer reference point, not an official glacier centroid or field-access point.","source_references":[{"title":"Pakistan Glacier Inventory project","publisher":"EvK2CNR","url":"https://www.evk2cnr.org/en/projects/glacier-and-students","supports":"Existing regional inventory baseline; cite prior work rather than claim national glacier discovery."}],"non_transferable":["No lunar vacuum or permanently shadowed illumination regime","Glacier snow/ice does not establish lunar volatile accessibility","Field access and safety need specialist assessment"]},{"id":"dallol","name":"Dallol / Danakil Depression","country":"Ethiopia","region":"Afar Depression","latitude":14.24,"longitude":40.3,"discovery_tier":"established_global_reference","candidate_status":"reference_site","environment_tags":["hydrothermal","evaporite","extreme aridity","saline","volcanic"],"mission_targets":["Mars"],"rehearsal_tasks":["hydrothermal mineral-environment field methods","evaporite context mapping"],"evidence_status":{"nasa_power":"Integrated","site_specific_spectral":"Not integrated in this build"},"coordinate_method":"Existing NASA POWER reference point.","source_references":[{"title":"The Dallol Geothermal Area, Northern Afar (Ethiopia)—An Exceptional Planetary Field Analog on Earth","publisher":"Astrobiology / peer-reviewed research","url":"https://pmc.ncbi.nlm.nih.gov/articles/PMC6459281/","supports":"Field-surveyed hydrothermal alteration, acidic sulfate deposits and Mars-analogue context; not a site-specific ANALOG-X data measurement."},{"title":"A Polyextreme Hydrothermal System Controlled by Iron: The Case of Dallol at the Afar Triangle","publisher":"ACS Earth and Space Chemistry / peer-reviewed research","url":"https://pubs.acs.org/doi/10.1021/acsearthspacechem.8b00141","supports":"Geochemical description of the Dallol hydrothermal system and evaporite interaction."}]},{"id":"atacama","name":"Atacama Desert","country":"Chile","region":"Antofagasta","latitude":-23.5,"longitude":-68.2,"discovery_tier":"established_global_reference","candidate_status":"reference_site","environment_tags":["hyperarid","desert","salt","dust"],"mission_targets":["Mars"],"rehearsal_tasks":["arid field methods","dust and dry-soil instrument testing"],"evidence_status":{"nasa_power":"Integrated"},"coordinate_method":"Existing NASA POWER reference point.","source_references":[{"title":"Detecting Life in the Ultra-dry Atacama Desert","publisher":"NASA Jet Propulsion Laboratory","url":"https://www.jpl.nasa.gov/news/detecting-life-in-the-ultra-dry-atacama-desert/","supports":"NASA field testing of portable life-detection instrumentation in the Atacama as a Mars-relevant extreme environment."},{"title":"Planetary Analog Explorer","publisher":"NASA Science","url":"https://science.nasa.gov/solar-system/analog-explorer/","supports":"NASA's Atacama–Mars analogue example and field research context."}]},{"id":"mcmurdo","name":"McMurdo Dry Valleys","country":"Antarctica","region":"Victoria Land","latitude":-77.5,"longitude":161.8,"discovery_tier":"established_global_reference","candidate_status":"reference_site","environment_tags":["polar desert","cold","permafrost","glacial"],"mission_targets":["Moon","Mars"],"rehearsal_tasks":["cold-weather instrument trials","dry-cold field methods"],"evidence_status":{"nasa_power":"Integrated"},"coordinate_method":"Existing NASA POWER reference point.","source_references":[{"title":"Astrobiology Field Sites — McMurdo Dry Valleys","publisher":"NASA Astrobiology","url":"https://astrobiology.nasa.gov/research-locations/","supports":"Identifies the McMurdo Dry Valleys as a cold, dry terrestrial Mars-analogue research location."},{"title":"The McMurdo Dry Valleys of Antarctica: a geological, environmental, and ecological analog to the Martian surface and near surface","publisher":"U.S. National Science Foundation / scholarly chapter","url":"https://par.nsf.gov/servlets/purl/10396201","supports":"Reviews dry-valley geology, environment, ecology, ice and wind processes relevant to Mars."}]},{"id":"haughton","name":"Haughton impact structure","country":"Canada","region":"Devon Island, Nunavut","latitude":75.37,"longitude":-89.68,"discovery_tier":"established_global_reference","candidate_status":"reference_site","environment_tags":["impact crater","polar desert","permafrost"],"mission_targets":["Moon","Mars"],"rehearsal_tasks":["impact geology field mapping","polar field logistics"],"evidence_status":{"nasa_power":"Integrated"},"coordinate_method":"Existing NASA POWER reference point.","source_references":[{"title":"10 Things to Know About Planetary Analogs — Haughton Mars Project","publisher":"NASA Science","url":"https://science.nasa.gov/solar-system/planetary-analogs/10-things-to-know-about-planetary-analogs/","supports":"Describes the Haughton impact crater, remote polar setting and NASA Ames-led exploration technology and EVA rehearsal."},{"title":"Haughton Mars Project (HMP)","publisher":"NASA","url":"https://www.nasa.gov/wp-content/uploads/2015/06/563511main_nasa-analog-missions-06-2011_508.pdf","supports":"NASA analog-mission overview of crater terrain, loose rock and field operations."}]},{"id":"iceland","name":"Icelandic volcanic fields","country":"Iceland","region":"Reykjanes","latitude":63.88,"longitude":-22.27,"discovery_tier":"established_global_reference","candidate_status":"reference_site","environment_tags":["basaltic volcanism","lava","volcanic field"],"mission_targets":["Moon","Mars"],"rehearsal_tasks":["basaltic lava morphology","volcanic terrain mapping"],"evidence_status":{"nasa_power":"Integrated"},"coordinate_method":"Existing NASA POWER reference point.","source_references":[{"title":"Planetary Analog Explorer","publisher":"NASA Science","url":"https://science.nasa.gov/solar-system/analog-explorer/","supports":"NASA examples of Icelandic landforms used to study Mars surface processes and lunar subsurface-ice analog contexts."},{"title":"Geological Map of Iceland's Western Volcanic Zone","publisher":"Icelandic Institute of Natural History","url":"https://old.ni.is/en/midlun/utgafa/kort/jardfraedikort.html","supports":"Official geological mapping of bedrock, volcanic craters, tuff, fissures, lava types and unconsolidated deposits."}]},{"id":"death","name":"Death Valley region","country":"United States","region":"California/Nevada","latitude":36.24,"longitude":-116.82,"discovery_tier":"established_global_reference","candidate_status":"reference_site","environment_tags":["arid basin","alluvial fans","salt flat","dust"],"mission_targets":["Mars"],"rehearsal_tasks":["alluvial fan mapping","arid operations"],"evidence_status":{"nasa_power":"Integrated"},"coordinate_method":"Existing NASA POWER reference point.","source_references":[{"title":"Salt Flats — Death Valley National Park","publisher":"U.S. National Park Service","url":"https://www.nps.gov/deva/learn/nature/salt-flats.htm","supports":"Explains Badwater Basin salt-flat formation, closed-basin hydrology, evaporative concentration and fragile salt crust."},{"title":"Geologic Formations — Death Valley National Park","publisher":"U.S. National Park Service","url":"https://www.nps.gov/deva/learn/nature/geologicformations.htm","supports":"Describes playa salt deposits, lacustrine deposits and alluvial-fan geology in the park."}]}]};

function pgMessage(type, body) {
  const out = Buffer.alloc(body.length + 5);
  out[0] = type.charCodeAt(0); out.writeInt32BE(body.length + 4, 1); body.copy(out, 5); return out;
}
function cstring(s) { return Buffer.from(String(s) + "\0", "utf8"); }
function hmac(key, text) { return createHmac("sha256", key).update(text).digest(); }
function parseFields(body) {
  const out = {}; let i = 0;
  while (i < body.length && body[i] !== 0) {
    const key = String.fromCharCode(body[i++]); const end = body.indexOf(0, i);
    if (end < 0) break; out[key] = body.subarray(i, end).toString("utf8"); i = end + 1;
  }
  return out;
}
function pgError(body) { const f = parseFields(body); return new Error(f.M || f.D || "PostgreSQL request failed"); }
function parseRowDescription(body) {
  const count = body.readInt16BE(0); const names = []; let i = 2;
  for (let n = 0; n < count; n++) { const end = body.indexOf(0, i); names.push(body.subarray(i, end).toString("utf8")); i = end + 1 + 18; }
  return names;
}
function parseDataRow(body, columns) {
  const count = body.readInt16BE(0); const row = {}; let i = 2;
  for (let n = 0; n < count; n++) {
    const len = body.readInt32BE(i); i += 4;
    const value = len < 0 ? null : body.subarray(i, i + len).toString("utf8");
    if (len > 0) i += len; row[columns[n] || String(n)] = value;
  }
  return row;
}
async function connectPg() {
  const u = new URL(DATABASE_URL); u.searchParams.delete("channel_binding");
  const host = u.hostname, port = Number(u.port || 5432);
  const user = decodeURIComponent(u.username), password = decodeURIComponent(u.password);
  const database = decodeURIComponent(u.pathname.replace(/^\//, "")) || "analogx";
  const raw = net.connect({ host, port }); raw.setTimeout(15000);
  await new Promise((resolve, reject) => { raw.once("connect", resolve); raw.once("error", reject); });
  const sslRequest = Buffer.alloc(8); sslRequest.writeInt32BE(8, 0); sslRequest.writeInt32BE(80877103, 4);
  const sslAnswer = await new Promise((resolve, reject) => {
    const onError = e => { raw.off("data", onData); reject(e); };
    const onData = chunk => { raw.off("error", onError); resolve(chunk); };
    raw.once("data", onData); raw.once("error", onError); raw.write(sslRequest);
  });
  if (!sslAnswer.length || sslAnswer[0] !== 83) { raw.destroy(); throw new Error("PostgreSQL endpoint refused TLS"); }
  const socket = tls.connect({ socket: raw, servername: host, minVersion: "TLSv1.2", rejectUnauthorized: true });
  await new Promise((resolve, reject) => { socket.once("secureConnect", resolve); socket.once("error", reject); });
  socket.setTimeout(15000);
  let incoming = Buffer.alloc(0); const queue = []; let waiter = null; let socketError = null;
  socket.on("data", chunk => {
    incoming = Buffer.concat([incoming, chunk]);
    while (incoming.length >= 5) {
      const length = incoming.readInt32BE(1); if (length < 4) { socketError = new Error("Invalid PostgreSQL frame"); break; }
      const total = length + 1; if (incoming.length < total) break;
      queue.push({ type: String.fromCharCode(incoming[0]), body: incoming.subarray(5, total) }); incoming = incoming.subarray(total);
    }
    if (waiter && queue.length) { const w = waiter; waiter = null; w.resolve(queue.shift()); }
  });
  socket.on("error", e => { socketError = e; if (waiter) { const w = waiter; waiter = null; w.reject(e); } });
  socket.on("close", () => { if (waiter) { const w = waiter; waiter = null; w.reject(socketError || new Error("PostgreSQL connection closed")); } });
  const next = () => {
    if (queue.length) return Promise.resolve(queue.shift());
    if (socketError) return Promise.reject(socketError);
    return new Promise((resolve, reject) => { waiter = { resolve, reject }; });
  };
  const send = (type, body) => socket.write(pgMessage(type, body));
  try {
    const params = Buffer.concat([
      cstring("user"), cstring(user), cstring("database"), cstring(database),
      cstring("client_encoding"), cstring("UTF8"), cstring("application_name"), cstring("ANALOG-X Neon Function"), Buffer.from([0])
    ]);
    const startup = Buffer.alloc(params.length + 8); startup.writeInt32BE(startup.length, 0); startup.writeInt32BE(196608, 4); params.copy(startup, 8); socket.write(startup);
    let clientNonce = "", clientFirstBare = "", expectedServerSignature = null, ready = false;
    while (!ready) {
      const msg = await next(); if (msg.type === "E") throw pgError(msg.body);
      if (msg.type === "R") {
        const code = msg.body.readInt32BE(0);
        if (code === 10) {
          const mechanisms = msg.body.subarray(4).toString("utf8").split("\0");
          if (!mechanisms.includes("SCRAM-SHA-256")) throw new Error("Database does not offer SCRAM-SHA-256");
          clientNonce = randomBytes(18).toString("base64").replace(/=+$/, "");
          clientFirstBare = "n=,r=" + clientNonce;
          const initial = Buffer.from("n,," + clientFirstBare, "utf8");
          const mech = Buffer.from("SCRAM-SHA-256\0", "utf8"); const size = Buffer.alloc(4); size.writeInt32BE(initial.length, 0);
          send("p", Buffer.concat([mech, size, initial]));
        } else if (code === 11) {
          const serverFirst = msg.body.subarray(4).toString("utf8");
          const attrs = Object.fromEntries(serverFirst.split(",").map(x => [x.slice(0, 1), x.slice(2)]));
          if (!attrs.r || !attrs.r.startsWith(clientNonce) || !attrs.s || !attrs.i) throw new Error("Invalid SCRAM server challenge");
          const salted = pbkdf2Sync(password, Buffer.from(attrs.s, "base64"), Number(attrs.i), 32, "sha256");
          const clientKey = hmac(salted, "Client Key"), storedKey = createHash("sha256").update(clientKey).digest();
          const finalBare = "c=biws,r=" + attrs.r, authMessage = clientFirstBare + "," + serverFirst + "," + finalBare;
          const clientSignature = hmac(storedKey, authMessage), proof = Buffer.alloc(clientKey.length);
          for (let i = 0; i < clientKey.length; i++) proof[i] = clientKey[i] ^ clientSignature[i];
          expectedServerSignature = hmac(hmac(salted, "Server Key"), authMessage);
          send("p", Buffer.from(finalBare + ",p=" + proof.toString("base64"), "utf8"));
        } else if (code === 12) {
          const serverFinal = msg.body.subarray(4).toString("utf8");
          const attrs = Object.fromEntries(serverFinal.split(",").map(x => [x.slice(0, 1), x.slice(2)]));
          if (attrs.e) throw new Error("SCRAM rejected authentication: " + attrs.e);
          const actual = Buffer.from(attrs.v || "", "base64");
          if (!expectedServerSignature || actual.length !== expectedServerSignature.length || !timingSafeEqual(actual, expectedServerSignature)) throw new Error("PostgreSQL SCRAM server signature mismatch");
        } else if (code !== 0) throw new Error("Unsupported PostgreSQL authentication method " + code);
      } else if (msg.type === "Z") ready = true;
    }
    return {
      async query(sql) {
        send("Q", cstring(sql)); let columns = []; const rows = [];
        while (true) {
          const msg = await next(); if (msg.type === "E") throw pgError(msg.body);
          if (msg.type === "T") columns = parseRowDescription(msg.body);
          else if (msg.type === "D") rows.push(parseDataRow(msg.body, columns));
          else if (msg.type === "Z") return rows;
        }
      },
      close() { try { send("X", Buffer.alloc(0)); } catch {} socket.end(); },
      destroy() { socket.destroy(); }
    };
  } catch (e) { socket.destroy(); throw e; }
}
async function dbQuery(sql) { const db = await connectPg(); try { return await db.query(sql); } finally { db.close(); } }
const q = value => "'" + String(value).replace(/'/g, "''") + "'";
function normalizeRecord(raw) {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) throw new Error("Record must be an object");
  const id = String(raw.id || ""), site = String(raw.site_id || ""), station = String(raw.station_id || "");
  const observed = new Date(raw.observed_at), latitude = Number(raw.latitude), longitude = Number(raw.longitude);
  if (!id || id.length > 80) throw new Error("id is required and must be at most 80 characters");
  if (!site || site.length > 100) throw new Error("site_id is required");
  if (!station || station.length > 160) throw new Error("station_id is required");
  if (!Number.isFinite(observed.getTime())) throw new Error("observed_at must be a valid date-time");
  if (!Number.isFinite(latitude) || latitude < -90 || latitude > 90) throw new Error("latitude must be between -90 and 90");
  if (!Number.isFinite(longitude) || longitude < -180 || longitude > 180) throw new Error("longitude must be between -180 and 180");
  const observedAt = observed.toISOString();
  const payload = { ...raw, id, site_id: site, station_id: station, observed_at: observedAt, latitude, longitude, sync_status: "synced" };
  delete payload.photo; delete payload.photo_data_url;
  return { id, site, station, observedAt, latitude, longitude, payload };
}
function insertSql(records) {
  const values = records.map(r => "(" + [
    q(r.id), q(r.site), q(r.station), q(r.observedAt), String(r.latitude), String(r.longitude), q(JSON.stringify(r.payload)) + "::jsonb"
  ].join(",") + ")").join(",");
  return "INSERT INTO public.field_records (id,site_id,station_id,observed_at,latitude,longitude,payload) VALUES " + values +
    " ON CONFLICT (id) DO UPDATE SET site_id=EXCLUDED.site_id,station_id=EXCLUDED.station_id,observed_at=EXCLUDED.observed_at,latitude=EXCLUDED.latitude,longitude=EXCLUDED.longitude,payload=EXCLUDED.payload RETURNING id";
}
function corsHeaders(origin) {
  const headers = new Headers({
    "Access-Control-Allow-Methods": "GET,POST,DELETE,OPTIONS",
    "Access-Control-Allow-Headers": "Authorization,Content-Type",
    "Access-Control-Max-Age": "86400",
    "Vary": "Origin"
  });
  if (origin && ALLOWED_ORIGINS.includes(origin)) headers.set("Access-Control-Allow-Origin", origin);
  return headers;
}
function json(data, statusCode=200, origin=null) {
  const headers = corsHeaders(origin);
  headers.set("Content-Type", "application/json; charset=utf-8");
  headers.set("Cache-Control", "no-store");
  return new Response(JSON.stringify(data), { status: statusCode, headers });
}
function authorized(request) {
  const h = request.headers.get("authorization") || "", supplied = h.startsWith("Bearer ") ? h.slice(7) : "";
  const a = Buffer.from(supplied), b = Buffer.from(WRITE_API_KEY);
  return a.length === b.length && timingSafeEqual(a, b);
}
async function bodyJson(request) {
  const text = await request.text(); if (text.length > 2000000) throw new Error("Request body exceeds 2 MB"); return JSON.parse(text);
}
export default {
  async fetch(request) {
    const url = new URL(request.url), origin = request.headers.get("origin");
    if (request.method === "OPTIONS") {
      if (origin && !ALLOWED_ORIGINS.includes(origin)) return new Response(null, { status: 403, headers: corsHeaders(null) });
      return new Response(null, { status: 204, headers: corsHeaders(origin) });
    }
    try {
      if (request.method === "GET" && url.pathname === "/health") {
        await dbQuery("SELECT 1 AS ok");
        return json({ ok: true, database: "connected", storage: "PostgreSQL" }, 200, origin);
      }
      if (request.method === "GET" && url.pathname === "/api/v1/catalog") return json(CATALOG, 200, origin);
      if (request.method === "GET" && url.pathname === "/api/v1/science/manifest") {
        return json({
          api_version: "1.1",
          earth_site_count: Array.isArray(CATALOG.candidate_sites) ? CATALOG.candidate_sites.length : 0,
          experiment_pathway_count: 41, earth_3d_dem_site_count: 4,
          mars_3d_dem_available: true, moon_3d_dem_available: true,
          pds_query_count: 6, pds_query_result_records: 56, pds_unique_product_count: 36,
          modis_site_count: 10, modis_public_browse_count: 10,
          scientific_contract: { unit_of_analysis: "A named field experiment or process, not whole-site resemblance.", classification: "Qualitative transferability classes with evidence and limits; not probabilities or NASA certification." }
        }, 200, origin);
      }
      if (url.pathname.startsWith("/api/v1/field-records")) {
        if (!authorized(request)) return json({ detail: "Valid backend bearer token required" }, 401, origin);
        if (request.method === "GET" && url.pathname === "/api/v1/field-records") {
          const limit = Math.max(1, Math.min(1000, Number.parseInt(url.searchParams.get("limit") || "200", 10) || 200));
          const offset = Math.max(0, Number.parseInt(url.searchParams.get("offset") || "0", 10) || 0);
          const site = url.searchParams.get("site_id"), where = site ? " WHERE site_id=" + q(site) : "";
          const rows = await dbQuery("SELECT payload::text AS payload FROM public.field_records" + where + " ORDER BY observed_at DESC LIMIT " + limit + " OFFSET " + offset);
          return json({ count: rows.length, limit, offset, records: rows.map(r => JSON.parse(r.payload)) }, 200, origin);
        }
        if (request.method === "POST" && url.pathname === "/api/v1/field-records") {
          const record = normalizeRecord(await bodyJson(request)); await dbQuery(insertSql([record]));
          return json({ ok: true, record_id: record.id, sync_status: "synced" }, 200, origin);
        }
        if (request.method === "POST" && url.pathname === "/api/v1/field-records/bulk") {
          const body = await bodyJson(request);
          if (!Array.isArray(body.records) || !body.records.length || body.records.length > 500) return json({ detail: "records must contain between 1 and 500 items" }, 422, origin);
          const accepted = [], rejected = [];
          body.records.forEach((raw, index) => { try { accepted.push(normalizeRecord(raw)); } catch (e) { rejected.push({ index, errors: [{ msg: e.message }] }); } });
          let acceptedIds = [];
          if (accepted.length) acceptedIds = (await dbQuery(insertSql(accepted))).map(r => r.id);
          return json({ ok: true, accepted: acceptedIds.length, accepted_ids: acceptedIds, rejected }, 200, origin);
        }
        const match = url.pathname.match(/^\/api\/v1\/field-records\/([^/]+)$/);
        if (request.method === "DELETE" && match) {
          const id = decodeURIComponent(match[1]), rows = await dbQuery("DELETE FROM public.field_records WHERE id=" + q(id) + " RETURNING id");
          if (!rows.length) return json({ detail: "Field record not found" }, 404, origin);
          return json({ ok: true, deleted: id }, 200, origin);
        }
      }
      return json({ detail: "Not found" }, 404, origin);
    } catch (e) {
      const status = e instanceof SyntaxError ? 400 : 503;
      console.error("ANALOG-X API error", e && e.message ? e.message : e);
      return json({ detail: status === 400 ? "Invalid JSON body" : "API service temporarily unavailable" }, status, origin);
    }
  }
};