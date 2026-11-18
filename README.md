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
| Study, in dependency order | `cdc/` chapters, numbered `00_` → `03_` |
| Synthesizable reference code | `cdc/rtl/` |
| Self-checking testbenches | `cdc/tb/` |
| Interview drill questions | `cdc/interview/` |
| Pre-interview revision (one page per topic) | `revision/` |
| Citations (one entry per source, referenced by key) | `references/` |
| Blog posts derived from chapters | `blog/drafts/` |
| Chapter skeleton to copy | `templates/chapter_template.md` |

## Topics

| # | Topic | Status |
|---|---|---|
| 1 | [Clock Domain Crossing (CDC)](cdc/README.md) | in progress |
| 2 | Reset design and RDC | planned (CDC chapter 11 is the bridge) |
| 3 | Low-power RTL (clock gating, power domains) | planned |
| 4 | Pipelining and timing closure from RTL | planned |

## Running the code

*(Planned: the sim flow is added with the first chapter that has code.)*
Requires `iverilog` (simulation) and `yosys` (lint/synthesis sanity check).

```sh
make -C sim list          # list available tests
make -C sim sync_2ff      # run one testbench
make -C sim all           # run every testbench
make -C sim lint          # yosys parse + synth check of all RTL
```

## Conventions

- Writing rules: [STYLE_GUIDE.md](STYLE_GUIDE.md)
- Citations: keys like `[Cummings08]`, defined in
  [references/cdc.md](references/cdc.md). Never cite a URL inline. Cite the key.
- RTL: SystemVerilog-2012 subset that both `iverilog -g2012` and `yosys` accept.
