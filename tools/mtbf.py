#!/usr/bin/env python3
"""MTBF of an N-flop synchronizer, per synchronizer and across a fleet.

    MTBF = exp(t_r / tau) / (T_W * f_clk * f_data)
    t_r  = (stages - 1) * (T_clk - t_cq - t_su - t_unc)   resolution time, no logic between stages
    t_unc = clock skew + jitter between the stages (clock uncertainty)

Run:  python3 tools/mtbf.py            prints the chapter-2 table
      python3 tools/mtbf.py --help     shows how to try your own numbers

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


if __name__ == "__main__":
    main()
