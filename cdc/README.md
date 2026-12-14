# Clock Domain Crossing (CDC)

A modern SoC runs dozens of clocks, and every signal passed from one clock to another can be sampled
at the wrong moment. This series explains what fails when that happens, which structures prevent it,
and what each one costs, backed by runnable testbenches and scripts.

## Why an RTL designer must care

**The problem**
- Every SoC has many clocks: power-scaled blocks, an always-on domain, PCIe/USB interface clocks,
  DVFS clusters (chapter 1).
- STA guarantees stable sampling only when launch and capture clocks share a fixed phase
  relationship.
- Between unrelated clocks, a data change eventually lands on a sampling edge: the flop goes
  metastable or captures old/new unpredictably.

**What it breaks**
- Interrupts lost, or requests executed twice
- FIFO pointers misread: overflow or stale data
- Two blocks a cycle apart: handshake deadlock
- A glitch read as "idle": a block powered down mid-transfer

**Why it is your job, not the back end's**
- **No later step can fix it.** Synthesis, STA and P&R can't add a synchronizer or FIFO. After
  tape-out it means an ECO or a respin.
- **Your regression will pass.** Zero-delay RTL simulation hides most CDC bugs (chapter 4).
- **It is a micro-architecture choice.** Synchronizer latency, handshake throughput and FIFO area
  are decided when the block is designed.
- **Only you know the intent.** Static config, back-to-back pulses, signals that must arrive
  together: you write the constraints and sign the waivers.
- **Your IP will meet clocks you never saw.** At SoC integration, its CDC structures decide how
  smoothly it goes.

**Bottom line:** a CDC fix in RTL costs minutes; the same bug in silicon costs weeks and possibly a
new mask set.

## Key aspects

| Aspect | What goes wrong without it | Standard method | Chapters |
|---|---|---|---|
| Classify every clock pair | Real crossings are missed, or STA chases violations that cannot be fixed | Clocking spec; clock groups and generated clocks in SDC | 1–3 |
| Give metastability time to resolve | An unresolved value reaches logic | Synchronizer, with the stage count set by an MTBF target | 5–6 |
| Keep each crossing structurally clean | Glitches are sampled; copies of one signal disagree | Leave the source from a flop, nothing before the synchronizer, synchronize once and fan out | 4, 6 |
| Deliver every event exactly once | Pulses lost in a slow domain or counted many times in a fast one | Toggle and pulse synchronizers, edge detection, req/ack handshake | 4, 7 |
| Keep multi-bit values coherent | A bus is read as a value the source never sent | Gray code, multicycle-path (MCP) formulation, handshake, asynchronous FIFO | 8–9 |
| Tell STA and the CDC checker what was built | Crossings ignored or mis-timed; skew on buses unbounded | Max-delay constraints, structural and functional CDC checks, reviewed waivers | 3A, 10 |
| Treat resets and power domains as crossings too | A reset or power-down in one domain corrupts another, even on the same clock | Reset synchronizers, RDC checks, isolation and level shifters | 11–12 |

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

Interview Q&A, in progress, lives in [`interview/`](interview/).

Sources are listed in [references/cdc.md](../references/cdc.md).
