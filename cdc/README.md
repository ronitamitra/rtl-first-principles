# Clock Domain Crossing (CDC)

A flop samples reliably only when its input is stable across a small window around the clock edge.
Within one clock domain, STA guarantees that on every path. Between clocks with no fixed phase
relationship no timing closure can guarantee it, so the capturing flop will sometimes go metastable.
CDC design handles that in three steps:

1. **Give metastability time to resolve:** synchronizers, sized by MTBF.
2. **Make sure at most one bit is uncertain, or the data is held stable while it is sampled:** Gray
   codes, multicycle-path (MCP) formulation, handshakes, asynchronous FIFOs.
3. **Tell STA and the CDC checker exactly what was built:** constraints, waivers, signoff.

## Chapters

| Chapter | Core topic | Code | Status |
|---|---|---|---|
| [01 · Clock sources](01_clock_sources.md) | Why SoCs have many clocks; phase relationship as the CDC test; classifying clock pairs; SoC clock map | Figure script | Done |
| 02 · Clock relationships | Synchronous, ratioed, mesochronous, plesiochronous, asynchronous; beat frequency; quasi-static signals | — | Planned |
| 03 · Dividers, enables, gating | Clock enable vs ICG vs divider cost; glitch-free clock mux | Glitch-free clock mux + testbench | Planned |
| 03A · Timing window and STA | Setup/hold window; how STA times clock pairs; clock groups; false path vs max-delay | SDC examples | Planned |
| [04 · CDC failure modes](04_failure_modes.md) | Data loss, duplication, multi-bit skew, divergence and reconvergence, glitches, multi-clock fan-in; why RTL simulation misses them | [Failure testbench](tb/tb_cdc_failures.sv) (`make -C sim ch04`) | Draft |
| [05 · Metastability and MTBF](05_metastability_mtbf.md) | How a flop resolves; MTBF formula; 2FF vs 3FF in numbers | [MTBF script](../tools/mtbf.py) | Draft |
| 06 · Synchronizers | 2FF/3FF design rules; synchronizer cells; placement | 2FF/3FF synchronizer + testbench | Planned |
| 07 · Single-bit crossings | Level, pulse and toggle synchronizers; req/ack handshake | Pulse sync, handshake + testbench | Planned |
| 08 · Multi-bit crossings | Reconvergence; consolidation; MCP; mux-recirculation; Gray codes | MCP, mux sync, Gray counter + testbench | Planned |
| 09 · Asynchronous FIFO | Gray pointers; full/empty flags; depth calculation | Parameterized async FIFO + testbench | Planned |
| 10 · Constraints and signoff | Constraint recipe per structure; CDC tool flow; IP vs SoC (hierarchical) signoff | SDC recipes | Planned |
| 11 · Reset domain crossing | Reset synchronizer; recovery/removal; RDC | Reset synchronizer + testbench | Planned |
| 12 · Low-power CDC | Power-domain crossings; isolation; level shifters; clock-gated synchronizers | — | Planned |

Interview Q&A for each chapter lives in [`interview/`](interview/).
