# 02 — Metastability: why a flop hangs between 0 and 1, and how a design lives with it

Any flop can go metastable if its data changes inside the setup/hold window around the clock edge.
On a clock domain crossing (CDC) this can't be prevented, so the design gives the flop time to settle
before any logic reads it.

## 2.1 What is metastability, and where does it occur?

A flop stores its bit in a loop of two inverters. Picture a ball in a landscape with two valleys:
one is a stored 0, the other a stored 1. Storing a new value pushes the ball over the hill.

![A ball in two valleys: a full push stores a clean 1, a push cut short leaves the ball near the hilltop, then it rolls to either side](figures/ch02_ball.svg)

If data changes inside the window, the clock edge cuts the push short. Usually the ball still lands
quickly in one valley. If it stops very near the top, it lingers, and the flop's output hangs between
0 and 1. It always settles, but neither the side nor the time is predictable.

Inside the flop, the hilltop is the loop closing on a level near half the supply:

![A master-slave flop in four steps: clean capture, then late data leaving the loop halfway](figures/ch02_flop_steps.svg)

| Where | Why data changes inside the window | Fix |
|---|---|---|
| Synchronous path | Only if timing fails, so it is a timing bug | Close timing |
| Crossing between asynchronous clocks | The edges drift past each other; expected even in a correct design | Synchronizer |
| Input pin from outside the chip | It has no relation to any internal clock | Synchronizer |
| Release of an asynchronous reset | Reset is released too close to a clock edge | Reset synchronizer |

## 2.2 What goes wrong in a circuit?

A DMA engine raises `done` to tell a CPU on another clock that a transfer has finished. FF1 samples
`done` in the CPU domain and feeds two flops. FF_A starts the interrupt, and FF_B records that an
interrupt is pending.

![No synchronizer: done changes in FF1's window, FF1 is still unsettled at edge 2, FF_A reads 1 and FF_B reads 0](figures/ch02_no_sync.svg)

1. **Edge 1:** `done` changes inside FF1's window. FF1 goes metastable.
2. **Edge 2:** FF1 is still between 0 and 1. FF_A reads it as 1, and FF_B reads it as 0.
3. **After edge 2:** the CPU starts an interrupt that isn't marked as pending. It finds nothing to
   service.
4. **Edge 3:** FF1 has settled and FF_B catches up, one cycle too late.

Ordinary RTL simulation never shows this, because its flops always output a clean 0 or 1.

## 2.3 How does a synchronizer help?

The fix is to let nothing read FF1 except one more flop. This is the 2-flop synchronizer (2FF). FF1
gets almost a full clock period to settle, then FF2 samples it, and only FF2 drives the logic.

![2-flop synchronizer: FF1 goes metastable and settles before FF2 samples it](figures/ch02_sync_budget.svg)

FF1 still goes metastable. The synchronizer keeps the unsettled value away from the logic, so every
reader sees the same clean value. It has three limits:

- **The arrival time varies.** If FF1 settles to the old value, the change arrives one cycle later.
- **It keeps one bit clean, not correct.** A pulse shorter than the destination period can fall between
  two edges, and the synchronizer never sees it (chapter 3).
- **It doesn't keep a bus together.** The bits settle independently, so the destination can read a
  value that was never sent (chapter 3).

> **Common mistake:** putting logic between FF1 and FF2, or reading FF1 directly. Logic uses up the
> settling time, and a reader of FF1 is back to the circuit in §2.2.

## 2.4 What is MTBF, and how is it used?

**What it is.** FF1 can occasionally stay unsettled for the whole period, and then the synchronizer
fails. MTBF (mean time between failures) is the average time between such failures.

**Why it is used.** Failures can be made rare but never impossible, and neither STA (static timing
analysis) nor simulation reports how rare. MTBF puts a number on it, and that number decides how
many flops the synchronizer needs.

**How it is used:**

1. Set a target far beyond the product's lifetime, for example 1,000 years across every synchronizer
   in every chip shipped.
2. Calculate MTBF for a 2FF at the worst corner, usually the lowest voltage.
3. If it misses the target, add a flop and calculate again.

For a 3 GHz destination clock and the example cell in [`tools/mtbf.py`](../../tools/mtbf.py):

| Flops | MTBF of one synchronizer | MTBF of 10 million synchronizers | Meets 1,000 years? |
|---|---|---|---|
| 2 | 3.4 hours | 1 ms | No |
| 3 | 14 million years | 1.4 years | No |
| 4 | Far longer | 50 billion years | Yes |

At 1 GHz the same cell needs 2 flops at nominal voltage and 3 at low voltage. The formula shows why:

**MTBF = e^(t_r/τ) / (T_W · f_clk · f_data)**

The settling time t_r and the cell's settling constant τ are in the exponent, so they decide the
result. A faster clock shortens t_r, and a lower voltage increases τ. The window width T_W, the clock
rate f_clk and the data rate f_data only scale it.

> **Timing:** each flop adds about one cycle of latency. **Power:** one more clocked flop per bit.
> **Area:** one more flop per bit.

---

## Key takeaways

- Any flop can go metastable. In a synchronous path it means a timing bug; on an asynchronous crossing it is expected.
- A metastable flop is a ball near the top of a hill: it always falls to 0 or 1, but the side and the time are unknown.
- If two flops read an unsettled value, one can see 1 and the other 0.
- A synchronizer doesn't prevent metastability. It gives FF1 time to settle before the logic reads the value.
- MTBF says how often a synchronizer fails, and sets how many flops it needs. A fast clock or a low voltage needs more than two.
