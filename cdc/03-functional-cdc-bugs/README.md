# 03 — Functional CDC bugs: when the signal is clean but the design is still wrong

**Run it:** `make -C sim ch03` ([testbench](../tb/tb_cdc_failures.sv))

A synchronizer gives the destination a clean 0 or 1 (chapter 2). It doesn't promise that the 0 or 1
means what the source intended. A clock domain crossing (CDC) can have a correct 2-flop synchronizer
(2FF) on every wire and still lose an interrupt, start a transfer four times or read a pointer value
that never existed.

## 3.1 What does a synchronizer not guarantee?

Three facts about an asynchronous crossing cause every bug in this chapter, with the 2FF in place:

1. **The destination sees a signal only at its own clock edges.** A change that comes and goes between
   two edges is missed. A level that lasts across several edges is seen several times.
2. **A change near an edge is captured as the old or the new value.** The output is clean either way,
   but the change may arrive one destination cycle later.
3. **Each synchronizer decides alone.** Two signals that change together at the source can arrive on
   different destination edges.

## 3.2 Single-bit bugs

For one bit, the question is whether each event is seen exactly once, by every reader together.

### Lost pulse: fast to slow

A 400 MHz DMA (direct memory access) engine sends `done` as a one-cycle, 2.5 ns pulse to a 100 MHz CPU,
which samples every 10 ns. The chance that an edge lands inside the pulse is 2.5 / 10 = 25%. The
testbench receives 259 of 1000 events.

![A 2.5 ns pulse falls between 100 MHz edges and is lost; a second pulse overlaps an edge and is captured](figures/ch03_pulse_loss.svg)

Required pulse width, event spacing and the structures that never lose an event → chapter 5.

### Repeated event: slow to fast

A CPU on a 100 MHz bus pulses a start bit into a 400 MHz DMA engine. The pulse is high on four fast
edges, and logic that reads "high" as "start" launches four transfers. The testbench counts 3994 events
for 1000 pulses.

![A 100 MHz pulse stays high for four 400 MHz cycles; counting the level counts it four times](figures/ch03_duplication.svg)

Detecting the edge of the synchronized signal instead of its level → chapter 5.

### Glitch: logic before the crossing

A power controller reads `busy = dma_busy | xfer_pending`. If `dma_busy` falls just before
`xfer_pending` rises, `busy` dips low. Inside one clock domain the dip settles before the next edge, but
another clock can sample it and cut power mid-transfer. The testbench sees 66 false idle cycles in 1000
swaps.

![busy = a OR b glitches low when a falls before b rises; a destination edge samples the glitch as idle](figures/ch03_glitch.svg)

Launching every crossing from a source-domain flop → chapter 4.

### Multi-clock fan-in: logic fed by two clocks

Here `idle = cpu_idle & dma_idle`, and the two inputs come from different clock domains. They change at
any offset from each other, so `idle` can pulse high at any time and for any width. The controller can
sample "idle" while the DMA is starting. The testbench doesn't cover this case.

![idle = cpu_idle AND dma_idle merges two clock domains before the synchronizer and produces a runt pulse; the fix synchronizes cpu_idle into clk_dma, computes idle there and flops it](figures/ch03_multiclock_fanin.svg)

Bringing both signals into one domain before combining them → chapter 4.

### Divergence: one signal, two synchronizers

A CPU's clock controller and cache controller each synchronize the same power-down request. One copy can
arrive a cycle before the other, and a handshake that assumes they start together can hang. In the
testbench, two copies disagree on 108 cycles across 1000 changes.

![One go signal enters two 2FF synchronizers; go_a rises one cycle before go_b](figures/ch03_divergence.svg)

Synchronizing once and fanning out the result → chapter 4.

## 3.3 Multi-bit bugs

For several bits, the question is whether they all belong to the same moment. Two separate control
signals count as multi-bit if the destination uses them together.

### Bus skew: a value that never existed

A counter steps from 7 (0111) to 8 (1000), so all four bits change. Each bit has its own delay and its
own synchronizer, so one edge can catch some new bits and some old ones, and read 1110 = 14. The
testbench reads 60 values the source never held in 1000 steps.

![Counter steps 7 to 8; a destination edge between bit arrivals captures 1110 = 14](figures/ch03_bus_skew.svg)

Gray code and held data → chapter 6. Asynchronous FIFO (first-in, first-out buffer) → chapter 7.

### Reconvergence: related signals crossed separately

A CPU sets `mode` and raises `valid` on the same clock edge, and each has its own 2FF. If `valid`
arrives a cycle before `mode`, the destination starts the job in the old mode. This is bus skew without
a bus; the testbench covers only the bus version.

Holding `mode` stable and crossing only `valid` → chapter 6.

## 3.4 Why does RTL simulation pass?

Ordinary RTL simulation has no wire delay and no metastability. All the bits of a bus change at the same
instant, and logic settles in zero time. Skew, divergence and glitches have no way to appear.

The testbench runs each experiment twice: once as ordinary RTL, and once with wire delays and a first
flop that picks the old or new value at random when data changes close to the edge.

| Experiment | Ordinary RTL: broken | With real effects: broken | With real effects: fixed |
|---|---|---|---|
| E1 Lost pulse, 400 → 100 MHz: events received | 259 / 1000 | 257 / 1000 | 1000 / 1000 (toggle) |
| E2 Repeated event, 100 → 400 MHz: events counted | 3994 / 1000 | 3993 / 1000 | 1000 / 1000 (edge detect) |
| E3 Bus skew, 4-bit counter: values never held by the source | **0** | 60 | 0 (Gray code) |
| E4 Divergence: cycles the two copies disagree | **0** | 108 | 0 (one synchronizer) |
| E5 Glitch, `a \| b`: false idle cycles | **0** | 66 | 0 (flopped in source) |

The bold zeros are broken designs that pass. The timing window in the model is wider than in a real cell
so that the bugs show up within 1000 transfers. On silicon they are rarer.

Lost pulses and repeated events do show up in RTL simulation, but only if the test uses realistic clock
ratios and counts the events.

> **Common mistake:** running both testbench clocks from time 0 with periods that divide evenly. Their
> edges always line up, so the test never tries any other alignment.

## 3.5 Master table: every bug, its checks and its fix

A structural check reads the design and finds risky connections. A functional check tests behaviour the
structure can't show, such as whether a pulse is wide enough.

| Failure | Structural check | Functional check | Fix (Ch) |
|---|---|---|---|
| Lost pulse | Fast-to-slow pulse crossing, if clock frequencies are specified | Assertion on pulse width | Toggle synchronizer or handshake (5) |
| Repeated event | None: the synchronizer is correct, the reader is not | Scoreboard: events sent = events received | Edge detector after the 2FF (5) |
| Glitch | Logic between the source flop and the synchronizer | Gate-level simulation with real delays | Flop in the source domain (4) |
| Multi-clock fan-in | Two source clocks reach one synchronizer | Assertion on the order of events between the two sources | Combine in one domain, flop, cross once (4) |
| Divergence | Same signal synchronized more than once | Metastability injection | One synchronizer, fanned out (4) |
| Bus skew | Bus synchronized bit by bit | Assertion: Gray code changes one bit per step, or held data stays stable | Gray code or held data (6), asynchronous FIFO (7) |
| Reconvergence | Separately synchronized signals meet downstream | Metastability injection | Cross one control, hold the rest stable (6) |

Metastability injection adds a random one-cycle delay to synchronizer outputs in RTL simulation, so the
test sees the late arrivals that silicon produces. Chapter 9 covers the full signoff flow.

---

## Key takeaways

- A synchronizer makes a signal clean, not correct. Every bug here happens with a working 2FF in place.
- For a single bit, ask whether each event is seen exactly once, by every reader together.
- For several bits, ask whether they belong to the same moment, even when they are two separate control signals.
- Logic before a crossing is unsafe because the destination can sample it before it settles.
- Ordinary RTL simulation can't show skew, divergence or glitches. They need structural CDC checks and metastability injection.
