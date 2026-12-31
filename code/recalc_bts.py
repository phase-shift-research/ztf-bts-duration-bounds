#!/usr/bin/env python3
"""Independent recalculation & extra diagnostics for BTS-DURATION."""
import json
import math
import pathlib
import re
from collections import Counter

BASE = pathlib.Path(__file__).resolve().parent.parent
CSV_PATH = BASE / "data" / "bts_explorer.csv"
PRIMARY = json.loads((BASE / "results" / "results_primary.json").read_text(encoding="utf-8"))

PAT = re.compile(r"^\s*([><]?)\s*([0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)\s*$")


def parse_raw(lines):
    header = [h.strip() for h in lines[0].split(",")]
    idx = {name: i for i, name in enumerate(header)}
    records = []
    for ln in lines[1:]:
        parts = ln.split(",")
        if len(parts) < len(header):
            continue
        def get(col):
            return parts[idx[col]].strip()
        typ = get("type")
        if typ == "" or typ == "-":
            typ = "UNCLASSIFIED"
        dur_s = get("duration")
        rise_s = get("rise")
        fade_s = get("fade")
        m_d = PAT.match(dur_s)
        m_r = PAT.match(rise_s)
        m_f = PAT.match(fade_s)
        records.append({
            "type": typ,
            "dur": (m_d.group(1), float(m_d.group(2))) if m_d else ("M", None),
            "rise": (m_r.group(1), float(m_r.group(2))) if m_r else ("M", None),
            "fade": (m_f.group(1), float(m_f.group(2))) if m_f else ("M", None),
        })
    return records


def calc_bounds(recs, T):
    n = len(recs)
    # Using pure set / comprehension logic
    ex_all = [r["dur"][1] for r in recs if r["dur"][0] == ""]
    ex_lt = sum(1 for v in ex_all if v < T)
    lo_lt = sum(1 for r in recs if r["dur"][0] == ">" and r["dur"][1] < T)
    lo_ge = sum(1 for r in recs if r["dur"][0] == ">" and r["dur"][1] >= T)
    up_lt = sum(1 for r in recs if r["dur"][0] == "<" and r["dur"][1] < T)
    up_ge = sum(1 for r in recs if r["dur"][0] == "<" and r["dur"][1] >= T)
    miss = sum(1 for r in recs if r["dur"][0] == "M")
    nm = n - miss
    cc = ex_lt / len(ex_all) if ex_all else None
    lb = (ex_lt + up_lt) / nm if nm else None
    ub = (ex_lt + up_lt + lo_lt + up_ge) / nm if nm else None
    assert (ex_lt + (len(ex_all) - ex_lt) + lo_lt + lo_ge + up_lt + up_ge + miss) == n
    return {"n": n, "nm": nm, "ex": len(ex_all), "lo": lo_lt + lo_ge, "cc": cc, "lb": lb, "ub": ub}


def main():
    text = CSV_PATH.read_text(encoding="utf-8", errors="replace")
    lines = [ln for ln in text.splitlines() if ln.strip()]
    recs = parse_raw(lines)

    assert len(recs) == PRIMARY["meta"]["n_rows"], f"row mismatch: {len(recs)} vs {PRIMARY['meta']['n_rows']}"
    max_diff = 0.0
    checks = 0

    classified = [r for r in recs if r["type"] != "UNCLASSIFIED"]
    unclassified = [r for r in recs if r["type"] == "UNCLASSIFIED"]

    for T in (5.0, 10.0, 15.0):
        tkey = f"T={int(T)}"
        # Overall
        b_all = calc_bounds(recs, T)
        p_all = PRIMARY["overall"][tkey]
        for k1, k2 in [("cc", "cc_rate"), ("lb", "lb_nonmiss"), ("ub", "ub_nonmiss")]:
            diff = abs(b_all[k1] - p_all[k2])
            max_diff = max(max_diff, diff)
            checks += 1
            assert diff <= 1e-12, f"overall {tkey} {k1} diff={diff}"

        # Classified
        b_cls = calc_bounds(classified, T)
        p_cls = PRIMARY["classified_only"][tkey]
        for k1, k2 in [("cc", "cc_rate"), ("lb", "lb_nonmiss"), ("ub", "ub_nonmiss")]:
            diff = abs(b_cls[k1] - p_cls[k2])
            max_diff = max(max_diff, diff)
            checks += 1
            assert diff <= 1e-12, f"classified {tkey} {k1} diff={diff}"

        # Major types
        for t in PRIMARY["by_type"][tkey]:
            sub = [r for r in recs if r["type"] == t]
            b_t = calc_bounds(sub, T)
            p_t = PRIMARY["by_type"][tkey][t]
            for k1, k2 in [("cc", "cc_rate"), ("lb", "lb_nonmiss"), ("ub", "ub_nonmiss")]:
                if b_t[k1] is None and p_t[k2] is None:
                    continue
                diff = abs(b_t[k1] - p_t[k2])
                max_diff = max(max_diff, diff)
                checks += 1
                assert diff <= 1e-12, f"{t} {tkey} {k1} diff={diff}"

    # Extra diagnostics: cause of lower_bound on duration (rise only, fade only, both)
    cause_all = Counter()
    cause_cls = Counter()
    for r in recs:
        if r["dur"][0] == ">":
            rk = r["rise"][0] == ">"
            fk = r["fade"][0] == ">"
            key = "both" if (rk and fk) else ("rise_only" if rk else ("fade_only" if fk else "neither"))
            cause_all[key] += 1
            if r["type"] != "UNCLASSIFIED":
                cause_cls[key] += 1

    # Unclassified bounds
    uncls_summary = {f"T={int(T)}": calc_bounds(unclassified, T) for T in (5.0, 10.0, 15.0)}

    # Check peakmag & year slices from primary
    yr_T10 = {y: {
        "n": s["n_total"], "lower_rate": s["n_lower"] / s["n_total"],
        "cc": s["cc_rate"], "lb": s["lb_nonmiss"], "ub": s["ub_nonmiss"], "width": s["width_nonmiss"]
    } for y, s in PRIMARY["by_year_classified"]["T=10"].items()}
    mag_T10 = {m: {
        "n": s["n_total"], "lower_rate": s["n_lower"] / s["n_total"],
        "cc": s["cc_rate"], "lb": s["lb_nonmiss"], "ub": s["ub_nonmiss"], "width": s["width_nonmiss"]
    } for m, s in PRIMARY["by_peakmag_classified"]["T=10"].items()}

    out = {
        "status": "MATCH",
        "checks": checks,
        "max_abs_diff": max_diff,
        "tolerance": 1e-12,
        "duration_censoring_cause_all": dict(cause_all),
        "duration_censoring_cause_classified": dict(cause_cls),
        "unclassified_bounds": uncls_summary,
        "classified_by_year_T10": yr_T10,
        "classified_by_peakmag_T10": mag_T10,
    }
    (BASE / "results" / "results_recalc.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
