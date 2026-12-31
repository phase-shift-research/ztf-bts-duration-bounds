#!/usr/bin/env python3
"""Primary analysis for BTS-DURATION: censoring bounds on short-duration transients in ZTF BTS CSV."""
import csv
import datetime as dt
import hashlib
import json
import math
import pathlib
import random
from collections import Counter, defaultdict

BASE = pathlib.Path(__file__).resolve().parent.parent
CSV_PATH = BASE / "data" / "bts_explorer.csv"
THRESHOLDS = [5.0, 10.0, 15.0]


def jd_to_year(peakt_str: str):
    """Convert ZTF BTS peakt (JD - 2458000) to approximate Gregorian year."""
    try:
        jd = 2458000.0 + float(peakt_str)
    except Exception:
        return None
    # Simple JD -> calendar date (Fliegel-Van Flandern)
    z = int(jd + 0.5)
    a = z
    if z >= 2299161:
        alpha = int((z - 1867216.25) / 36524.25)
        a = z + 1 + alpha - int(alpha / 4)
    b = a + 1524
    c = int((b - 122.1) / 365.25)
    d = int(365.25 * c)
    e = int((b - d) / 30.6001)
    month = e - 1 if e < 14 else e - 13
    year = c - 4716 if month > 2 else c - 4715
    return year


def parse_bound(val: str):
    s = (val or "").strip()
    if not s or s == "-":
        return ("missing", None)
    if s.startswith(">"):
        try:
            return ("lower_bound", float(s[1:].strip()))
        except ValueError:
            return ("missing", None)
    if s.startswith("<"):
        try:
            return ("upper_bound", float(s[1:].strip()))
        except ValueError:
            return ("missing", None)
    try:
        return ("exact", float(s))
    except ValueError:
        return ("missing", None)


def load_rows():
    raw = CSV_PATH.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    text = raw.decode("utf-8", errors="replace")
    # Strip leading blank line(s) if present
    lines = [ln for ln in text.splitlines() if ln.strip()]
    reader = csv.DictReader(lines)
    rows = []
    for r in reader:
        # Clean whitespace around keys and values
        row = {k.strip(): (v.strip() if v is not None else "") for k, v in r.items() if k is not None}
        dur_kind, dur_val = parse_bound(row.get("duration", ""))
        rise_kind, rise_val = parse_bound(row.get("rise", ""))
        fade_kind, fade_val = parse_bound(row.get("fade", ""))
        typ = row.get("type", "").strip()
        if not typ or typ == "-":
            typ = "UNCLASSIFIED"
        year = jd_to_year(row.get("peakt", ""))
        try:
            peakmag = float(row.get("peakmag", ""))
        except Exception:
            peakmag = None
        rows.append({
            "ztfid": row.get("ZTFID", ""),
            "iauid": row.get("IAUID", ""),
            "type": typ,
            "year": year,
            "peakmag": peakmag,
            "dur_kind": dur_kind,
            "dur_val": dur_val,
            "rise_kind": rise_kind,
            "rise_val": rise_val,
            "fade_kind": fade_kind,
            "fade_val": fade_val,
        })
    return rows, sha


def summarize_group(rows, T: float):
    n_total = len(rows)
    if n_total == 0:
        return None
    n_exact = n_lower = n_upper = n_miss = 0
    exact_short = 0
    def_short = def_long = indet_cens = indet_miss = 0
    for r in rows:
        k, v = r["dur_kind"], r["dur_val"]
        if k == "exact":
            n_exact += 1
            if v < T:
                exact_short += 1
                def_short += 1
            else:
                def_long += 1
        elif k == "lower_bound":
            n_lower += 1
            if v >= T:
                def_long += 1
            else:
                indet_cens += 1
        elif k == "upper_bound":
            n_upper += 1
            if v < T:
                def_short += 1
            else:
                indet_cens += 1
        else:
            n_miss += 1
            indet_miss += 1

    n_nonmiss = n_total - n_miss
    cc_rate = exact_short / n_exact if n_exact > 0 else None
    lb_all = def_short / n_total
    ub_all = (def_short + indet_cens + indet_miss) / n_total
    lb_nm = def_short / n_nonmiss if n_nonmiss > 0 else None
    ub_nm = (def_short + indet_cens) / n_nonmiss if n_nonmiss > 0 else None

    cc_outside_nm = None
    max_shift_nm = None
    if cc_rate is not None and lb_nm is not None:
        cc_outside_nm = (cc_rate < lb_nm) or (cc_rate > ub_nm)
        max_shift_nm = max(abs(cc_rate - lb_nm), abs(ub_nm - cc_rate))

    return {
        "n_total": n_total,
        "n_exact": n_exact,
        "n_lower": n_lower,
        "n_upper": n_upper,
        "n_missing": n_miss,
        "n_nonmiss": n_nonmiss,
        "exact_short": exact_short,
        "def_short": def_short,
        "def_long": def_long,
        "indet_cens": indet_cens,
        "indet_miss": indet_miss,
        "cc_rate": cc_rate,
        "lb_all": lb_all,
        "ub_all": ub_all,
        "lb_nonmiss": lb_nm,
        "ub_nonmiss": ub_nm,
        "width_nonmiss": (ub_nm - lb_nm) if lb_nm is not None else None,
        "cc_outside_nonmiss": cc_outside_nm,
        "max_shift_vs_cc_nonmiss": max_shift_nm,
    }


def compute_rank_ranges(type_stats):
    """For types with valid bounds, compute best and worst possible rank (1=highest short fraction)."""
    items = [(t, s) for t, s in type_stats.items() if s["lb_nonmiss"] is not None]
    ranks = {}
    for t, s in items:
        lb_t, ub_t = s["lb_nonmiss"], s["ub_nonmiss"]
        # Best rank: number of other types strictly guaranteed > ub_t, plus 1
        strictly_better = sum(1 for o, so in items if o != t and so["lb_nonmiss"] > ub_t)
        # Worst rank: number of other types that COULD exceed lb_t, plus 1
        could_beat = sum(1 for o, so in items if o != t and so["ub_nonmiss"] >= lb_t)
        ranks[t] = {
            "best_rank": strictly_better + 1,
            "worst_rank": could_beat + 1,
            "cc_rank": None,
        }
    # Complete-case rank among those with cc_rate defined
    cc_items = sorted([(t, s["cc_rate"]) for t, s in items if s["cc_rate"] is not None], key=lambda x: (-x[1], x[0]))
    for idx, (t, _) in enumerate(cc_items, 1):
        ranks[t]["cc_rank"] = idx
    return ranks


def permutation_test_censoring(rows, major_types, n_perm=200, seed=42):
    """Test whether lower-bound censoring rate varies across major types more than chance."""
    subset = [r for r in rows if r["type"] in major_types and r["dur_kind"] != "missing"]
    types = [r["type"] for r in subset]
    is_lower = [1 if r["dur_kind"] == "lower_bound" else 0 for r in subset]
    n = len(subset)
    overall_p = sum(is_lower) / n if n > 0 else 0.0

    def stat(t_list, y_list):
        cnt = Counter()
        low = Counter()
        for t, y in zip(t_list, y_list):
            cnt[t] += 1
            low[t] += y
        chi2 = 0.0
        rates = []
        for t in major_types:
            nt = cnt[t]
            if nt == 0:
                continue
            exp1 = nt * overall_p
            exp0 = nt * (1.0 - overall_p)
            obs1 = low[t]
            obs0 = nt - obs1
            if exp1 > 0:
                chi2 += (obs1 - exp1) ** 2 / exp1
            if exp0 > 0:
                chi2 += (obs0 - exp0) ** 2 / exp0
            rates.append(obs1 / nt)
        spread = (max(rates) - min(rates)) if rates else 0.0
        return chi2, spread

    obs_chi2, obs_spread = stat(types, is_lower)
    rng = random.Random(seed)
    ge_chi2 = 0
    ge_spread = 0
    perm_y = list(is_lower)
    max_perm_chi2 = 0.0
    for _ in range(n_perm):
        rng.shuffle(perm_y)
        c2, sp = stat(types, perm_y)
        if c2 >= obs_chi2:
            ge_chi2 += 1
        if sp >= obs_spread:
            ge_spread += 1
        if c2 > max_perm_chi2:
            max_perm_chi2 = c2

    return {
        "n_nonmiss_major": n,
        "n_types": len(major_types),
        "overall_lower_bound_rate": overall_p,
        "obs_chi2": obs_chi2,
        "obs_spread": obs_spread,
        "n_perm": n_perm,
        "seed": seed,
        "perm_p_chi2": (ge_chi2 + 1) / (n_perm + 1),
        "perm_p_spread": (ge_spread + 1) / (n_perm + 1),
        "max_perm_chi2": max_perm_chi2,
    }


def main():
    rows, sha = load_rows()
    kind_counts = Counter(r["dur_kind"] for r in rows)
    rise_counts = Counter(r["rise_kind"] for r in rows)
    fade_counts = Counter(r["fade_kind"] for r in rows)
    type_counts = Counter(r["type"] for r in rows)
    year_counts = Counter(r["year"] for r in rows)

    # Major types: n >= 30 and classified
    major_types = sorted([t for t, c in type_counts.items() if t != "UNCLASSIFIED" and c >= 30], key=lambda t: -type_counts[t])
    classified_rows = [r for r in rows if r["type"] != "UNCLASSIFIED"]

    results = {
        "meta": {
            "csv_sha256": sha,
            "n_rows": len(rows),
            "n_classified": len(classified_rows),
            "n_unclassified": len(rows) - len(classified_rows),
            "dur_kind_counts": dict(kind_counts),
            "rise_kind_counts": dict(rise_counts),
            "fade_kind_counts": dict(fade_counts),
            "year_counts": {str(k): v for k, v in sorted(year_counts.items(), key=lambda x: str(x[0]))},
            "major_types_n_ge_30": {t: type_counts[t] for t in major_types},
            "top_25_types": type_counts.most_common(25),
            "analyzed_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="seconds"),
        },
        "overall": {},
        "classified_only": {},
        "by_type": {},
        "rank_ranges": {},
        "by_year_classified": {},
        "by_peakmag_classified": {},
        "permutation_test": permutation_test_censoring(rows, major_types, n_perm=200, seed=42),
    }

    # Check CV / nova counts explicitly
    cv_nova = {t: c for t, c in type_counts.items() if any(k in t.lower() for k in ["cv", "nova", "varstar", "agn", "tde"])}
    results["meta"]["cv_nova_related_types"] = dict(sorted(cv_nova.items(), key=lambda x: -x[1]))

    for T in THRESHOLDS:
        tkey = f"T={int(T)}"
        results["overall"][tkey] = summarize_group(rows, T)
        results["classified_only"][tkey] = summarize_group(classified_rows, T)

        t_stats = {}
        for t in major_types:
            sub = [r for r in rows if r["type"] == t]
            t_stats[t] = summarize_group(sub, T)
        results["by_type"][tkey] = t_stats
        results["rank_ranges"][tkey] = compute_rank_ranges(t_stats)

        y_stats = {}
        for y in sorted(y for y in year_counts if y is not None):
            sub = [r for r in classified_rows if r["year"] == y]
            if len(sub) >= 30:
                y_stats[str(y)] = summarize_group(sub, T)
        results["by_year_classified"][tkey] = y_stats

        mag_bins = [("<17.0", lambda m: m is not None and m < 17.0),
                    ("17.0-18.0", lambda m: m is not None and 17.0 <= m < 18.0),
                    ("18.0-18.5", lambda m: m is not None and 18.0 <= m < 18.5),
                    ("18.5-19.0", lambda m: m is not None and 18.5 <= m < 19.0),
                    (">=19.0", lambda m: m is not None and m >= 19.0)]
        m_stats = {}
        for label, pred in mag_bins:
            sub = [r for r in classified_rows if pred(r["peakmag"])]
            if len(sub) >= 30:
                m_stats[label] = summarize_group(sub, T)
        results["by_peakmag_classified"][tkey] = m_stats

    out_json = BASE / "results" / "results_primary.json"
    out_json.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=== META ===")
    print(f"n_rows={len(rows)}, classified={len(classified_rows)}, unclassified={len(rows)-len(classified_rows)}")
    print("dur_kind:", dict(kind_counts))
    print("rise_kind:", dict(rise_counts))
    print("fade_kind:", dict(fade_counts))
    print("major_types (n>=30):", len(major_types), major_types)
    print("\n=== OVERALL (classified_only) ===")
    for tkey, s in results["classified_only"].items():
        print(f"{tkey}: n={s['n_total']} exact={s['n_exact']} lower={s['n_lower']} miss={s['n_missing']} | CC={s['cc_rate']:.4f} [{s['lb_nonmiss']:.4f}, {s['ub_nonmiss']:.4f}] width={s['width_nonmiss']:.4f} outside={s['cc_outside_nonmiss']} max_shift={s['max_shift_vs_cc_nonmiss']:.4f}")
    print("\n=== BY TYPE T=10 (classified, n>=30) ===")
    for t in major_types:
        s = results["by_type"]["T=10"][t]
        rk = results["rank_ranges"]["T=10"][t]
        cc_str = f"{s['cc_rate']:.4f}" if s["cc_rate"] is not None else "None"
        print(f"  {t:12s} n={s['n_total']:4d} exact={s['n_exact']:4d} low={s['n_lower']:4d} | CC={cc_str:>6s} [{s['lb_nonmiss']:.4f}, {s['ub_nonmiss']:.4f}] out={str(s['cc_outside_nonmiss']):5s} rank={rk['best_rank']:2d}..{rk['worst_rank']:2d} (cc:{rk['cc_rank']})")
    print("\n=== PERMUTATION TEST (lower_bound rate across major types) ===")
    print(json.dumps(results["permutation_test"], indent=2))


if __name__ == "__main__":
    main()
