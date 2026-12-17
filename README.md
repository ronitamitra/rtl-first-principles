# RTL First Principles

*By Ronita Mitra*

Front-end RTL design explained from the physics up, backed by runnable testbenches and scripts.
The first series covers **clock and reset domain crossing (CDC + RDC)**: why a flop sampling another
clock's signal can fail, what each standard structure costs in timing, power and area, and how to
prove it works. New to CDC? Start with
[what a CDC is and why interviewers ask about it](cdc/README.md).

![Metastable events per synchronizer stage, measured in simulation against the MTBF formula](cdc/04-synchronizers/figures/ch04_measured.svg)

*A synchronizer stage model, run for one million cycles: each stage divides the failure count by
the factor the mean-time-between-failures (MTBF) formula predicts, and 0.4 ns of logic between stages costs 7×
([chapter 4](cdc/04-synchronizers/)).*

## What's here now

| # | Chapter | The question it answers | Read | Run it |
|---|---|---|---|---|
| 1 | [Clock sources](cdc/01-clock-sources/) | Why does an SoC have dozens of clocks, and which pairs need CDC hardware? | 12 min | — |
| 2 | [Metastability](cdc/02-metastability/) | Why can't metastability be prevented, and how rare must failures be? | 8 min | `python3 tools/mtbf.py` |
| 3 | [Functional CDC bugs](cdc/03-functional-cdc-bugs/) | What still breaks with a synchronizer in place, and why does RTL simulation pass? | 7 min | `make -C sim ch03` |
| 4 | [Synchronizers](cdc/04-synchronizers/) | What does each stage buy, how many are enough, and what can implementation break? | 10 min | `make -C sim ch04` |
| 5 | [Single-bit crossings](cdc/05-single-bit/) | How does an event cross exactly once, slow to fast and fast to slow? | 8 min | `make -C sim ch05` |
| 6 | [Multi-bit crossings](cdc/06-multi-bit/) | How does a bus cross without the destination reading a value that never existed? | 10 min | `make -C sim ch06` |
| 7 | [Asynchronous FIFO](cdc/07-async-fifo/) | How does a stream cross at full rate, and how deep must the FIFO be? | 9 min | `make -C sim ch07` |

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
  CHECK PASS: results match chapter 5
  CHECK PASS: results match chapter 5
  CHECK PASS: results match chapter 6
  CHECK PASS: results match chapter 6
  CHECK PASS: results match chapter 7
  CHECK PASS: results match chapter 7
lint: OK (cdc_sync synthesizes to 2 flops and nothing else)
lint: OK (cdc_pulse_sync synthesizes to 4 flops)
lint: OK (cdc_handshake synthesizes to 6 flops, 2-phase and 4-phase)
lint: OK (cdc_mcp, 32 bits: 2 x 32 data flops + valid + 6 handshake flops = 71, both modes)
lint: OK (cdc_gray_sync, 8 bits: 8 Gray flops + 8 x 2 synchronizer flops = 24)
lint: OK (cdc_async_fifo, 16 x 32: 512 RAM + 2 x (5 binary + 4 Gray, MSB shared) + 2 flags + 2 x 5 x 2 sync = 552)
```

`make -C sim list` shows the individual targets.

## Repository layout

| Folder | Contents |
|---|---|
| `cdc/NN-topic/` | One folder per chapter: the chapter (`README.md`), its figures and interview Q&A |
| `cdc/rtl/` | Synthesizable reference RTL |
| `cdc/tb/` | Self-checking testbenches and simulation models |
| `sim/` | Simulation and lint targets |
| `tools/` | Figure generators and calculators |
| `references/` | Bibliography for each series |

## Roadmap

| Series | Status |
|---|---|
| CDC + RDC | 7 of 9 chapters written; reset domain crossing next |
| Low-power RTL | Clock dividers, enables and gating · glitch-free clock mux · power-domain crossings |
| Pipelining and timing closure from RTL | Planned |

## About

Written by **Ronita Mitra** ([@ronitamitra](https://github.com/ronitamitra)), a senior ASIC RTL
engineer documenting front-end design from first principles, verified in simulation.
Corrections and questions are welcome as GitHub issues. Writing rules are in [STYLE_GUIDE.md](STYLE_GUIDE.md); RTL uses the
SystemVerilog-2012 subset that both Icarus Verilog and Yosys accept.

Code (`.sv`, `.py`, `Makefile`) is under the [MIT licence](LICENSE). Text and figures are under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
