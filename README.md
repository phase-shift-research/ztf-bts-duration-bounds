# Partial-Identification Bounds on Short-Duration Transient Fractions from Censored ZTF BTS Explorer Durations

**Author:** Kenji Sato (phase-shift-research (independent)) · X: [@ks_iq404](https://x.com/ks_iq404)  
**Date:** 2026-12-31  
**License:** MIT (code, see `LICENSE`), CC BY 4.0 (text, tables, and aggregate JSON results, see `LICENSE-DATA.txt`)  
**External data:** Not redistributed here. Upstream ZTF Bright Transient Survey (BTS) Sample Explorer CSV (`https://sites.astro.caltech.edu/ztf/bts/explorer.php?format=csv`) must be downloaded separately.

## Summary

The ZTF Bright Transient Survey (BTS) Sample Explorer CSV reports `duration`, `rise`, and `fade` times, many of which are **right-censored lower bounds** (`>`). Dropping censored rows (complete-case analysis, CC) removes a large, strongly type-dependent fraction of transients. Using nonparametric Manski partial-identification bounds (no distributional assumption inside censored intervals) on the 2026-12-29 snapshot (`10,628` valid rows: `7,212` classified, `3,416` unclassified):

1. **Missing values are 0, lower bounds (`>`) are 44.9% overall (37.4% classified):** Among classified censored durations (`2,699`), the main driver is **`rise_only` (1,715 = 63.5%)**, not `fade_only` (356 = 13.2%) or `both` (628 = 23.3%).
2. **Censoring is strongly non-random across transient types:** Permutation test over the 15 major classes (`n >= 30`, 200 permutations, seed `42`) yields $\chi^2 = 437.50$ (max permuted $\chi^2 = 30.86$, $p = 0.00498$, the minimum attainable value `1/201` for 200 permutations). This tests association between class and censoring rate, not the causal mechanism of censoring. For example, `SN IIP` is `85.5%` censored and `SN II` is `64.1%`, whereas `SN Ia-91T` is `24.0%` and `TDE` is `29.4%`.
3. **For `T = 10` days, complete-case short-duration rates sit inside wide, rank-reversing bounds (with two exceptions at other thresholds/subsets):** For threshold `T = 10` days across all classified transients (`n = 7,212`), CC is `0.35%`, while exact bounds are **`[0.22%, 2.25%]`** (width `2.02` pt; up to `+1.89` pt above CC). Among the 15 major classes, `SN Ibn` (CC rank 1, `5.26%`) spans `[2.78%, 22.22%]` (rank `1..7`). Nine classes have CC `0.00%` (CC ranks `7..15` are broken alphabetically by class name, so individual CC ranks such as `SN Ia-91bg` at 12 are arbitrary ties); `SN Ia-91bg` spans `[0.00%, 5.41%]` (possible rank `1..15`). Four classes (`SN Ia-91T`, `SLSN-I`, `SN IIP`, `TDE`) are strictly pinned at `[0.00%, 0.00%]`. Note that CC is not guaranteed to fall inside the bounds: in the bundled JSON, `TDE` at `T = 15` (CC `4.17%` vs. `[2.94%, 2.94%]`) and year `2019` at `T = 5` (CC `0.18%` vs. `[0.11%, 0.11%]`) lie outside (`cc_outside_nonmiss = true`).
4. **Among classified events, censoring increases toward fainter peak magnitudes; unclassified events have a higher censoring rate than classified events overall, and account for most short-duration candidates by count:** Unclassified transients (`n = 3,416`) are **`60.7%` censored** (higher than classified overall at `37.4%`, though lower than individual classes such as `SN IIP` at `85.5%` and `SN II` at `64.1%`), with `T = 10` bounds **`[0.91%, 10.57%]`** (CC `2.31%`). Most short-duration candidates by count are unclassified (31/47 confirmed `< 10` d, 330/476 undetermined). Among classified events, censoring rises from `20.3%` (`<17.0` mag) to `47.9%` (`18.5–19.0` mag). Neither the complete-case rates nor the bound endpoints vary monotonically with peak magnitude: the faintest bin has `0` confirmed events `< 10` days (CC `0.00%`, upper bound `2.36%`), and the largest upper bound (`2.44%`) is in `17.0–18.0` mag. The direction of any monotonic trend in the underlying short-duration fraction is not identified by these bounds. Because unclassified and classified bounds overlap, a higher true short-duration fraction among unclassified events is not identified.

## Key Tables

### Classified Overall (`n = 7,212`, missing = `0`, exact = `4,513`, lower `>` = `2,699`)

| Threshold `T` (days) | CC Rate | Exact `[lb, ub]` | Width | Max CC Deviation |
|---:|---:|---:|---:|---:|
| 5 | 0.09% | [0.06%, 0.61%] | 0.55 pt | 0.52 pt |
| 10 | 0.35% | [0.22%, 2.25%] | 2.02 pt | 1.89 pt |
| 15 | 1.37% | [0.86%, 5.46%] | 4.60 pt | 4.09 pt |

### Unclassified (`n = 3,416`, missing = `0`, exact = `1,343`, lower `>` = `2,073`, 60.7% censored)
- `T = 5`: CC `1.12%`, `[0.44%, 5.09%]`
- `T = 10`: CC `2.31%`, `[0.91%, 10.57%]`
- `T = 15`: CC `3.57%`, `[1.41%, 16.25%]`

### Major 15 Classes (`n >= 30`, `T = 10` days)

| Class | `n` | Exact | Lower (`>`) | CC Rate | `[lb, ub]` | Possible Rank (CC Rank) |
|---|---:|---:|---:|---:|---|---|
| SN Ibn | 36 | 19 | 17 | 5.26% | [2.78%, 22.22%] | 1..7 (1) |
| SN IIb | 107 | 59 | 48 | 3.39% | [1.87%, 14.95%] | 1..9 (2) |
| SN Ib | 111 | 66 | 45 | 3.03% | [1.80%, 6.31%] | 1..9 (3) |
| SN Ic-BL | 74 | 47 | 27 | 2.13% | [1.35%, 6.76%] | 1..10 (4) |
| SN II | 942 | 338 | 604 | 0.30% | [0.11%, 2.23%] | 2..11 (5) |
| SN Ia | 5,095 | 3,465 | 1,630 | 0.06% | [0.04%, 1.51%] | 4..11 (6) |
| SN Ia-91bg | 37 | 16 | 21 | 0.00% | [0.00%, 5.41%] | 1..15 (12) |
| SN Ic | 146 | 89 | 57 | 0.00% | [0.00%, 2.05%] | 2..15 (14) |
| SN Ia-pec | 35 | 24 | 11 | 0.00% | [0.00%, 2.86%] | 1..15 (13) |
| SLSN-II | 34 | 22 | 12 | 0.00% | [0.00%, 2.94%] | 1..15 (8) |
| SN IIn | 180 | 114 | 66 | 0.00% | [0.00%, 0.56%] | 5..15 (10) |
| SN Ia-91T | 146 | 111 | 35 | 0.00% | [0.00%, 0.00%] | 7..15 (11) |
| SLSN-I | 65 | 46 | 19 | 0.00% | [0.00%, 0.00%] | 7..15 (7) |
| SN IIP | 62 | 9 | 53 | 0.00% | [0.00%, 0.00%] | 7..15 (9) |
| TDE | 34 | 24 | 10 | 0.00% | [0.00%, 0.00%] | 7..15 (15) |

### Classified Peak-Magnitude Bins (`T = 10` days)
- `<17.0`: `n=640`, censored `20.3%`, CC `0.78%`, `[0.63%, 2.03%]`
- `17.0–18.0`: `n=1,844`, censored `28.5%`, CC `0.30%`, `[0.22%, 2.44%]`
- `18.0–18.5`: `n=2,351`, censored `38.5%`, CC `0.55%`, `[0.34%, 2.04%]`
- `18.5–19.0`: `n=2,377`, censored `47.9%`, CC `0.00%`, `[0.00%, 2.36%]`

## Verification and Reproduction

Both scripts use **only the Python standard library** (no third-party packages or network access).

1. Download the ZTF BTS Sample Explorer CSV (`https://sites.astro.caltech.edu/ztf/bts/explorer.php?format=csv`) and place it at `data/bts_explorer.csv`.
   - Snapshot used here (fetched `2026-12-29T22:55:56+09:00`, version label `v2026.11.04`): `1,414,740` bytes, SHA-256 `27e4ec5a8e620b0f54d11d20d2bfa7ce70775108b73142bc551acb6d39f68728`.
   - Because the live explorer CSV updates continuously, newer downloads may differ from the archived snapshot counts.
2. Run both scripts:

```bash
python3 code/analyze_bts.py
python3 code/recalc_bts.py
```

Independent cross-check: `code/recalc_bts.py` uses a separate regex parser and independent aggregation (instead of Python's `csv` module) and matches `results/results_primary.json` across **153 checked values** (overall, classified, and 15 major classes × 3 thresholds × CC/`lb`/`ub`) with `max_abs_diff = 0.0`. Rank ranges and the permutation test are computed only in `code/analyze_bts.py`; annual and magnitude-bin breakdowns in `results_recalc.json` are copied from `results_primary.json`. Possible rank ranges treat ties favorably at the best rank and unfavorably at the worst rank (so e.g. `7..15` on zero-pinned classes includes tie permutations). Note that `code/analyze_bts.py` records the input CSV SHA-256 without enforcing an equality check against the archived snapshot hash; verify it manually before reproducing.

Note: Running `code/analyze_bts.py` updates the `meta.analyzed_at` timestamp in `results/results_primary.json`, so regenerated output will not match `MANIFEST.sha256` byte-for-byte even when all numerical results are identical.

## Limitations

- Nonparametric Manski bounds make no distributional assumptions inside censored intervals and are therefore conservative (wide).
- Bounds reflect censoring uncertainty only, not finite-sample error (e.g., `SN Ibn` CC rank 1 rests on 1 confirmed event among 19 exact durations), and treat reported exact and `>` durations as error-free.
- Results apply to the specific 2026-12-29 snapshot of the continuously updated ZTF BTS Sample Explorer CSV; because no fixed snapshot is redistributed here, third parties downloading the live CSV may not be able to obtain the exact same SHA-256.
- Transient classifications originate from TNS and may contain misclassifications or follow-up selection biases (notably reflected in the 3,416 unclassified events).

## Related Work

- Perley, D. A., et al. (2020). *The Zwicky Transient Facility Bright Transient Survey. II. A Public Statistical Sample for Exploring Supernova Demographics* (`arXiv:2009.01242`, ApJ 904, 35). Reports short-duration events and discusses selection biases; does not compute nonparametric partial-identification bounds over censored `>` durations in the public explorer CSV.
- Ho, A. Y. Q., et al. (2023). *A Search for Extragalactic Fast Blue Optical Transients in ZTF and the Rate of AT2018cow-like Transients* (`arXiv:2105.08811`). Extracts fast transient candidates and estimates volumetric rates; does not perform a censoring-bound rank audit of the explorer CSV.

## AI Assistance Disclosure

AI coding and research assistants (Antigravity Gemini Helium, OpenAI Codex, and Anthropic Claude) were used for literature search, script drafting, and independent pre-publication auditing. All numerical results are reproducibly computed from the ZTF BTS CSV snapshot using `code/analyze_bts.py` and `code/recalc_bts.py` (Python standard library only).
