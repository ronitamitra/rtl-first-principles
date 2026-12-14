# Crossing Clocks and Resets in Real Silicon

A clock domain crossing (CDC) is a signal launched by a flop on one clock and captured by a
flop on another, unrelated clock. A reset domain crossing (RDC) is the same problem for resets.
Bugs in either pass RTL simulation, and without the right structure and a CDC check they show up
only in the lab. These nine notes explain why crossings break, which RTL structures fix them,
and how to check each one with a testbench or script.

**Why interviewers ask about CDC and RDC first**
- **It tests hardware thinking, not syntax.** Zero-delay RTL simulation never shows a flop
  sampling a signal mid-change, so the candidate has to reason about the silicon.
- **One question covers the whole front end.** An asynchronous FIFO question touches flop
  physics, the latency and area trade-offs, and the timing constraints that sign it off.
- **A miss is expensive.** Synthesis, static timing analysis (STA) and place-and-route never
  insert a synchronizer. A missing one found after tape-out means a metal-layer fix (ECO) or a
  respin. In the 2018 Wilson Research Group survey, about a quarter of the ASIC projects that
  needed a respin listed clocking flaws among the causes.

## Chapters

**Progress:** 4 of 9 chapters written. Read them in order.

### Part 1 · Foundations (written)

| # | Chapter | The question it answers | Read | Run it |
|---|---|---|---|---|
| 1 | [Clock sources](01_clock_sources.md) | Why does an SoC have dozens of clocks, and which pairs need CDC hardware? | 12 min | — |
| 2 | [Metastability and MTBF](02_metastability_mtbf.md) | Why can't metastability be prevented, and how rare must failures be? | 8 min | [`mtbf.py`](../tools/mtbf.py) |
| 3 | [CDC failure modes](03_failure_modes.md) | What still breaks with a synchronizer in place, and why does RTL simulation pass? | 15 min | [`make -C sim ch03`](tb/tb_cdc_failures.sv) |
| 4 | [Synchronizers](04_synchronizers.md) | What does each stage buy, how many are enough, and what can implementation break? | 14 min | [`make -C sim ch04`](tb/tb_cdc_sync.sv) |

### Part 2 · Crossing structures (next)

| # | Chapter | Covers |
|---|---|---|
| 5 | Single-bit crossings | Required pulse width · toggle and pulse synchronizers · edge detectors · req/ack handshake |
| 6 | Multi-bit crossings | Gray code · MCP formulation · mux recirculation · quasi-static signals |
| 7 | Asynchronous FIFO | Gray pointers · full/empty flags · depth calculation |

### Part 3 · Resets and signoff (planned)

| # | Chapter | Covers |
|---|---|---|
| 8 | Reset domain crossing | Reset synchronizer · recovery/removal · RDC failures and checks |
| 9 | Constraints and signoff | How STA treats clock pairs · max-delay recipes per structure · CDC/RDC tool flow and waivers |

Clock dividers, clock enables, clock gating, glitch-free clock muxes, and power-domain crossings
belong to the **Low-power RTL** series that follows this one.

## The methods at a glance

| Problem | Standard method | Common mistake | Ch |
|---|---|---|---|
| Know which clock pairs are crossings | Classify every pair in the clocking spec and the timing constraints (SDC) | Assuming same frequency or same crystal means synchronous | 1 |
| Give a metastable flop time to settle | A synchronizer sized to a failure-rate (MTBF) target across every chip shipped | Keeping two flops when the clock gets faster or the voltage drops | 2, 4 |
| Keep each crossing structurally clean | Launch from a flop, no logic before the synchronizer, synchronize once and fan out | Driving a synchronizer from combinational logic (glitches) | 3, 4 |
| Deliver every event exactly once | Toggle and pulse synchronizers, edge detection, handshakes | Sending a one-cycle pulse from a fast clock to a slow one | 5 |
| Keep a multi-bit value coherent | Gray code, a held bus with a synchronized enable (MCP), handshakes, asynchronous FIFOs | Synchronizing a binary bus bit by bit | 6, 7 |
| Treat resets as crossings too | Reset synchronizers and RDC checks | Releasing an asynchronous reset without synchronizing its deassertion | 8 |
| Tell STA and the checker what was built | Max-delay and skew constraints, CDC and RDC checks, reviewed waivers | Using `set_clock_groups -asynchronous` with no delay or skew limit | 9 |

---

Interview Q&A lives in [`interview/`](interview/). Sources are listed in [references/cdc.md](../references/cdc.md).
