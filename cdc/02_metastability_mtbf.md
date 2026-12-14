# 02 — Metastability and MTBF

**Run it:** `python3 tools/mtbf.py` ([source](../tools/mtbf.py))

Every flop that samples an asynchronous signal goes metastable some of the time. No design
technique prevents this. The data edge drifts through every phase of the capture clock (chapter 1),
so sooner or later it lands inside the capture window.

Clock domain crossing (CDC) design therefore aims at something else: an unsettled value must reach
downstream logic so rarely that it never happens in the product's lifetime, on any chip shipped.
The measure is the mean time between failures (MTBF).

MTBF grows exponentially with the time a flop is given to settle. A few hundred picoseconds of
extra time buys orders of magnitude, and every way of getting it costs latency, area or power.

## 2.1 Why a flop can hang

A flop is two latches in series, master then slave. Each latch is a switch followed by a loop of two
inverters. While the clock is low, the master's switch passes D, so its first node (n1) follows D.
When the clock rises, that switch opens and the master's loop closes on whatever level n1 has at
that instant. The slave then passes the value to Q.

![A master-slave flop in four steps: clean capture, then late data leaving the loop halfway](figures/ch02_flop_steps.svg)

If D settled well before the edge, n1 is a clean 0 or 1 and the loop simply holds it (panels 1 and
2). That is what the setup time protects. If D changed just before the edge, n1 is still moving and
the loop closes on a level near halfway (panels 3 and 4). From then on, only the loop decides.

The loop has two stable states (0 and 1) and one unstable balance point, where both nodes sit at
V_DD/2. Late data leaves it near that point, offset by a small voltage ΔV₀. The loop's gain then
amplifies the offset exponentially:

**ΔV(t) = ΔV₀ · e^(t/τ)**

Here τ, the resolution time constant, is set by the loop's capacitance and transistor gain. It is a
property of the cell, process, voltage and temperature.

![Cross-coupled inverters and resolution trajectories for different starting offsets](figures/ch02_resolution.svg)

The time to resolve grows with ln(1/ΔV₀): every 10× smaller offset adds about 2.3 τ. A data edge
arbitrarily close to the clock edge produces an arbitrarily small ΔV₀, so **resolution time has no
upper bound.** The output finally settles to 0 or 1. Which one is not predictable, and both are
legal outcomes.

## 2.2 Probability that the output is still unresolved

The data edge is equally likely to land anywhere inside the window, so ΔV₀ is spread evenly near
zero. Combined with the exponential growth, this gives the probability that the flop is still
unresolved after waiting a time t_r:

**P(unresolved after t_r) = e^(−t_r/τ)**

![Probability still unresolved vs resolution time, with three operating points](figures/ch02_probability.svg)

Waiting is the only cure, and it works fast. Each τ of extra time divides the probability by e, and
each 2.3 τ divides it by 10. The three marked points are the operating points computed in §2.5.

## 2.3 How often the first flop goes metastable

A capture edge drives the flop metastable when a data transition falls inside its metastability
window T_W. With transitions arriving at f_data per second and capture edges at f_clk per second:

**Rate of metastable events = T_W · f_clk · f_data**

T_W is an effective aperture, measured when the cell is characterized, and it is a few tens of
picoseconds or less. It is much smaller than the library setup + hold time, which includes
margin.

> **Common mistake:** using the library setup + hold time as T_W. It overstates the event rate,
> and the stage count chosen from it is more conservative than it needs to be.

f_data counts **every** transition on the crossing wire, glitches included. Combinational logic in
front of the first flop can toggle several times per source cycle, multiplying f_data. This is the
reason a crossing must leave the source domain directly from a flop (chapter 4).

## 2.4 MTBF of a synchronizer

A synchronizer gives the first flop time to resolve before anything else reads it. In a 2-flop
synchronizer (2FF), FF1 samples the asynchronous signal, and FF2 samples FF1 one clock period later:

![2-flop synchronizer and its resolution-time budget](figures/ch02_sync_budget.svg)

FF1's output must settle before FF2's setup window. The time it gets is the resolution budget:

**t_r = T_clk − t_cq − t_setup**

Here t_cq is FF1's clock-to-Q delay and t_setup is FF2's setup time.

Each additional stage adds another (T_clk − t_cq − t_setup). Any wire or logic delay between the
stages is subtracted. A failure is a metastable event (§2.3) that is still unresolved after t_r
(§2.2):

**MTBF = e^(t_r/τ) / (T_W · f_clk · f_data)**

The numerator is exponential in t_r/τ. The denominator is only linear in the frequencies. Resolution
time and τ dominate the result.

## 2.5 Numbers at real operating points

Parameters (illustrative, typical of recent nodes): τ = 10 ps at nominal voltage, and 20 ps at the
lowest voltage that dynamic voltage and frequency scaling (DVFS) uses. T_W = 20 ps,
t_cq + t_setup = 60 ps, f_data = 50 MHz.

The fleet is an AI cluster of 10,000 chips with 1,000 synchronizers each. Fleet MTBF is the
single-synchronizer MTBF divided by 10⁷, because the failure rates of independent synchronizers add.

| f_clk | Stages | Corner | t_r | t_r / τ | MTBF, one synchronizer | MTBF, whole fleet |
|---|---|---|---|---|---|---|
| 1 GHz | 2FF | nominal | 940 ps | 94.0 | 2.1e+27 years | 2.1e+20 years |
| 1 GHz | 2FF | low voltage | 940 ps | 47.0 | 8.2e+06 years | 298.8 days |
| 1 GHz | 3FF | low voltage | 1880 ps | 94.0 | 2.1e+27 years | 2.1e+20 years |
| 3 GHz | 2FF | nominal | 273 ps | 27.3 | 2.9 days | 0.025 s |
| 3 GHz | 3FF | nominal | 547 ps | 54.7 | 5.8e+09 years | 582.4 years |

Generated by `python3 tools/mtbf.py`. Pass `--tau`, `--t-w`, `--f-data`, `--chips` and so on to use your
library's values.

- **The voltage corner decides.** A 2FF at 1 GHz looks infinitely safe at nominal voltage. At the
  low-voltage corner τ doubles, the exponent halves, and the fleet sees a failure every ~10 months.
- **Frequency decides through t_r, not through the denominator.** At 3 GHz the period shrinks to
  333 ps, t_r falls to 27 τ, and a 2FF fails within days on a single chip.
- **One more stage restores margin.** It adds a full period to t_r, which multiplies MTBF by
  roughly e^(T/τ).
- **The fleet is the unit of sign-off.** A per-synchronizer MTBF of 8 million years is not enough
  when 10 million synchronizers run in parallel.

> **Common mistake:** checking MTBF at nominal voltage for one synchronizer. The same 2FF at 1 GHz
> that looks safe there fails every ~10 months across the fleet at the low-voltage corner.

## 2.6 Levers and their cost

| Lever | Effect on MTBF | Timing | Power | Area |
|---|---|---|---|---|
| Add a synchronizer stage | ×e^((T−t_cq−t_su)/τ) | +1 cycle latency | +1 flop per bit, clock load | +1 flop per bit |
| Use a library synchronizer cell | Smaller τ and T_W (high-gain loop) | None | Slightly higher | Larger cell |
| Place stages adjacent, nothing between them | Keeps the full t_r | Placement constraint | None | None |
| Register the signal in the source domain | Lowers f_data (removes glitches) | +1 source cycle | +1 flop | +1 flop |
| Faster, low-threshold-voltage (low-Vt) transistors for synchronizer flops | Smaller τ | None | More leakage | None |
| Keep scan and reset muxes out of the stage-to-stage path | Keeps t_r and τ | Test logic (DFT, design for test) handled around the cell | None | None |

Every lever except the added stage keeps latency unchanged. Stage count is the main decision, and
it is made per crossing from the receiving clock frequency and the worst corner.

FF1 can settle to either the old or the new value. The synchronized signal therefore arrives one
cycle earlier or later from one event to the next. Downstream logic must tolerate that ±1-cycle
uncertainty (chapters 3 and 4).

## 2.7 Project hook: MTBF sign-off

1. Take τ and T_W for the synchronizer cell from the library characterization, at the worst corner:
   slow process, lowest DVFS voltage, worst-case temperature.
2. For each crossing, take the maximum f_clk at that voltage and the maximum transition rate f_data.
3. Compute t_r = (N − 1)(T_clk − t_cq − t_setup − t_wire).
4. Compute the MTBF per synchronizer, add the failure rates of all synchronizers on the chip, and
   multiply the rate by the number of chips shipped.
5. Choose N per crossing so that the fleet MTBF stays well beyond the product's lifetime.
6. Make implementation keep the assumptions: use synchronizer cells, mark them don't-touch so
   synthesis leaves them alone, place the stages adjacent, and bound the delay between them
   (chapters 4 and 9).

---

## Key takeaways

- Metastability cannot be prevented on an asynchronous crossing. The design goal is an MTBF far beyond the product lifetime, at fleet scale.
- A metastable flop resolves exponentially with time constant τ: P(unresolved after t_r) = e^(−t_r/τ). Its resolution time has no upper bound.
- MTBF = e^(t_r/τ) / (T_W · f_clk · f_data). Resolution time and τ dominate; frequencies enter only linearly, except through t_r.
- T_W is a characterized aperture of picoseconds, not setup + hold. f_data counts glitches, so a crossing must come straight from a flop.
- Sign off at the worst corner (low voltage doubles τ) and across the fleet (rates of all synchronizers on all chips add).
- An extra stage multiplies MTBF by about e^(T/τ) at the cost of one cycle of latency. The other levers (sync cells, placement, registered source) cost no latency.
