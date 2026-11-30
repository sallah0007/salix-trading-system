"""R53 per-ROW consumption against the Core's resolved snapshot composition and (when supplied) the bound Registry TRACKER_SNAPSHOT_MANIFEST (Registry S5 p104-124: manifest fields; p101-102 per-timeframe resolved vintage/watermark, no false simultaneity; p121 no independent latest-value query; p122 MIXED_VINTAGE invalid; p123 half-open fence available_asof < SNAPSHOT_FENCE_TS).

`row_snapshot_blockers(snapshot, delivered)` checks ONE Gateway-issued delivered row entry.
 * COMPOSITION (always): the Core's journaled resolved composition (`core.resolved_manifest`) must be single-vintage RESOLVED (an unresolved/mixed composition has no resolved manifest => HELD blocker); instrument and timeframe are members; the row's data_vintage_mode equals that timeframe's resolved vintage; the row's available_asof is strictly before the fence (p123).
 * MANIFEST (when `snapshot["manifest"]` is a TrackerSnapshotManifest, the 'snapshot minima'): the REQUIRED fields (p106-120 as carried by `registry_semantics.TrackerSnapshotManifest`) must be present and valid, and the manifest must BIND to that same Core composition (`snapshot_binding.bind_snapshot_manifest`: instrument, query_asof, fence, per-timeframe watermark set, vintage, recorded provider/raw version/broker-UTC rule). The row must then agree with the MANIFEST: instrument, timeframe in the manifest's per-timeframe set, data_vintage_mode, and the half-open fence of the MANIFEST (`included_in_snapshot`). A manifest that fails to bind or validate is a blocker with the owning refusal code.
`row_snapshot_held(snapshot, delivered)` returns explicit HELD labels that are NEVER silently dropped and never blockers: the row-vs-watermark direction (p102 demands per-timeframe watermarks but defines no comparison with available_asof; none is invented), no manifest supplied (composition-only), the manifest fields no Core record carries (snapshot_binding.HELD_FIELDS), and the relations the row does not carry (row <-> canonical bar identity, provider/raw-source version, enrichments).
The label relations row id bytes <-> instrument/timeframe LABELS are SUPPLIED ports (`instrument_of`, `timeframe_of`): unbound or unmapped => HELD blocker, never a guessed equality. Watermark VALUES are whatever the Core journaled (supplied_unadmitted). () means no blocker found, which authorizes nothing."""
from ..errors import Refusal
from . import snapshot_binding as SB
from .registry_semantics import TrackerSnapshotManifest, included_in_snapshot
HELD_PORT = "ROW_SNAPSHOT_LABEL_PORT_UNBOUND_HELD"
H_WATERMARK = "ROW_SNAPSHOT_WATERMARK_RELATION_NOT_DEFINED_HELD"
H_NO_MANIFEST = "ROW_SNAPSHOT_MANIFEST_NOT_SUPPLIED_COMPOSITION_ONLY_HELD"
H_FIELDS = "ROW_SNAPSHOT_MANIFEST_FIELDS_UNBOUND_HELD"
H_ROW_RELATIONS = "ROW_SNAPSHOT_ROW_TO_BAR_PROVIDER_ENRICHMENT_RELATION_HELD"
def _composition(snapshot):
    if not (isinstance(snapshot, dict) and snapshot.get("core") is not None): return None, ("ROW_SNAPSHOT_INPUT_INVALID",)
    h = snapshot.get("resolved_manifest_hash")
    if h is None: return None, ("ROW_SNAPSHOT_RESOLVED_MANIFEST_ABSENT_HELD",)           # an UNRESOLVED / mixed-vintage composition has no resolved manifest to consume
    if not (isinstance(h, str) and h): return None, ("ROW_SNAPSHOT_INPUT_INVALID",)
    try: body = snapshot["core"].resolved_manifest(h)
    except Exception: body = None
    if not isinstance(body, dict): return None, ("ROW_SNAPSHOT_RESOLVED_MANIFEST_ABSENT_HELD",)
    if body.get("state") != "RESOLVED" or body.get("mixed_policy") is not None or not body.get("entries"): return None, ("ROW_SNAPSHOT_NOT_SINGLE_VINTAGE_RESOLVED",)
    return body, ()
def row_snapshot_blockers(snapshot, delivered):
    body, bl = _composition(snapshot)
    if body is None: return bl
    iof, tof = snapshot.get("instrument_of"), snapshot.get("timeframe_of")
    if not (callable(iof) and callable(tof)): return (HELD_PORT,)
    try: ins, tf = iof(delivered.instrument_id), tof(delivered.timeframe_id)
    except Exception: return (HELD_PORT,)
    if ins is None or tf is None: return (HELD_PORT,)
    out = []; ents = {e["timeframe"]: e for e in body["entries"]}
    if ins != body["instrument"]: out.append("ROW_SNAPSHOT_INSTRUMENT_NOT_IN_COMPOSITION")
    e = ents.get(tf)
    if e is None: out.append("ROW_SNAPSHOT_TIMEFRAME_NOT_IN_COMPOSITION"); return tuple(out)
    if delivered.data_vintage_mode != e["vintage"]: out.append("ROW_SNAPSHOT_VINTAGE_DIFFERS_FROM_TIMEFRAME_RESOLUTION")
    if not included_in_snapshot(delivered.available_asof, body["fence"]): out.append("ROW_SNAPSHOT_AVAILABLE_ASOF_NOT_BEFORE_FENCE")
    m = snapshot.get("manifest")
    if m is not None:
        if not isinstance(m, TrackerSnapshotManifest): out.append("ROW_SNAPSHOT_MANIFEST_INVALID"); return tuple(out)
        try: SB.bind_snapshot_manifest(snapshot["core"], m, snapshot["resolved_manifest_hash"])           # validates the required fields AND binds to this exact composition
        except Refusal as r: out.append("ROW_SNAPSHOT_MANIFEST_NOT_BOUND:" + str(getattr(r, "code", "REFUSED"))); return tuple(out)
        if ins != m.instrument_id: out.append("ROW_SNAPSHOT_MANIFEST_INSTRUMENT_DIFFERS")
        if tf not in dict(m.timeframe_watermarks): out.append("ROW_SNAPSHOT_MANIFEST_TIMEFRAME_NOT_IN_MANIFEST")
        if delivered.data_vintage_mode != m.data_vintage_mode: out.append("ROW_SNAPSHOT_MANIFEST_VINTAGE_DIFFERS")
        if not included_in_snapshot(delivered.available_asof, m.snapshot_fence_ts): out.append("ROW_SNAPSHOT_MANIFEST_AVAILABLE_ASOF_NOT_BEFORE_FENCE")
    return tuple(out)
def row_snapshot_held(snapshot, delivered):
    held = [H_WATERMARK, H_ROW_RELATIONS]
    if not (isinstance(snapshot, dict) and isinstance(snapshot.get("manifest"), TrackerSnapshotManifest)): held.append(H_NO_MANIFEST)
    else: held.append(H_FIELDS)
    return tuple(held)
