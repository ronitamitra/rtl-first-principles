# Interview angles — 01 Why a chip has multiple clock sources

> **Status:** parked draft. It keeps the Q&A removed from chapter 1 and will be expanded later as its own sub-article.
> Companion to [../01_clock_sources.md](../01_clock_sources.md).

| Question | Expert answer |
|---|---|
| Two clocks run at exactly 125 MHz. Are they synchronous? | Only if they come from one source with a fixed phase. Two 125 MHz clocks from different crystals are asynchronous: the same nominal frequency, but their edges drift. |
| Clocks of 200 and 300 MHz come from one PLL. Is a path between them a crossing? | No. The offset cycles through a fixed set, so STA checks the tightest pair. That pair can be very close, so these paths are often hard to close. |
| A divider makes `clk_25` from `clk_100`. Anything to watch? | It's a generated clock, so STA times it. The divider adds delay that clock tree synthesis must balance, or hold violations appear between the two clocks. |
| Does clock gating create a new clock domain? | No. The gated clock has the same edges with some removed. It does raise its own questions, such as signals arriving at a block whose clock is stopped (chapter 12). |
| PCIe and USB send no clock wire. Where does the receive clock come from? | The PHY rebuilds it from transitions in the data (clock and data recovery, CDR). It follows the far end's crystal, so it is asynchronous to the chip, and it can stop or jump during link training or unplug. |
| `clk_cpu` is off in sleep. What handles the wake-up? | Logic on `clk_aon`. It restarts the main PLL and waits for the lock signal (crossed into `clk_aon`), then releases the CPU reset. Only after that do the wake reason and time cross into `clk_cpu`. |
| Two tiles share one PLL and one frequency. Why is their boundary a crossing? | Their clock trees aren't balanced to each other, so the offset is unknown and moves with temperature and voltage. Same frequency with an unknown phase is called mesochronous (chapter 2). It's designed like an asynchronous boundary, sometimes with cheaper special synchronizers. |
| If every clock came from one PLL, would CDC disappear? | No. External interfaces, the always-on domain and independently scaled blocks still bring in clocks with no fixed phase relationship to the rest of the chip. |
