# 02 — Metastability and MTBF

**Run it:** `python3 tools/mtbf.py` ([source](../tools/mtbf.py))

Every flop that samples a signal from another clock domain goes metastable some of the time, and no
design technique prevents it. What a clock domain crossing (CDC) design controls is what happens
next: whether the unsettled value reaches the logic that uses it. A synchronizer makes that rare
enough that it never happens in the product's lifetime, on any chip shipped.

## 2.1 Where metastability comes from in CDC

Inside one clock domain, static timing analysis (STA) guarantees that data never changes inside the
capture flop's setup/hold window (chapter 1). It can do that because the launch and capture edges
have a fixed distance.

A crossing between unrelated clocks has no fixed distance. Take a DMA engine on a 400 MHz clock
from one PLL, signalling "transfer done" to a CPU cluster on 1 GHz from another PLL. The two clocks
drift past each other, so the moment the done signal changes lands at every possible point of the
CPU clock cycle. Sooner or later it lands inside the capture flop's window.

This is not a rare event. The window that matters is a few tens of picoseconds wide. A signal that
toggles 50 million times a second, sampled by a 1 GHz clock, lands in a 20 ps window about
20 ps × 1 GHz × 50 MHz = 1 million times a second. Every asynchronous input to a fast domain goes
metastable constantly. The design goal is to keep those events from doing harm.

## 2.2 Why metastability breaks a design

Suppose the done signal goes straight into the CPU's interrupt controller with no synchronizer. The
capture flop drives two things: the interrupt-pending bit and the state machine that wakes the
CPU. When that flop goes metastable, three things can go wrong.

- **The readers disagree.** Q sits between 0 and 1. The gates behind it each have their own
  switching threshold, so one can read 1 while another reads 0. The state machine starts the
  interrupt sequence, but the pending bit stays clear. The handler runs, finds no pending source,
  and returns. The transfer completion is lost, and the driver times out.
- **The value arrives late.** Even if Q settles to a clean value, it settles hundreds of picoseconds
  after the normal clock-to-Q delay. That time comes out of the next path's budget. A path that STA
  closed with 100 ps of slack now misses setup, and the next flop can capture a wrong value or go
  metastable itself.
- **The state machine lands in a state it can't leave.** Its state flops see the same input through
  different logic. Some take the new value and some the old, and the encoded state is one that no
  transition leads out of. The interrupt controller hangs until reset.

None of this shows up in RTL simulation, where every signal is a clean 0 or 1. On the lab bench it
appears once every few hours or days, never on the same test twice. That is why CDC bugs are found
by structure, in review and with CDC tools, and not by running more simulation.

## 2.3 What metastability is

Metastability is the state in which a flop's output stays between 0 and 1 for longer than its
normal clock-to-Q delay, because the data changed inside its setup/hold window. It ends on its own.
The output settles to 0 or 1, and which one is not predictable.

When the data changes inside the window, there are three outcomes:

| Outcome | What the destination sees |
|---|---|
| Settles quickly to the new value | The change, on this edge |
| Settles quickly to the old value | The change, one edge later |
| Stays unsettled past the next edge | A value that different readers can see differently (§2.2) |

The first two are harmless if the design expects a ±1 cycle uncertainty in arrival time. The third is
the failure. How long the flop can stay unsettled decides how often that happens.

## 2.4 How a flop gets stuck in between

A flop is two latches in series, master then slave. Each latch is a switch followed by a loop of two
inverters. While the clock is low, the master's switch passes D, so its first node (n1) follows D.
When the clock rises, that switch opens and the master's loop closes on whatever level n1 has at
that instant. The slave then passes the value to Q.

![A master-slave flop in four steps: clean capture, then late data leaving the loop halfway](figures/ch02_flop_steps.svg)

If D settled well before the edge, n1 is a clean 0 or 1 and the loop simply holds it (panels 1 and
2). That is what the setup time protects. If D changed just before the edge, n1 is still moving and
the loop closes on a level near halfway (panels 3 and 4). From then on, only the loop decides.

The loop has two stable states, 0 and 1, and a balance point in the middle where both nodes sit at
V_DD/2. Late data leaves it close to that balance point. The loop's gain pushes it away, slowly at
first and then faster, until it reaches 0 or 1.

![Cross-coupled inverters and resolution trajectories for different starting offsets](figures/ch02_resolution.svg)

The closer the start is to the balance point, the longer the push takes. A data edge arbitrarily
close to the clock edge starts arbitrarily close to the balance point, so there is no upper bound
on how long the flop can stay unsettled.

What the loop does guarantee is fast odds. The speed of the push is set by one cell constant, the
resolution time constant τ: about 10–20 ps in a recent process. Each extra τ of waiting makes it
e ≈ 2.7 times less likely that the flop is still unsettled. Waiting 100 ps at τ = 10 ps makes it
e¹⁰ ≈ 22,000 times less likely. A synchronizer is built on exactly this.

## 2.5 Synchronizers and MTBF

A synchronizer gives the metastable flop time to settle before anything reads it. The basic one is
the 2-flop synchronizer (2FF): two flops in the destination domain, in series, with nothing between
them. FF1 samples the asynchronous signal and may go metastable. FF2 samples FF1 one clock period
later, and only FF2's output goes to the logic.

![2-flop synchronizer and its resolution-time budget](figures/ch02_sync_budget.svg)

FF1 has almost a full clock period to settle. Only the clock-to-Q delay, FF2's setup time, and the
clock skew and jitter between the two flops come out of it. A failure now needs FF1 to stay
unsettled for that whole period, which is many τ.

The result is measured as MTBF (mean time between failures): how long, on average, before a
synchronizer lets an unsettled value through to the logic. No synchronizer makes MTBF infinite; the
design goal is an MTBF far beyond the product's lifetime.

Every single-bit asynchronous signal goes through a synchronizer: interrupt and wake requests,
enables, the request and acknowledge of a handshake, and each bit of an asynchronous FIFO's
Gray-coded pointer. A multi-bit value such as a data bus or a binary counter cannot be crossed bit by
bit, because each bit settles independently (chapter 3).

FF1 still settles to either the old or the new value, so the synchronized signal arrives one cycle
earlier or later from one event to the next. Downstream logic must tolerate that (chapters 3 and 4).

> **Common mistake:** adding logic between FF1 and FF2, or reading FF1's output directly. Any delay
> there comes out of the settling time, and a reader of FF1 sees the unsettled value.

## 2.6 Calculating MTBF

MTBF is the time between metastable events divided by the chance that an event is still unsettled
when FF2 samples:

**MTBF = e^(t_r/τ) / (T_W · f_clk · f_data)**

- **t_r**, the resolution time: the time FF1 gets to settle. For a 2FF it is
  T_clk − t_cq − t_setup − skew/jitter.
- **τ**: the cell's resolution time constant (§2.4).
- **T_W · f_clk · f_data**: metastable events per second (§2.1). T_W is the width of the window that
  causes metastability, a few tens of picoseconds, taken from the library characterization.

The top is an exponential in t_r, and the bottom is a plain product. That is why the clock period and
τ decide MTBF, while the data rate hardly matters.

**Worked example.** The DMA done signal now crosses into a 3 GHz core through a 2FF. Take
τ = 10 ps, T_W = 20 ps, t_cq + t_setup = 60 ps, 30 ps of skew and jitter, and f_data = 50 MHz:

1. T_clk = 1 / 3 GHz = 333.3 ps.
2. t_r = 333.3 − 60 − 30 = 243.3 ps, which is 24.33 τ.
3. e^24.33 ≈ 3.7 × 10¹⁰.
4. Events per second = 20 ps × 3 GHz × 50 MHz = 3 × 10⁶.
5. MTBF = 3.7 × 10¹⁰ / 3 × 10⁶ ≈ 12,000 s, about 3.4 hours.

A failure every 3.4 hours on one chip is a broken product. A third flop adds another 243 ps of
settling time and multiplies MTBF by e^24.33 again, to about 14 million years.

The same calculation at other operating points, from `python3 tools/mtbf.py`:

| Destination clock | Synchronizer | Voltage | One synchronizer | 10,000 chips × 1,000 synchronizers |
|---|---|---|---|---|
| 1 GHz | 2FF | nominal | 10²⁶ years | 10¹⁹ years |
| 1 GHz | 2FF | lowest DVFS level | 190,000 years | 7 days |
| 3 GHz | 2FF | nominal | 3.4 hours | 1 ms |
| 3 GHz | 3FF | nominal | 14 million years | 1.4 years |

- **Low voltage is the worst case.** Dynamic voltage and frequency scaling (DVFS) lowers the supply
  to save power. At its lowest level τ about doubles and the cells slow down, so the same 2FF that
  looks safe at nominal voltage fails within a week across the fleet.
- **The fleet is what counts.** Failure rates of independent synchronizers add up. One that fails
  every 190,000 years fails every 7 days when 10 million of them run in an AI cluster.
- **The worst crossing sets the chip's MTBF.** A single 2FF at 3 GHz among a thousand safe
  synchronizers makes the chip fail every few hours. Fixing that one crossing matters more than
  adding stages everywhere else.

Choosing the number of stages per crossing from these numbers is chapter 4's subject.

> **Timing:** each extra stage adds one destination cycle of latency. **Power:** one more flop
> clocked every cycle, per bit. **Area:** one flop per bit.

> **Common mistake:** checking MTBF for one synchronizer at nominal voltage. Sign off at the lowest
> DVFS voltage, across every synchronizer on every chip shipped.

---

## Key takeaways

- On an asynchronous crossing the data edge drifts through every phase of the capture clock, so the
  capture flop goes metastable often, up to millions of times a second. It cannot be prevented.
- An unsettled value breaks a design because different readers see different values, it arrives
  late into the next path, and state machines end in states they can't leave. RTL simulation never
  shows it.
- A metastable flop settles to 0 or 1 on its own, but with no upper bound on the time. Each τ of
  waiting makes it e times less likely to still be unsettled.
- A 2FF synchronizer gives FF1 almost a full destination period to settle before anything reads it,
  and costs ±1 cycle of uncertainty in arrival time.
- MTBF = e^(t_r/τ) / (T_W · f_clk · f_data). The clock period and τ dominate; a 3 GHz 2FF fails in
  hours, and a third stage brings it to millions of years.
- Sign off at the lowest DVFS voltage and across the whole fleet. The single worst crossing sets the
  chip's MTBF.
