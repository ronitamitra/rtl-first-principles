# Interview angles: 01 Why a chip has multiple clock sources

Companion to [chapter 1](../01_clock_sources.md).

## Mental anchor

- **"When are two clocks synchronous?"** When the distance between their edges is constant or repeats, whatever their frequencies.
- **"Same frequency, so synchronous?"** No. Two crystals drift apart, and two separately balanced clock trees have an unknown offset.
- **"Where do the crossings come from?"** Sleep power, external interfaces, per-cluster DVFS (dynamic voltage and frequency scaling) and dies balanced tile by tile.

## Q&A

| Question | Answer |
|---|---|
| 200 and 300 MHz come from one PLL. Is a path between them a crossing? | No. Their edges repeat every 10 ns, so STA times the tightest gap, 1.67 ns. Hard to close, but no synchronizer is needed. |
| Two tiles share one PLL and one frequency. Why is their boundary a crossing? | Each tile's clock tree is balanced separately, so the offset between them is unknown and moves with voltage and temperature (mesochronous). STA can't bound it, so the boundary needs a synchronizer or FIFO. |
| Two 125 MHz crystals: one clock or two? | Two (plesiochronous). Up to 200 ppm between them (± 100 ppm at each end) makes their edges walk through every offset, including the capture window, so the link needs an elastic or asynchronous FIFO. |
| Does clock gating create a new clock domain? | No. The gated clock has the same edges with some removed, so STA still times paths to and from it. |
| PCIe sends no clock wire. Where does the receive clock come from? | The PHY recovers it from the data (clock and data recovery, CDR). It follows the far end's crystal, so it is asynchronous to the chip and can stop or jump during link training. |

## Staff-level follow-ups

| Question | Answer |
|---|---|
| How do you constrain the boundary between two NPU tiles on one PLL? | One generated clock per tile root, separate asynchronous groups with `-allow_paths`, and a `set_max_delay` on each crossing. With a single `clk_npu`, STA times tile-to-tile paths as synchronous and never reports the offset. |
| An Ethernet receive path fails a few times a minute in the lab but never in simulation. Where do you look? | The crossing from the recovered receive clock into the system clock. On silicon the two 125 MHz clocks differ by up to 200 ppm, so their offset keeps sweeping through the capture window; testbench clocks with identical periods never move it. |
