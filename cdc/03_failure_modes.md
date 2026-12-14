# 03 — CDC failure modes

> **Status:** draft for review · **Prerequisites:** [01 — Clock sources](01_clock_sources.md), [02 — Metastability and MTBF](02_metastability_mtbf.md) · **Code:** [`cdc/tb/tb_cdc_failures.sv`](tb/tb_cdc_failures.sv), run with `make -C sim ch03`

A synchronizer makes an asynchronous crossing safe from metastability (chapter 2). It does not make
the crossing functionally correct. Silicon escapes from CDC bugs are almost never a flop stuck at
V_DD/2. They are a pulse that never arrived, a request executed twice, a pointer read as a value it
never held, or two blocks that disagree for one cycle. Each follows from how a destination domain
samples a signal it does not share a clock with, and most of them pass zero-delay RTL simulation.
Each failure mode has one mechanism and one structure that removes it, and RTL regressions miss
most of them because zero-delay simulation never samples a signal mid-transition. A testbench
reproduces the five basic ones.

## 3.1 What a crossing delivers

Every failure in this chapter follows from three facts about an asynchronous crossing:

1. **The destination sees the signal only at its own edges.** Anything that happens between two
   destination edges is invisible to it. Anything that lasts across several edges is seen several
   times.
2. **A value that changes near an edge resolves to either the old or the new value.** After the
   synchronizer the result is clean, but its arrival time is uncertain by ±1 destination cycle
   (chapter 2).
3. **Separate wires and separate synchronizers resolve independently.** Two bits that changed on
   the same source edge can be captured on different destination edges.

| Failure | Fact | Typical victim |
|---|---|---|
| Data loss | 1 | Short pulse from a fast domain into a slow one |
| Duplication | 1 | Pulse or level used as an event in a faster domain |
| Multi-bit skew | 2, 3 | Counter, pointer or data bus crossed bit by bit |
| Divergence, reconvergence | 2, 3 | One signal synchronized twice; related signals synchronized separately |
| Glitch | 1, 2 | Combinational logic between the source flop and the synchronizer |

## 3.2 Data loss: fast to slow

A pulse is captured only if a destination edge samples it while it is stable. A pulse narrower
than the destination period can fall entirely between two edges.

![A 2.5 ns pulse falls between 100 MHz edges and is lost; a second pulse overlaps an edge and is captured](figures/ch03_pulse_loss.svg)

A 400 MHz DMA engine that signals "transfer done" with a one-cycle pulse into a 100 MHz interrupt
controller loses about three interrupts in four. The testbench measures 259 of 1000 received. The
loss rate is the pulse width divided by the destination period, so it changes with the clock
ratio. Under DVFS the ratio moves at runtime: a crossing that works at nominal frequencies can drop
events once the destination is scaled down.

Making the pulse longer than one destination period is necessary, not sufficient. To be sampled
at a clean edge the signal must span a full destination period plus the sampling window. Practice
is to hold it for at least 1.5 destination periods at the slowest destination frequency (chapter 5).
Stretching fixes the width but not the rate: two events closer together than the synchronizer
latency merge into one. Event streams need a toggle synchronizer or a request/acknowledge handshake
(chapter 5).

## 3.3 Duplication: slow to fast

The destination samples a signal once per destination cycle. A pulse that lasts one slow cycle is
seen high on every fast edge it spans.

![A 100 MHz pulse stays high for four 400 MHz cycles; counting the level counts it four times](figures/ch03_duplication.svg)

The synchronized level is correct. The failure is in the consumer: logic that treats "high this
cycle" as "one event" acts once per destination cycle. A CPU writes a start bit through the
100 MHz APB configuration bus into a 400 MHz DMA engine, and the engine launches four descriptors.
A credit return counted four times lets the sender overrun the receiver's buffer. The testbench
counts 3994 events for 1000 pulses.

The event is the edge of the synchronized signal, not its level. An edge detector after the
synchronizer (one flop and one gate) produces a single-cycle pulse per event (chapter 5).

## 3.4 Multi-bit skew: values that never existed

Each bit of a bus travels on its own wire with its own delay, and each bit has its own first
synchronizer flop. When several bits change together, a destination edge can land after some bits
have arrived and before others, or inside the window of some bits and not others. The captured word
is then a mix of old and new bits.

![Counter steps 7 to 8; a destination edge between bit arrivals captures 1110 = 14](figures/ch03_bus_skew.svg)

The figure exaggerates the skew for readability. On silicon it is a few hundred picoseconds of
routing and clock-to-Q difference, and STA does not bound it on an asynchronous path unless the
path is constrained (chapter 9). Metastability makes it worse: even with zero skew, every bit that
changes inside the window resolves to old or new independently.

A binary counter is the worst case, because one increment can flip every bit (0111 → 1000, or
1111 → 0000). The testbench crosses a 4-bit binary counter bit by bit and reads 60 values that were
never in the source in 1000 steps, including 1 → 2 read as 0 and 3 → 4 read as 6. If that counter
is an asynchronous FIFO write pointer, the read side computes a wrong fill level: it reads entries
that were never written, or reports empty while data is waiting.

The fixes make at most one bit uncertain, or hold the data stable while one control signal crosses:

- **Gray code** for values that step by ±1, such as FIFO pointers. One bit changes per step, so a
  sample is either the old or the new value. The same skew model gives 0 bad values (chapter 6).
- **Multicycle-path (MCP) formulation or handshake** for arbitrary data: hold the bus stable, cross
  one synchronized control, then sample the bus (chapter 6).
- **Asynchronous FIFO** for data streams (chapter 7).

Configuration registers written only while the consumer is idle (quasi-static signals) are the one
accepted exception. That relies on a protocol guarantee, which must be stated and checked
(chapter 6).

## 3.5 Divergence and reconvergence: incoherent copies

Two synchronizers fed by the same signal do not resolve together. Each one independently adds
0 or 1 destination cycle of latency, and on silicon the two inputs also arrive at slightly
different times.

- **Divergence:** one source signal is synchronized separately in two places. For one cycle the two
  copies disagree.
- **Reconvergence:** signals that were synchronized separately are combined again downstream. For
  one cycle the combination is one the source never produced. A bus crossed bit by bit (§3.4) is
  the extreme case: every bit is its own synchronizer, and the bits reconverge in the consumer.

![One go signal enters two 2FF synchronizers; go_a rises one cycle before go_b](figures/ch03_divergence.svg)

The disagreement lasts one cycle, which is enough when the two consumers run a joint protocol. A
power-down request from the PMU, synchronized separately in a CPU cluster's clock controller and in
its L2 cache controller, lets one block enter its low-power handshake a cycle before the other. If
the protocol assumes they move together, the handshake can deadlock. In the testbench, two copies
of one signal disagree on 108 destination cycles across 1000 transitions.

Synchronize once and fan the synchronized signal out (chapter 4). For signals that must arrive
together, combine them in the source domain into one control, or carry them with an MCP or
handshake structure (chapter 6).

## 3.6 Glitches from logic before the crossing

Inside one clock domain, a combinational glitch is harmless: STA guarantees the output settles
before the next capture edge, so no flop ever samples the glitch. A destination domain samples at
arbitrary times relative to the source, so it samples glitches too.

![busy = a OR b glitches low when a falls before b rises; a destination edge samples the glitch as idle](figures/ch03_glitch.svg)

An always-on power controller reads `busy = dma_busy | xfer_pending` from a 400 MHz subsystem to
decide when to power it down. When one flop clears on the same edge that the other sets, `busy`
can dip low for a fraction of a nanosecond. If a destination edge lands in the dip, the controller
sees "idle" and gates power in the middle of a transfer. In the testbench, 66 false idle cycles are
seen in 1000 swaps, and none when `busy` is flopped in the source domain.

Glitches also raise the transition rate f_data on the crossing wire, which lowers MTBF
(chapter 2). Logic optimization can restructure a hazard-free RTL expression into a glitchy netlist,
so the rule is structural: a crossing must leave the source domain directly from a flop (chapter 4).

> **Timing:** +1 source cycle of latency. **Power:** one flop toggling at the signal's rate.
> **Area:** one flop per crossing signal.

### Multi-clock fan-in

Logic before a crossing is worse when its inputs come from two clock domains. With one source clock,
the inputs change together and the output glitches only just after a source edge. With two, the inputs
change at any offset from each other, so the output can produce a pulse of any width at any time. No
clock owns that output: a flop in either source domain would sample the other domain's signal
asynchronously.

![idle = cpu_idle AND dma_idle merges two clock domains before the synchronizer and produces a runt pulse; the fix synchronizes cpu_idle into clk_dma, computes idle there and flops it](figures/ch03_multiclock_fanin.svg)

A power controller reads `idle = cpu_idle & dma_idle`, with `cpu_idle` on the CPU clock and `dma_idle`
on the DMA clock. If `cpu_idle` rises just before `dma_idle` falls, `idle` pulses high and the
controller can sample it.

Bring the signals into one domain first: synchronize `cpu_idle` into the DMA domain, compute `idle`
there, flop it, then cross once. This removes the runt pulse, but it does not order events that start
on different clocks. When the CPU hands work to the DMA, it must hold `cpu_idle` low until the DMA
reports busy.

> **Timing:** one more synchronizer latency (2–3 DMA cycles) plus one flop. **Power:** one extra
> synchronizer and one flop. **Area:** 3 flops.

## 3.7 Why zero-delay RTL simulation misses them

An RTL simulator has no setup/hold window, no wire delay and no metastability. A flop takes exactly
the value present at its clock edge. Every bit of a bus driven by flops on the same edge changes in
the same time step. Combinational logic settles in zero time, so a glitch has zero width and no
destination edge can land in it. The RTL model of the crossing is therefore an ideal sampler, and
only the failures caused by sampling rate (fact 1) can show.

The testbench runs every experiment twice: once as zero-delay RTL, and once with per-wire delays
and a first-flop model that resolves to the old or new value at random when D changes less than
50 ps before the edge.

| Experiment | RTL build: broken | Physical model: broken | Physical model: fixed |
|---|---|---|---|
| E1 pulse 400 → 100 MHz, events received | 259 / 1000 | 257 / 1000 | 1000 / 1000 (toggle) |
| E2 pulse 100 → 400 MHz, events counted | 3994 / 1000 | 3993 / 1000 | 1000 / 1000 (edge detect) |
| E3 4-bit counter, values never held by source | 0 | 60 | 0 (Gray) |
| E4 cycles two copies of one signal disagree | 0 | 108 | 0 (one synchronizer) |
| E5 false idle cycles from `a \| b` | 0 | 66 | 0 (flopped in source) |

`make -C sim ch03` builds and runs both versions with Icarus Verilog. The testbench checks every
count against this table and exits non-zero on a mismatch. The physical model's window is larger
than a real cell's aperture so that events appear within 1000 transfers; the mechanism is the same.

- **Loss and duplication** appear in RTL simulation, but only if the stimulus exercises them: pulses
  at the real width, at the worst clock ratio, with enough events.
- **Skew, divergence, reconvergence and glitches** never appear in zero-delay RTL. In this
  testbench every broken structure in E3–E5 passes.
- **Integer-ratio testbench clocks** (100 and 400 MHz both started at time 0) put source and
  destination edges in the same time step. The captured value then depends on simulator event
  ordering, not on the design. Asynchronous clocks in a testbench need non-integer periods or a
  phase offset.

Gate-level simulation with SDF delays shows skew and glitches. But the first synchronizer flop then
reports timing violations and drives X, which must be handled explicitly (chapter 9).

## 3.8 How each failure is caught

None of these failures is reliably found by running more RTL tests. CDC verification combines a
structural check of the netlist with checks of the protocol around each crossing (chapter 9).

| Failure | Structural CDC check | Functional check |
|---|---|---|
| Missing synchronizer | Unsynchronized crossing | n/a (structural only) |
| Data loss | Fast-to-slow pulse crossing (if clock frequencies are specified) | Assertion: source pulse width ≥ required destination cycles; handshake protocol checks |
| Duplication | n/a: the synchronizer is correct, the consumer is not | Scoreboard: events sent = events received |
| Multi-bit skew | Bus synchronized bit by bit; no recognized scheme | Assertion: Gray value changes by one bit per step; data stable while request is pending |
| Divergence | Same signal synchronized more than once | Metastability injection: random ±1-cycle delay on each synchronizer output |
| Reconvergence | Synchronized signals reconverging downstream | Metastability injection; formal |
| Glitch | Combinational logic before the synchronizer | Gate-level simulation with SDF |
| Multi-clock fan-in | Sources from more than one clock domain reach one synchronizer | Assertion on the handoff order between the source domains |

The structural check finds the structure. Whether the structure is used correctly (the pulse is wide
enough, the data is held long enough, the consumer edge-detects) is a functional property. It needs
an assertion, a scoreboard, metastability injection or formal proof.

## 3.9 Project hook: review every crossing for these failures

For each signal that crosses, answer the questions in order. The first "yes" sets the structure.

| Question | Failure to rule out | Structure | Timing | Power | Area |
|---|---|---|---|---|---|
| Does it leave the source through logic, not a flop? | Glitch | Flop in the source domain (ch 4) | +1 source cycle | 1 flop | 1 flop |
| Is it computed from signals in more than one clock domain? | Multi-clock fan-in | Synchronize into one source domain, compute, flop, then cross (§3.6) | +1 synchronizer latency, +1 cycle | 3 flops | 3 flops |
| Is it more than one bit that must stay coherent? | Skew, reconvergence | Gray (±1 values), MCP or handshake, async FIFO (ch 6, 7) | Gray: none beyond the synchronizer; MCP: synchronizer latency per transfer | Gray encode/decode; MCP: control synchronizers only | Gray: XOR tree; MCP: holding register; FIFO: RAM + pointers |
| Is it a pulse, and can it be shorter than 1.5 destination periods at the worst ratio? | Data loss | Toggle synchronizer or req/ack handshake (ch 5) | 2–3 destination cycles; handshake limits event rate | 1 toggle flop + edge detector | 3–4 flops |
| Does the destination treat it as an event? | Duplication | Edge detect after the synchronizer (ch 5) | +1 destination cycle | 1 flop | 1 flop + gate |
| Is it synchronized in more than one place? | Divergence | One synchronizer, fanned out (ch 4) | None | Saves flops | Saves flops |
| Are separately synchronized signals combined downstream? | Reconvergence | Combine in the source domain into one control (ch 6) | None | Fewer synchronizers | Fewer synchronizers |

Then add the functional check from §3.8 for every crossing the structural tool cannot judge on its
own: pulse width, event count and data stability.

---

## Key takeaways

- A synchronizer removes metastability, not functional failure. Loss, duplication, skew, divergence, reconvergence and glitches all pass through a correct 2FF.
- A pulse is captured only if it spans a destination edge with its sampling window. Fast-to-slow pulses are lost, and the loss rate moves with the DVFS clock ratio.
- A slow pulse is seen on every fast edge it spans. The event in the destination is the edge of the synchronized signal, not its level.
- Bits and synchronizers resolve independently, so a bus crossed bit by bit can read a value the source never held, and two copies of one signal can disagree for a cycle. Gray code, MCP, handshakes and asynchronous FIFOs exist to prevent this.
- A crossing must leave the source domain from a flop: the destination samples glitches that source-domain STA ignores. Signals from two source clocks must be brought into one domain before they are combined.
- Zero-delay RTL simulation shows only loss and duplication. Skew, divergence, reconvergence and glitches need structural CDC checks, metastability injection, formal or gate-level simulation.
