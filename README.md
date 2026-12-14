# RTL First Principles

A golden reference for front-end RTL design, written for a **senior ASIC RTL
engineer** coming back to a topic for interviews, a new project, or to revise
concepts.

Every concept is taught through **what it does to the design**, not as a
definition. Every design choice is justified in terms of **timing, power, and
area** (T/P/A).

## How this repo is used

| Purpose | Where |
|---|---|
| Study, in dependency order | `cdc/` chapters, numbered `01_` to `12_` (start at [cdc/README.md](cdc/README.md)) |
| Synthesizable reference code | `cdc/rtl/` |
| Self-checking testbenches and simulation models | `cdc/tb/` |
| Simulation and lint targets | `sim/Makefile` |
| Figure generators and calculators (for example `mtbf.py`) | `tools/` |
| Interview drill questions | `cdc/interview/` |
| Citations (one entry per source, referenced by key) | `references/` |
| Chapter skeleton to copy | `templates/chapter_template.md` |

## Topics

| # | Topic | Status |
|---|---|---|
| 1 | [Clock Domain Crossing (CDC)](cdc/README.md) | in progress |
| 2 | Reset design and RDC | planned (CDC chapter 11 is the bridge) |
| 3 | Low-power RTL (clock gating, power domains) | planned |
| 4 | Pipelining and timing closure from RTL | planned |

## Running the code

Requires [Icarus Verilog](https://steveicarus.github.io/iverilog/) 12+ (simulation),
[Yosys](https://yosyshq.net/yosys/) (lint) and Python 3 (figures, MTBF calculator).
Every testbench checks its own results and exits non-zero on a mismatch.

```sh
make -C sim list          # list the targets
make -C sim ch04          # chapter 4: CDC failure modes, RTL vs physical model
make -C sim ch06          # chapter 6: synchronizer, RTL vs metastability model
make -C sim lint          # yosys synthesis check of cdc/rtl
make -C sim all           # everything
python3 tools/mtbf.py     # chapter 5: MTBF table (--help for your own numbers)
```

## Conventions

- Writing rules: [STYLE_GUIDE.md](STYLE_GUIDE.md)
- Citations: keys like `[Cummings08]`, defined in
  [references/cdc.md](references/cdc.md). Never cite a URL inline. Cite the key.
- RTL: SystemVerilog-2012 subset that both `iverilog -g2012` and `yosys` accept.
