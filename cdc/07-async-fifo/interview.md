# Interview angles: 07 Asynchronous FIFO

Companion to [chapter 7](README.md).

## Mental anchor

- **"What crosses in an asynchronous FIFO?"** Only the two Gray-coded pointers, each through one synchronizer per bit; the RAM data is read only after its pointer has crossed.
- **"Why can't you use the synchronous FIFO's count register?"** It would have to be updated by both clocks, and no flop has two clocks, so each side keeps its own pointer and looks at a copy of the other.
- **"How wide are the pointers?"** n + 1 bits for depth 2^n; equal means empty, and in Gray full means the top two bits differ and the rest match.
- **"Can the flags be wrong?"** They are late, never early: each side compares a current pointer with a 2–3 cycle old copy of the other, which only errs on the safe side.
- **"How deep must it be?"** Burst length minus the words read during the burst, counting the start latency, rounded up to a power of 2, provided the average rate fits.

## Q&A

| Question | Answer |
|---|---|
| Why is the RAM read bus safe with no synchronizer? | The word is written on the same edge that advances the pointer, and the pointer needs 2–3 read cycles to cross. By the time the reader may look, the RAM cell has been still for at least 2 read cycles: it is the held bus of chapter 6 with the pointer as the enable. |
| Which domain owns each pointer synchronizer? | The domain that reads it: the write pointer's flops are clocked by `clk_r`, the read pointer's by `clk_w`. |
| Why one extra pointer bit? | With n bits, equal pointers mean both empty and full. The extra bit flips at each wrap, so equal means empty and a difference only in the wrap bit means the writer is a full lap ahead. |
| Why is the Gray full test "top two bits differ"? | The second half of a reflected Gray code mirrors the first, so pointers a lap apart differ in the top two bits. The binary test "top bit differs, rest equal" also matches pointers 3 apart in a depth-4 FIFO. |
| Why register the Gray pointer instead of encoding the binary pointer on the way out? | The Gray register must launch the crossing. A combinational encoder between the binary register and the synchronizers can change several crossing bits at once. |
| How late are the flags? | `empty_r` clears 2–3 read cycles after the first write, so the first read comes 3–4 cycles after it (3.3 measured at 400 → 100 MHz); `full_w` likewise clears 2–3 write cycles after a read. |
| What does a depth-2 FIFO give you compared with the chapter 6 MCP? | 20.0 ns per word against 30 ns, 400 → 100 MHz. It runs at half the reader's rate because 2 entries can't cover the pointer round trip; depth 16 reaches the 10.0 ns reader limit. |
| Does the FIFO need to know the clock frequencies? | No. The testbench passed at four ratios, including two 100 MHz crystals and a DVFS step to 50 MHz, with 0 wrong words; a frequency change only changes the rate. |

## Staff-level follow-ups

| Question | Answer |
|---|---|
| A 400 MHz DMA writes 64-word bursts every 1 µs and can't stall; the reader is 100 MHz. Size the FIFO. | The burst takes 160 ns, the first read comes 33 ns after the first write, so 12 reads complete during the burst. The peak is 64 − 12 = 52 words (testbench: 51, 52 as the writer sees it), which rounds up to 64. |
| The reader in that example drops to 50 MHz under DVFS. Does a deeper FIFO help? | No. 64 words per µs into a reader that takes 50 breaks the average-rate rule, and depth 64 dropped 536 of 2560 words. Size at the slowest reader clock and check the average rate first. |
| Someone synchronizes the binary pointers bit by bit and the simulation passes. Is it safe? | Only by luck. With an empty-only reader a wrong sample lasts one cycle and is masked, but a reader that bursts on the fill level read 4 unwritten entries in the testbench and every later word was out of order. Fill levels and almost-full thresholds are on nearly every production FIFO. |
| What constraints does an asynchronous FIFO need? | Max delay and bit-to-bit skew below one source period on both Gray buses, and a max delay on the RAM read path below the pointer latency (chapter 9). |
| The product needs 48 entries of 512 bits. Do you round up to 64? | Rounding up costs 8,192 flops. A symmetric even-length run from the middle of a reflected Gray code still changes one bit per step at the wrap, so the pointer can count 48 × 2 states; empty stays an equality test, but full needs an index comparison. |
| Only the write side of the FIFO is reset. What goes wrong? | The read side keeps a synchronized copy of a pointer that no longer exists, so the flags compare against a stale value. Reset both sides together (chapter 8). |
