# Interview angles: 05 Single-bit crossings

Companion to [chapter 5](../05_single_bit.md).

## Mental anchor

- **"What is the one rule for single-bit crossings?"** Every level that carries an event must stay stable for at least 1.5 destination periods at the slowest destination clock.
- **"Level or event: why does it matter?"** A level only has to arrive, so `cdc_sync` is enough; an event must arrive exactly once, so the clock ratio decides the structure.
- **"Slow to fast: what do you add?"** An edge detector after the synchronizer, because the synchronized level stays high for several destination cycles.
- **"Fast to slow: what are the options?"** Stretch the pulse, toggle a level, or use a request/acknowledge handshake. Only the handshake works without knowing the destination clock.
- **"What can none of these carry?"** Events that come back to back. Count them with a Gray-coded counter or store them in a FIFO.

## Q&A

| Question | Answer |
|---|---|
| A 100 MHz block pulses `start` for one cycle into a 400 MHz block. What do you build? | `cdc_sync` followed by a flop and `start_s & ~start_q`. Without the edge detector the level is high for four 400 MHz cycles and starts four transfers. |
| The source is 100 MHz and the destination 120 MHz. Is that "slow to fast"? | Not for the rule. 1.5 × 8.33 ns = 12.5 ns, and a one-cycle 10 ns pulse is shorter, so treat it as fast to slow and hold the pulse 2 source cycles (20 ns). |
| Why is a pulse of exactly one destination period not enough? | It can rise inside the sampling window of one edge and fall inside the window of the next, so FF1 misses setup on the first and hold on the second and never forms a 1. In simulation it passes with only 27 ps of margin, which jitter removes. |
| How long must a 400 MHz pulse be for a 100 MHz reader? | 1.5 × 10 ns = 15 ns, which is 6 DMA cycles high, plus 6 cycles low, so events are at least 12 DMA cycles apart. |
| How does a toggle synchronizer work? | The source flips `tog_s` once per event, `tog_s` crosses through `cdc_sync`, and `tog_d XOR tog_d_q` gives one destination pulse per flip. It needs 4 flops and 2 XOR gates. |
| What limits a toggle synchronizer? | Each level of `tog_s` must last 1.5 destination periods. Two events 5 ns apart into a 100 MHz reader flip `tog_s` and back between edges, and both are lost: 2 of 1000 arrived in the testbench. |
| 4-phase or 2-phase handshake? | 4-phase returns every wire to 0 and takes about 6 destination cycles per event (60 ns at 100 MHz). 2-phase treats each toggle as an event and takes about 3 (30 ns), but both domains must reset together. |

## Staff-level follow-ups

| Question | Answer |
|---|---|
| The DMA's `done` pulse is stretched to 15 ns and signed off at 100 MHz. Later the CPU gets a 50 MHz DVFS point. What happens? | 15 ns is now 0.75 of a CPU period, and 250 of 1000 events were lost in the testbench, with nothing in hardware reporting it. Size the stretch at the slowest clock in the spec (1.5 × 20 ns = 30 ns, 12 DMA cycles) or switch to a handshake. |
| What must be recorded in review for a stretched pulse or toggle synchronizer, and what does a handshake save you? | The slowest destination clock, plus a simulation check on pulse width or event spacing. A handshake meets the rule by construction, so it needs neither. |
| A performance counter's increment events use a toggle synchronizer. What is wrong, and what do you use instead? | Increments can come back to back, closer than 1.5 destination periods, and cancel in pairs. Send the count itself in Gray code (chapter 6) or use a FIFO (chapter 7). |
| Only the source domain of a toggle synchronizer is reset. What does the destination see? | If `tog_s` was 1, it drops to 0 while the destination still holds 1, and the XOR reports an event nobody sent. A 2-phase handshake has the same exposure, and `busy_s` can stick high. |
| What does a handshake cost compared with a toggle synchronizer? | Rate and area: 6 flops against 4, and one event per 6 (4-phase) or 3 (2-phase) destination cycles instead of one per 1.5. In exchange it loses no events at any clock ratio, including under DVFS and clock gating. |
