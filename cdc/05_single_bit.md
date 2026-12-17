# 05 — Single-bit crossings

**Run it:** `make -C sim ch05` ([RTL](rtl/cdc_pulse_sync.sv), [handshake](rtl/cdc_handshake.sv), [testbench](tb/tb_cdc_single_bit.sv))

A synchronizer (chapter 4) carries a level safely. Many single-bit crossings carry events instead: an
interrupt, a "start", a "done". The receiver must see each event exactly once, and whether a plain
synchronizer achieves that depends on one question: is the destination clock faster or slower than the
source?

One rule sits under every structure in this chapter:

> **The 1.5-period rule:** every level that carries an event must stay stable for at least 1.5
> destination clock periods, at the slowest destination clock. Then at least one destination edge
> samples it with no change inside its sampling window, whatever the phase between the clocks.

The structures differ only in who guarantees it: the signal itself (a level), the clocks (slow to fast),
the designer (stretching or toggle spacing) or the circuit (a handshake).

## 5.1 Level or event?

A **level** is a state the reader cares about right now, such as a phase-locked loop (PLL) lock or a
configuration bit held stable. It meets the rule by being held, so a bare `cdc_sync` (chapter 4) is
enough.

An **event** is a change the reader must count exactly once, such as a CPU `start` command or a direct
memory access (DMA) `done` interrupt. The same wire can be either; what decides it is what the
destination logic does with it. For an event, the clock ratio decides the structure.

## 5.2 Slow to fast: synchronizer plus edge detector

Here the clocks meet the rule by themselves. When the destination clock is at least 1.5 times faster
than the source, every source pulse lasts at least 1.5 destination periods, so the synchronizer always
captures it (often called the three-edge rule).
The only work left is counting each event once.

A 100 MHz CPU raises `start` for one 10 ns cycle into a 400 MHz DMA (2.5 ns period). Because the
synchronized level stays high for four DMA edges (chapter 3), an edge detector after `cdc_sync` turns
the rising edge into a single destination-cycle pulse:

![Schematic: start flop in clk_cpu, dashed boundary, FF1 and FF2 in clk_dma, a start_q flop and an AND gate with an inverted input. Waveforms: start_s is high for four cycles and start_p for one](figures/ch05_edge_detect.svg)

```systemverilog
cdc_sync u_cdc_start (.clk(clk_dma), .rst_n(rst_dma_n), .d(start_q_cpu), .q(start_s));
always @(posedge clk_dma or negedge rst_dma_n)
  if (!rst_dma_n) start_q <= 1'b0;
  else            start_q <= start_s;
assign start_p = start_s & ~start_q;    // one clk_dma cycle per request
```

**Worked numbers.** At 400 MHz, the DMA needs 1.5 × 2.5 ns = 3.75 ns, and the 10 ns pulse passes
easily. Move the destination to 120 MHz (8.33 ns): it needs 1.5 × 8.33 = 12.5 ns, so a 10 ns pulse is
too short. Even though 100 → 120 MHz looks "slow to fast" on paper, it must be treated as fast to slow
and held for 2 source cycles (20 ns).

> **Common mistake:** using the synchronized level directly as a start strobe. It stays high for
> several destination cycles, and every one of them counts as a new request.

> **Timing:** the edge detector adds one destination cycle. **Power:** one more clocked flop.
> **Area:** one flop and one gate.

## 5.3 Fast to slow: stretching the pulse

A pulse shorter than the destination period can fall entirely between two destination edges (chapter 3).
There are three fixes: stretch the pulse (this section), toggle a level (§5.4), or wait for an
acknowledge (§5.5). The first two work only if the slowest destination clock is known; the handshake
works for any clock.

Stretching meets the rule with the pulse width: hold the pulse high for at least 1.5 destination periods
at the slowest destination clock, and keep the idle gap between pulses at least as long. A pulse only slightly wider than one
period (1.0×) is a subtle trap: it can rise inside one edge's setup window and fall inside the next
edge's hold window, so FF1 never captures a clean 1. The extra half period absorbs sampling windows,
jitter and skew:

![Schematic: done flop in clk_dma, dashed boundary, FF1 and FF2 in clk_cpu. Waveforms: a 5 ns pulse falls between edges; a 10 ns pulse makes FF1 start to move at both edges and fall back; a 15 ns pulse lets the 15 ns edge capture a steady 1](figures/ch05_width_rule.svg)

**Worked numbers.** A 400 MHz DMA (2.5 ns) sending `done` to a 100 MHz CPU (10 ns) needs
1.5 × 10 ns = 15 ns, or 6 DMA cycles high plus 6 cycles low (12 DMA cycles between events). The
testbench sends 1000 stretched pulses through `cdc_sync` and an edge detector:

| Pulse held | CPU clock | Width in CPU periods | Received of 1000 |
|---|---|---|---|
| 2 cycles, 5 ns | 100 MHz | 0.5 | 547 |
| 4 cycles, 10 ns | 100 MHz | 1.0 | 1000 |
| 6 cycles, 15 ns | 100 MHz | 1.5 | 1000 |
| 6 cycles, 15 ns | 50 MHz after DVFS | 0.75 | 750 |

The 10 ns row passes in simulation only because 10 ns exceeds the 9.97 ns test period by 27 ps; silicon
jitter erases that margin. The last row shows dynamic voltage and frequency scaling (DVFS) halving the
CPU clock to 50 MHz (20 ns): a quarter of the events vanish silently. Size every stretch at the slowest
clock the spec allows (here 1.5 × 20 ns = 30 ns, or 12 DMA cycles), and check width and gap with a
simulation assertion (chapter 9).

> **Timing:** 1.5 destination periods of stretch plus 2–3 cycles of synchronizer. **Power:** a small
> counter in the source. **Area:** the counter, one synchronizer, one edge-detect flop.

## 5.4 Fast to slow: the toggle synchronizer

Instead of a stretch counter, convert each source pulse into a level flip (`tog_s`), synchronize the
level, and detect either edge with an XOR gate at the destination. The rule now applies to each level
of `tog_s`, so it is met by the spacing between events:

![Schematic: XOR and tog_s flop with feedback in clk_dma, dashed boundary, FF1, FF2, tog_d_q flop and XOR in clk_cpu. Waveforms: events A and B each give one pulse_d; two events 5 ns apart flip tog_s and back between CPU edges and both are lost](figures/ch05_toggle_sync.svg)

```systemverilog
always @(posedge clk_s or negedge rst_s_n)          // source: flip once per event
  if (!rst_s_n) tog_s <= 1'b0;
  else          tog_s <= tog_s ^ pulse_s;

cdc_sync u_cdc_tog (.clk(clk_d), .rst_n(rst_d_n), .d(tog_s), .q(tog_d));
always @(posedge clk_d or negedge rst_d_n)          // destination: either edge is an event
  if (!rst_d_n) tog_d_q <= 1'b0;
  else          tog_d_q <= tog_d;
assign pulse_d = tog_d ^ tog_d_q;
```

The DMA sends 1000 one-cycle `done` pulses through [`cdc_pulse_sync`](rtl/cdc_pulse_sync.sv) to the
100 MHz CPU:

| Event spacing | In CPU periods | Received of 1000 |
|---|---|---|
| 40–55 DMA cycles | 10–14 | 1000 |
| 6 DMA cycles, 15 ns | 1.5 | 1000 |
| 2 DMA cycles, 5 ns | 0.5 | 2 |

At 5 ns spacing, `tog_s` flips and flips back between two CPU edges, so the CPU sees no change at all:
the two events don't merge into one, both are lost. Note that `pulse_d` is combinational in `clk_d`;
never route it straight into a third clock domain without flopping it first.

Both sides must also reset together. If only the source resets while `tog_s = 1`, `tog_s` drops to 0
while the destination still holds 1, and the XOR fires a false event (chapter 8).

> **Common mistake:** using a toggle synchronizer for events that can come back to back, such as a
> performance counter's increments. Send the count Gray-coded (chapter 6) or use a first-in, first-out
> buffer (FIFO, chapter 7).

> **Timing:** 2–3 destination cycles; events at least 1.5 destination periods apart. **Power:** one
> source flop and three destination flops. **Area:** 4 flops and 2 XOR gates.

## 5.5 Fast to slow: request/acknowledge handshake

When the destination clock can scale freely under DVFS or pause under clock gating, use a handshake:
the source raises a request (`busy` goes high) and holds it until an acknowledge returns through a
second synchronizer. The circuit meets the rule by construction: the request stays stable until the
acknowledge proves the destination has sampled it, so nothing is assumed about either clock and no
event is lost.

In a **4-phase** handshake every wire returns to 0 (req up, ack up, req down, ack down). A **2-phase**
handshake treats every toggle as an event, carrying one event per round trip instead of one per two:

![Schematic: OR and AND gates feeding the req_s flop, req1 and req2 in clk_cpu, the ack_d flop and an AND gate for pulse_d, then ack1 and ack2 back in clk_dma feeding the busy_s OR gate. 4-phase waveform with crossings 1 to 4 and busy high for 57.5 ns; 2-phase waveform carrying two events in the same time](figures/ch05_handshake.svg)

Each toggle round trip (2-phase) costs about 3 CPU cycles: 2 to synchronize the request and 1 for the
acknowledge flop, with the faster DMA-side return synchronizer mostly hidden inside those CPU cycles.
A 4-phase handshake takes two round trips (6 CPU cycles). Sending 1000 events through
[`cdc_handshake`](rtl/cdc_handshake.sv) as fast as `busy` allows:

| Handshake | CPU clock | Received of 1000 | Time per event |
|---|---|---|---|
| 4-phase | 100 MHz | 1000 | 59.9 ns, 6 CPU cycles |
| 2-phase | 100 MHz | 1000 | 29.9 ns, 3 CPU cycles |
| 4-phase | 50 MHz after DVFS | 1000 | 119.7 ns |
| 2-phase | 50 MHz after DVFS | 1000 | 59.9 ns |

At 50 MHz the stretched pulse of §5.3 lost a quarter of its events. The handshake, with unchanged RTL,
loses none.

In practice, 4-phase is the default choice because every wire idles at 0, making reset and power-down
simple. 2-phase doubles the event rate, but like a toggle synchronizer it requires both domains to
reset together, or `busy_s` (`req_s ^ ack_s`) can stick high after a one-sided reset. Holding a data
bus stable under the request turns this into the multi-bit handshake of chapter 6.

> **Common mistake:** in a 4-phase handshake, treating "acknowledge high" as done and raising the next
> request before acknowledge falls. The destination may never see the request return to 0 and miss the
> second event.

> **Timing:** 6 destination cycles per event for 4-phase, 3 for 2-phase. **Power:** 6 flops, clocked
> whether or not an event is in flight. **Area:** 6 flops and a few gates, against 4 for the toggle
> synchronizer.

## 5.6 Project hook: picking the structure

Walk the questions top to bottom; each answer names the structure and who meets the 1.5-period rule:

![Decision flow: level goes to cdc_sync; an event with a destination at least 1.5 times faster goes to cdc_sync plus edge detector; a known slowest clock with sparse events goes to a stretched pulse or toggle synchronizer; otherwise a req/ack handshake, or a Gray count or FIFO when events can come back to back](figures/ch05_decision.svg)

| What crosses | Clocks | Structure | Module |
|---|---|---|---|
| Level (status, config held stable) | Any | Synchronizer | `cdc_sync` |
| Event | Destination ≥ 1.5× faster, at every corner | Synchronizer + edge detect | `cdc_sync` + flop |
| Event, sparse, source can't stretch | Known, fixed range | Toggle synchronizer | `cdc_pulse_sync` |
| Event, source can stretch | Known, fixed range | Stretched pulse + edge detect | `cdc_sync` + flop |
| Event, rate or clocks unknown, DVFS, gated clocks | Any | Request/acknowledge | `cdc_handshake` |
| Events that can come back to back | Any | Gray-coded count or FIFO | Chapters 6, 7 |

For the toggle and stretched-pulse rows, record the slowest destination clock in the design review and
add the width or spacing check to simulation. The handshake needs neither.

---

## Key takeaways

- One rule covers every single-bit crossing: a level that carries an event must stay stable for 1.5 destination periods at the slowest destination clock.
- A level meets it by being held, so `cdc_sync` is enough. An event must also arrive exactly once.
- Slow to fast, the clocks meet the rule when the destination is at least 1.5× faster at every corner; an edge detector then counts each event once.
- Fast to slow, the designer meets it with pulse width (stretching) or event spacing (toggle). A 1.0× pulse is not enough, and a DVFS step can break either one silently.
- A req/ack handshake meets the rule by construction and never drops an event, at 6 destination cycles per event (4-phase) or 3 (2-phase).
- Events that can come back to back can't meet the rule at all: count them (Gray code) or store them (FIFO).
