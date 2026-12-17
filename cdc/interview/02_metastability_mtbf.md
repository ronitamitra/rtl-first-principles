# Interview angles: 02 Metastability

Companion to [chapter 2](../02_metastability_mtbf.md).

## Mental anchor

- **"What is metastability?"** A flop whose data changed inside the setup/hold window hangs between 0 and 1 for an unpredictable time, then settles to either value.
- **"Can a good design prevent it on a crossing?"** No. Asynchronous edges drift past each other, so data will land in the window; the design only gives the flop time to settle.
- **"What does a synchronizer actually do?"** It lets nothing read FF1 except FF2, so FF1 gets almost a full period to settle and every reader sees the same clean value.
- **"What is MTBF?"** The average time between synchronizer failures. It is set far beyond product life and decides how many flops are needed.

## Q&A

| Question | Answer |
|---|---|
| Where can metastability occur in a chip? | In a synchronous path only if timing fails, which is a timing bug. It is expected on asynchronous crossings, on input pins from outside the chip, and on the release of an asynchronous reset. |
| Why is reading an unsettled flop dangerous, beyond the wrong value? | Two readers can disagree: one sees 1 and the other 0. In the chapter's example the CPU starts an interrupt that is not marked as pending and finds nothing to service. |
| Why does RTL simulation never show metastability? | RTL flops always output a clean 0 or 1, so a reader can never see an unsettled value or two readers disagree. |
| Does a synchronizer stop FF1 from going metastable? | No. FF1 still goes metastable; the synchronizer only keeps the unsettled value away from the logic until it has settled. |
| What can a 2FF still get wrong? | The arrival time varies by a cycle, a pulse shorter than the destination period can be missed, and the bits of a bus settle independently. Those are chapter 3's functional bugs. |
| Which terms in the MTBF formula matter most? | The settling time t_r and the settling constant τ, because they sit in the exponent e^(t_r/τ). T_W, f_clk and f_data only scale the result. |

## Staff-level follow-ups

| Question | Answer |
|---|---|
| A 2FF passed review at nominal voltage. Why might it fail signoff at the low-voltage corner? | Lower voltage raises τ, and since t_r/τ is in the exponent MTBF falls steeply. With the chapter's example cell at 1 GHz, 2 flops suffice at nominal voltage but 3 are needed at low voltage. |
| Why is the MTBF target set across every synchronizer in every chip shipped, not per synchronizer? | Failures add up across the fleet. At 3 GHz one 3-flop synchronizer has an MTBF of 14 million years, but 10 million of them fail every 1.4 years, which misses a 1,000-year target; 4 flops are needed. |
| A colleague puts a small gate between FF1 and FF2 to save a cycle. What do you say? | The gate's delay comes straight out of t_r, which is in the exponent, so MTBF drops sharply. Nothing but wire belongs between the stages, and nothing may read FF1 directly. |
