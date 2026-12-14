# RTL First Principles

*By Ronita Mitra*

Front-end RTL design explained from the physics up, backed by runnable
testbenches and scripts. The first series covers **clock domain crossing (CDC)**: why a flop
sampling another clock's signal can fail, what each standard structure costs in timing, power and area, and how to prove it
works. New to CDC? Start with [why an RTL designer must care](cdc/README.md#why-an-rtl-designer-must-care).

![Metastable events per synchronizer stage, measured in simulation against the MTBF formula](cdc/figures/ch06_measured.svg)

*A synchronizer stage model, run for one million cycles: each stage divides the failure count by
the factor the MTBF formula predicts, and 0.4 ns of logic between stages costs 7×
([chapter 6](cdc/06_synchronizers.md)).*

## What's here now

| Read | The question it answers | Run it |
|---|---|---|
| [01 · Clock sources](cdc/01_clock_sources.md) | Why does an SoC have dozens of clocks, and which pairs need CDC hardware? | — |
| [05 · Metastability and MTBF](cdc/05_metastability_mtbf.md) | Why can't metastability be prevented, and how rare must failures be across a fleet of chips? | `python3 tools/mtbf.py` |
| [04 · CDC failure modes](cdc/04_failure_modes.md) | What still goes wrong with a synchronizer in place, and why does RTL simulation pass anyway? | `make -C sim ch04` |
| [06 · Synchronizers](cdc/06_synchronizers.md) | What does each synchronizer stage buy, and what can synthesis, DFT or placement break? | `make -C sim ch06` |

Read them in this order: 01 → 05 → 04 → 06. The full CDC series, with what comes next, is in
[cdc/README.md](cdc/README.md).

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
  CHECK PASS: results match chapter 4
  CHECK PASS: results match chapter 4
  CHECK PASS: results match chapter 6
  CHECK PASS: results match chapter 6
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

CDC is in progress (4 of 13 chapters written). Planned series after it: reset design and RDC,
low-power RTL, and pipelining and timing closure from RTL.

## About

Written by **Ronita Mitra** ([@ronitamitra](https://github.com/ronitamitra)), a senior ASIC RTL
engineer documenting front-end design from first principles, verified in simulation. Corrections and questions are welcome as GitHub
issues. Writing rules are in [STYLE_GUIDE.md](STYLE_GUIDE.md); RTL uses the
SystemVerilog-2012 subset that both Icarus Verilog and Yosys accept.

Code (`.sv`, `.py`, `Makefile`) is under the [MIT licence](LICENSE). Text and figures are under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
