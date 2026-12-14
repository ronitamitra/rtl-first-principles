# RTL First Principles

*By Ronita Mitra*

Front-end RTL design explained from the physics up, backed by runnable testbenches and scripts.
The first series covers **clock and reset domain crossing (CDC + RDC)**: why a flop sampling another
clock's signal can fail, what each standard structure costs in timing, power and area, and how to
prove it works. New to CDC? Start with
[what a CDC is and why interviewers ask about it](cdc/README.md).

![Metastable events per synchronizer stage, measured in simulation against the MTBF formula](cdc/figures/ch04_measured.svg)

*A synchronizer stage model, run for one million cycles: each stage divides the failure count by
the factor the mean-time-between-failures (MTBF) formula predicts, and 0.4 ns of logic between stages costs 7×
([chapter 4](cdc/04_synchronizers.md)).*

## What's here now

| # | Chapter | The question it answers | Read | Run it |
|---|---|---|---|---|
| 1 | [Clock sources](cdc/01_clock_sources.md) | Why does an SoC have dozens of clocks, and which pairs need CDC hardware? | 11 min | — |
| 2 | [Metastability and MTBF](cdc/02_metastability_mtbf.md) | Why can't metastability be prevented, and how rare must failures be? | 8 min | `python3 tools/mtbf.py` |
| 3 | [CDC failure modes](cdc/03_failure_modes.md) | What still breaks with a synchronizer in place, and why does RTL simulation pass? | 15 min | `make -C sim ch03` |
| 4 | [Synchronizers](cdc/04_synchronizers.md) | What does each stage buy, how many are enough, and what can implementation break? | 14 min | `make -C sim ch04` |

The full CDC + RDC series (9 chapters) is in [cdc/README.md](cdc/README.md).

## Quick start

Needs [Icarus Verilog](https://steveicarus.github.io/iverilog/) 12+,
[Yosys](https://yosyshq.net/yosys/) and Python 3.

```sh
brew install icarus-verilog yosys        # macOS; on Ubuntu 24.04: sudo apt install iverilog yosys
make -C sim all                          # every testbench and the lint check
```

Every testbench checks its own numbers against the chapter and exits non-zero on a mismatch. A
clean run ends with:

```
  CHECK PASS: results match chapter 3
  CHECK PASS: results match chapter 3
  CHECK PASS: results match chapter 4
  CHECK PASS: results match chapter 4
lint: OK (cdc_sync synthesizes to 2 flops and nothing else)
```

`make -C sim list` shows the individual targets.

## Repository layout

| Folder | Contents |
|---|---|
| `cdc/` | Chapters and their figures |
| `cdc/rtl/` | Synthesizable reference RTL |
| `cdc/tb/` | Self-checking testbenches and simulation models |
| `sim/` | Simulation and lint targets |
| `tools/` | Figure generators and calculators |
| `references/` | Bibliography for each series |

## Roadmap

| Series | Status |
|---|---|
| CDC + RDC | 4 of 9 chapters written; single-bit crossings next |
| Low-power RTL | Clock dividers, enables and gating · glitch-free clock mux · power-domain crossings |
| Pipelining and timing closure from RTL | Planned |

## About

Written by **Ronita Mitra** ([@ronitamitra](https://github.com/ronitamitra)), a senior ASIC RTL
engineer documenting front-end design from first principles, verified in simulation.
Corrections and questions are welcome as GitHub issues. Writing rules are in [STYLE_GUIDE.md](STYLE_GUIDE.md); RTL uses the
SystemVerilog-2012 subset that both Icarus Verilog and Yosys accept.

Code (`.sv`, `.py`, `Makefile`) is under the [MIT licence](LICENSE). Text and figures are under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
