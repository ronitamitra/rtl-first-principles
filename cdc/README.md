# Clock Domain Crossing (CDC)

A modern SoC runs dozens of clocks, and every signal passed from one clock to another can be sampled
at the wrong moment. This series explains what fails when that happens, which structures prevent it,
and what each one costs, with a runnable testbench behind every claim.

**Start here:** [01 · Clock sources](01_clock_sources.md) → [05 · Metastability and MTBF](05_metastability_mtbf.md) → [04 · CDC failure modes](04_failure_modes.md) → [06 · Synchronizers](06_synchronizers.md).
Chapters are numbered by topic; this is the order in which each builds on the last.

## Written

| Chapter | The question it answers | Code |
|---|---|---|
| [01 · Clock sources](01_clock_sources.md) | Why does an SoC have dozens of clocks, and which clock pairs need CDC hardware? | [Figure script](../tools/figs_ch01.py) |
| [05 · Metastability and MTBF](05_metastability_mtbf.md) | Why can't metastability be prevented, and how rare must failures be across a fleet of chips? | [MTBF calculator](../tools/mtbf.py) |
| [04 · CDC failure modes](04_failure_modes.md) | What still goes wrong with a synchronizer in place: lost and duplicated pulses, corrupted buses, diverging copies, glitches. Why does RTL simulation pass anyway? | [Failure testbench](tb/tb_cdc_failures.sv) · `make -C sim ch04` |
| [06 · Synchronizers](06_synchronizers.md) | What does each stage buy (measured), how many stages are enough, and what can synthesis, DFT or placement break? | [`cdc_sync`](rtl/cdc_sync.sv) + [metastability-model testbench](tb/tb_cdc_sync.sv) · `make -C sim ch06` |

All four are drafts: complete, and open to corrections.

## Coming next

| Chapter | Topic |
|---|---|
| 07 · Single-bit crossings | Required pulse width; toggle and pulse synchronizers; edge detectors; req/ack handshake |
| 03A · Timing window and STA | How STA times clock pairs; clock groups; false path vs max delay |
| 08 · Multi-bit crossings | Reconvergence; consolidation; MCP; mux recirculation; Gray codes |
| 09 · Asynchronous FIFO | Gray pointers; full/empty flags; depth calculation |
| 02 · Clock relationships | Synchronous, ratioed, mesochronous, plesiochronous, asynchronous |
| 03 · Dividers, enables, gating | Clock enable vs ICG vs divider; glitch-free clock mux |
| 10 · Constraints and signoff | Constraint recipe per structure; CDC tool flow; hierarchical signoff |
| 11 · Reset domain crossing | Reset synchronizer; recovery/removal; RDC |
| 12 · Low-power CDC | Power-domain crossings; isolation; level shifters |

Listed in writing order.

## How the series fits together

A flop samples correctly only if its input is stable in a small window around the clock edge. Inside
one clock domain, static timing analysis (STA) guarantees that. Between clocks with no fixed phase
relationship nothing can, so the capturing flop sometimes goes metastable. A synchronizer makes those
failures rare enough to ignore over a product's lifetime, but it does nothing for the functional
failures: pulses lost or counted twice, buses read as values the source never held, copies of one
signal that disagree for a cycle. CDC design handles both in six steps:

1. **Classify every clock pair:** only pairs with no fixed phase relationship need CDC hardware
   (chapters 1–3).
2. **Give metastability time to resolve:** synchronizers, with the stage count set by MTBF
   (chapters 5–6).
3. **Keep each crossing structurally clean:** leave the source domain from a flop, put nothing
   before the synchronizer, synchronize once and fan out (chapters 4, 6).
4. **Deliver every event exactly once:** pulse and toggle synchronizers, edge detection,
   handshakes (chapters 4, 7).
5. **Make at most one bit uncertain, or hold data stable while it is sampled:** Gray codes,
   multicycle-path (MCP) formulation, handshakes, asynchronous FIFOs (chapters 8–9).
6. **Tell STA and the CDC checker exactly what was built:** constraints, waivers, signoff
   (chapters 3A, 10).

Resets and power domains create crossings of their own, even between flops on one clock
(chapters 11–12).

Sources are listed in [references/cdc.md](../references/cdc.md).
