#!/usr/bin/env python3
"""MTBF of an N-flop synchronizer, per synchronizer and across a fleet.

    MTBF = exp(t_r / tau) / (T_W * f_clk * f_data)
    t_r  = (stages - 1) * (T_clk - t_cq - t_su - t_unc)   resolution time, no logic between stages
    t_unc = clock skew + jitter between the stages (clock uncertainty)

Run:  python3 tools/mtbf.py               prints MTBF (chapter 2) and stage counts (chapter 4)
      python3 tools/mtbf.py --f-clk 2e9   picks the stage count for your destination clock
      python3 tools/mtbf.py --help        shows every parameter

The default parameters are illustrative, not a library's data. Use the tau and T_W from your
library's synchronizer-cell characterization, at the worst corner (slow process, low voltage).
At the low-voltage corner both tau and the cell delays t_cq + t_su grow, so each has its own
low-voltage value.
"""
import argparse
import math

YEAR = 365.25 * 24 * 3600


def mtbf_seconds(f_clk, f_data, stages, tau, t_w, t_overhead, t_unc):
    period = 1.0 / f_clk
    t_r = (stages - 1) * (period - t_overhead - t_unc)
    return math.exp(t_r / tau) / (t_w * f_clk * f_data), t_r


def pick_stages(f_clk, f_data, tau, t_w, t_overhead, t_unc, target_seconds):
    """Smallest N whose MTBF meets the target, with the settling time needed and given per stage."""
    need = tau * math.log(target_seconds * f_clk * f_data * t_w)
    per_stage = 1.0 / f_clk - t_overhead - t_unc
    if per_stage <= 0:
        raise SystemExit("no settling time left: the clock period is shorter than the stage overhead")
    return max(2, math.ceil(need / per_stage) + 1), need, per_stage


def human(seconds):
    for unit, size in (("years", YEAR), ("days", 86400), ("hours", 3600), ("min", 60)):
        if seconds >= size:
            v = seconds / size
            return f"{v:.1e} {unit}" if v >= 1e4 else f"{v:,.1f} {unit}"
    return f"{seconds:.2g} s"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tau", type=float, default=10e-12, help="resolution time constant at nominal corner [s]")
    ap.add_argument("--tau-low-v", type=float, default=20e-12, help="tau at the low-voltage DVFS corner [s]")
    ap.add_argument("--t-w", type=float, default=20e-12, help="metastability window T_W [s]")
    ap.add_argument("--t-overhead", type=float, default=60e-12, help="t_cq + t_setup per stage, nominal [s]")
    ap.add_argument("--t-overhead-low-v", type=float, default=105e-12,
                    help="t_cq + t_setup at the low-voltage corner (cell delay grows ~1.5-2x) [s]")
    ap.add_argument("--t-unc", type=float, default=30e-12, help="clock uncertainty, skew + jitter [s]")
    ap.add_argument("--f-data", type=float, default=50e6, help="data transition rate [1/s]")
    ap.add_argument("--syncs-per-chip", type=int, default=1000)
    ap.add_argument("--chips", type=int, default=10000)
    ap.add_argument("--f-clk", type=float, help="your destination clock [Hz]; replaces the example stage-count rows")
    ap.add_argument("--target-years", type=float, default=1000, help="MTBF target for the whole fleet [years]")
    a = ap.parse_args()
    fleet = a.syncs_per_chip * a.chips

    # DVFS runs the low-voltage corner at the lower frequency, so low-V cases use 1 GHz.
    cases = [
        ("1 GHz", 1e9, 2, a.tau, a.t_overhead, "nominal"),
        ("1 GHz", 1e9, 2, a.tau_low_v, a.t_overhead_low_v, "low voltage"),
        ("1 GHz", 1e9, 3, a.tau_low_v, a.t_overhead_low_v, "low voltage"),
        ("3 GHz", 3e9, 2, a.tau, a.t_overhead, "nominal"),
        ("3 GHz", 3e9, 3, a.tau, a.t_overhead, "nominal"),
    ]
    print(f"tau={a.tau*1e12:g} ps (low-V {a.tau_low_v*1e12:g} ps), T_W={a.t_w*1e12:g} ps, "
          f"t_cq+t_su={a.t_overhead*1e12:g} ps (low-V {a.t_overhead_low_v*1e12:g} ps), "
          f"t_unc={a.t_unc*1e12:g} ps, f_data={a.f_data/1e6:g} MHz, "
          f"fleet={a.chips:,} chips x {a.syncs_per_chip:,} synchronizers\n")
    print("| f_clk | Stages | Corner | t_r | t_r / tau | MTBF, one synchronizer | MTBF, whole fleet |")
    print("|---|---|---|---|---|---|---|")
    for name, f, n, tau, ovh, corner in cases:
        m, t_r = mtbf_seconds(f, a.f_data, n, tau, a.t_w, ovh, a.t_unc)
        print(f"| {name} | {n}FF | {corner} | {t_r*1e12:.0f} ps | {t_r/tau:.1f} | {human(m)} | {human(m / fleet)} |")

    # Stage count per clock and corner. The last example uses a low-power process flavour (tau x3.4).
    low = (a.tau_low_v, a.t_overhead_low_v)
    nom = (a.tau, a.t_overhead)
    if a.f_clk:
        picks = [(a.f_clk, *nom, "nominal"), (a.f_clk, *low, "low voltage")]
    else:
        picks = [(1e9, *nom, "nominal"), (1e9, *low, "low voltage"), (3e9, *nom, "nominal"),
                 (1e9, 3.4 * low[0], low[1], "low voltage, low-power flavour")]
    print(f"\nStages needed for a fleet MTBF of {a.target_years:g} years\n")
    print("| f_clk | Corner | tau | Settling needed | One stage gives | Stages | Fleet MTBF |")
    print("|---|---|---|---|---|---|---|")
    for f, tau, ovh, corner in picks:
        n, need, per = pick_stages(f, a.f_data, tau, a.t_w, ovh, a.t_unc, a.target_years * YEAR * fleet)
        m, _ = mtbf_seconds(f, a.f_data, n, tau, a.t_w, ovh, a.t_unc)
        print(f"| {f/1e9:g} GHz | {corner} | {tau*1e12:.0f} ps | {need*1e12:,.0f} ps | {per*1e12:.0f} ps "
              f"| {n} | {human(m / fleet)} |")


if __name__ == "__main__":
    main()
