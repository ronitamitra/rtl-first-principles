# Interview angles: 03 Functional CDC bugs

Companion to [chapter 3](../03_functional_cdc_bugs.md).

## Mental anchor

- **"Every crossing has a 2FF. Is the design CDC-clean?"** No. A synchronizer makes a signal clean, not correct: events can be lost, repeated, split or mixed.
- **"What do you ask about a single-bit crossing?"** Whether each event is seen exactly once, by every reader together.
- **"What do you ask about several bits?"** Whether they all belong to the same moment, even when they are two separate control signals.
- **"Why does RTL simulation pass?"** It has no wire delay and no metastability, so skew, divergence and glitches can't appear.

## Q&A

| Question | Answer |
|---|---|
| A 400 MHz block sends a one-cycle pulse to a 100 MHz block. What happens? | The 2.5 ns pulse is captured only when a 10 ns-period edge lands inside it, about 25% of the time. The testbench receives 259 of 1000 events. |
| The same pulse goes from 100 MHz to 400 MHz. What happens? | It is high on four fast edges, so logic that reads the level as an event counts it four times. The fix is an edge detector after the synchronizer. |
| Why is logic before a synchronizer unsafe if it settles within the source cycle? | The destination samples at its own times, so it can catch the glitch before the logic settles. In `busy = a \| b`, a dip while `a` falls before `b` rises reads as idle. |
| What is divergence? | One signal synchronized by two separate synchronizers. One copy can arrive a cycle before the other, so two blocks disagree and a joint handshake can hang. |
| A counter steps 7 → 8 and the destination reads 14. How? | All four bits change, each with its own delay and synchronizer, so one edge catches some new bits and some old: 1110. |
| What is reconvergence? | Related signals crossed separately, such as `mode` and `valid`. If `valid` arrives a cycle first, the job starts in the old mode; it is bus skew without a bus. |

## Staff-level follow-ups

| Question | Answer |
|---|---|
| Your CDC tool is clean. Which of these bugs can still be in silicon? | Repeated events have no structural signature: the synchronizer is correct and the reader is wrong, so only a scoreboard of events sent against events received catches them. Lost pulses are flagged only if the clock frequencies are specified. |
| How do you make RTL simulation show the late arrivals silicon produces? | Metastability injection: add a random one-cycle delay to synchronizer outputs. The chapter's physical build also adds wire delays and a first flop that resolves to old or new at random. |
| Your testbench runs both clocks from time 0 with periods that divide evenly. What is wrong? | The edges always line up, so the test never tries any other alignment. Use unrelated periods and offsets so the phase drifts across the whole range. |
| `idle = cpu_idle & dma_idle` with inputs from two clocks, then one synchronizer. How do you fix it? | Synchronize `cpu_idle` into the DMA clock, combine there, flop the result and cross once. The CPU must still hold `cpu_idle` until the DMA reports busy, because the fix removes the runt pulse but does not order the two sources. |
