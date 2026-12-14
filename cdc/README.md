# Clock and Reset Domain Crossing (CDC + RDC)

> The crossing concepts every RTL design review and interview probes first, in nine chapters, each
> backed by runnable testbenches or scripts.

## Why an RTL designer must care

**The problem**
- Every SoC has many clocks: power-scaled blocks, an always-on domain, PCIe/USB interface clocks,
  DVFS clusters.
- STA guarantees stable sampling only when launch and capture clocks share a fixed phase
  relationship.
- Between unrelated clocks, a data change eventually lands on a sampling edge: the flop goes
  metastable or captures old/new unpredictably.

**What it breaks**
- Interrupts lost, or requests executed twice
- FIFO pointers misread: overflow or stale data
- Two blocks a cycle apart: handshake deadlock
- A glitch read as "idle": a block powered down mid-transfer
- A reset in one domain corrupting state in another, even on the same clock

**Why it is your job, not the back end's**
- **No later step can fix it.** Synthesis, STA and P&R can't add a synchronizer or FIFO. After
  tape-out it means an ECO or a respin.
- **Your regression will pass.** Zero-delay RTL simulation hides most CDC bugs (chapter 3).
- **It is a micro-architecture choice.** Synchronizer latency, handshake throughput and FIFO area
  are decided when the block is designed.
- **Only you know the intent.** Static config, back-to-back pulses, signals that must arrive
  together: you write the constraints and sign the waivers.
- **Your IP will meet clocks you never saw.** At SoC integration, its CDC structures decide how
  smoothly it goes.

**Bottom line:** a CDC fix in RTL costs minutes; the same bug in silicon costs weeks and possibly a
new mask set.

## Key aspects at a glance

| Aspect | Standard method | Ch |
|---|---|---|
| Classify every clock pair | Clocking spec; clock groups and generated clocks in SDC | 1 |
| Give metastability time to resolve | Synchronizer, stage count set by an MTBF target | 2, 4 |
| Keep each crossing structurally clean | Flop at the source, nothing before the synchronizer, synchronize once and fan out | 3, 4 |
| Deliver every event exactly once | Toggle/pulse synchronizers, edge detection, handshakes | 5 |
| Keep multi-bit values coherent | Gray code, MCP, handshake, asynchronous FIFO | 6, 7 |
| Treat resets as crossings too | Reset synchronizers, RDC checks | 8 |
| Tell STA and the checker what was built | Max-delay constraints, CDC/RDC checks, reviewed waivers | 9 |

## Chapters

Read them in order.

**Progress:** ✅ ✅ ✅ ✅ ⬜ ⬜ ⬜ ⬜ ⬜ &nbsp; 4 of 9 written

### Part 1 · Foundations ✅

| # | Chapter | The question it answers | Read | Run it |
|---|---|---|---|---|
| 1 | [Clock sources](01_clock_sources.md) | Why does an SoC have dozens of clocks, and which pairs need CDC hardware? | 9 min | — |
| 2 | [Metastability and MTBF](02_metastability_mtbf.md) | Why can't metastability be prevented, and how rare must failures be? | 7 min | [`mtbf.py`](../tools/mtbf.py) |
| 3 | [CDC failure modes](03_failure_modes.md) | What still breaks with a synchronizer in place, and why does RTL simulation pass? | 15 min | [`make -C sim ch03`](tb/tb_cdc_failures.sv) |
| 4 | [Synchronizers](04_synchronizers.md) | What does each stage buy, how many are enough, and what can implementation break? | 13 min | [`make -C sim ch04`](tb/tb_cdc_sync.sv) |

### Part 2 · Crossing structures ⏭️ next

| # | Chapter | Covers |
|---|---|---|
| 5 | Single-bit crossings | Required pulse width · toggle and pulse synchronizers · edge detectors · req/ack handshake |
| 6 | Multi-bit crossings | Gray code · MCP formulation · mux recirculation · quasi-static signals |
| 7 | Asynchronous FIFO | Gray pointers · full/empty flags · depth calculation |

### Part 3 · Resets and signoff ⬜

| # | Chapter | Covers |
|---|---|---|
| 8 | Reset domain crossing | Reset synchronizer · recovery/removal · RDC failures and checks |
| 9 | Constraints and signoff | How STA treats clock pairs · max-delay recipes per structure · CDC/RDC tool flow and waivers |

Clock dividers, clock enables, clock gating, glitch-free clock muxes and power-domain crossings
belong to the **Low-power RTL** series, which follows this one.

---

Interview Q&A, in progress, lives in [`interview/`](interview/). Sources are listed in
[references/cdc.md](../references/cdc.md).
