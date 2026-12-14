# Interview angles — 01 Why a chip has multiple clock sources

> **Status:** parked draft. It keeps the Q&A removed from chapter 1 and will be expanded later as its own sub-article.
> Companion to [../01_clock_sources.md](../01_clock_sources.md).

## Phase relationships at a glance

- **"A clock and its ÷4, or 200 and 300 MHz from one PLL: is that a crossing?"** No. Both are synchronous: the edge offsets repeat in a known set, so STA (static timing analysis) closes the tightest gap.
- **"Two tiles share one PLL and run at the same frequency. Synchronous?"** No, mesochronous. Their clock trees are balanced separately, so the offset is unknown and shifts with voltage and temperature. The boundary needs a synchronizer or a phase-aligning FIFO.
- **"Two 125 MHz crystals, are they the same clock?"** No, plesiochronous. A 50–100 ppm difference makes the edges walk past each other and slip a full cycle every so often. The link needs an elastic or asynchronous FIFO.
- **"What makes two clocks asynchronous?"** Independent sources, or ratios that change at runtime with DVFS (dynamic voltage and frequency scaling). The offset sweeps through every value, so every path between them is a CDC.

## Q&A

| Question | Expert answer |
|---|---|
| Two clocks run at exactly 125 MHz. Are they synchronous? | Only if they share one source **and** a balanced clock tree (known, fixed phase). From one PLL with unbalanced trees, they are **mesochronous** (unknown phase). From two `125 MHz` crystals, tiny ppm differences make them **plesiochronous**—edges slowly walk through every phase and inevitably hit the setup/hold window. |
| Clocks of 200 and 300 MHz come from one PLL. Is a path between them a crossing? | No—they are **rationally synchronous**. Periods are `5.0 ns` and `3.33 ns`, repeating every `10 ns` (LCM). Edges land at `0, 3.33, 5.0, 6.67, 10 ns`, so STA times the tightest launch-to-capture gap: **`1.67 ns`** (hard to close, but deterministic—no synchronizer needed). |
| A divider makes `clk_25` from `clk_100`. Anything to watch? | It's a generated clock, so STA times it. The divider adds delay that clock tree synthesis must balance, or hold violations appear between the two clocks. |
| Does clock gating create a new clock domain? | No. The gated clock has the same edges with some removed. It does raise its own questions, such as signals arriving at a block whose clock is stopped (Low-power RTL series). |
| PCIe and USB send no clock wire. Where does the receive clock come from? | The PHY rebuilds it from transitions in the data (clock and data recovery, CDR). It follows the far end's crystal, so it is asynchronous to the chip, and it can stop or jump during link training or unplug. |
| `clk_cpu` is off in sleep. What handles the wake-up? | Logic on `clk_aon`. It restarts the main PLL and waits for the lock signal (crossed into `clk_aon`), then releases the CPU reset. Only after that do the wake reason and time cross into `clk_cpu`. |
| Two tiles share one PLL and one frequency. Why is their boundary a crossing? | Because their clock trees are not balanced against each other: the phase offset is unknown and shifts with voltage and temperature (**mesochronous**). STA cannot bound launch-to-capture arrival, so the boundary uses an async/mesochronous FIFO. |
| If all internal clocks came from one PLL, would CDC disappear? | No. Unbalanced clock trees across large-die tiles (GALS) still create mesochronous crossings, and external interfaces/PHYs still bring foreign clocks onto the chip. |
