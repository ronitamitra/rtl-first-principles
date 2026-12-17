# 07 — Asynchronous FIFO

**Run it:** `make -C sim ch07` ([FIFO](../rtl/cdc_async_fifo.sv), [testbench](../tb/tb_cdc_async_fifo.sv))

The structures of chapter 6 move one word per round trip: about 3 slow-clock cycles per word with an
acknowledge. A camera interface, an Ethernet MAC or a direct memory access (DMA) engine sends a word
every cycle, and for that the standard structure is the asynchronous FIFO: a small RAM written on one
clock and read on the other. It obeys the one-changing-bit rule of chapter 6 in its simplest form:

> **The data never crosses through a synchronizer. Only two counters cross, each Gray-coded, so one bit
> changes per step. A word is read only after the pointer that announces it has crossed.**

The design follows Cummings' SNUG 2002 FIFO paper, the reference most CDC reviews compare against.

## 7.1 What a FIFO is: a ring buffer read in write order

A FIFO (first in, first out) is a queue in hardware: words leave in the order they arrived. It lets a
producer and a consumer run at different moments, for example a DMA engine that writes a 64-word burst
while a peripheral takes one word at a time. The FIFO stores the difference.

It is built as a RAM used in a ring. A write pointer names the next free slot and a read pointer names
the oldest stored word. Each pointer increments after use and wraps from the last slot to slot 0, so no
word is ever moved:

![Eight RAM slots in a row; words W0 to W4 are stored in slots 2 to 6, the read pointer is at slot 2 and the write pointer at slot 7; the next write goes into slot 7, then the pointer wraps to slot 0](figures/ch07_ring.svg)

With one clock, the flags come from a counter of stored words:

```systemverilog
always @(posedge clk) begin                   // one clock: a plain synchronous FIFO
  if (wr_ok) begin mem[wptr] <= wr_data; wptr <= wptr + 1; end
  if (rd_ok) rptr <= rptr + 1;
  count <= count + wr_ok - rd_ok;             // empty: count == 0, full: count == DEPTH
end
```

Writing while full overwrites a word not yet read (overflow); reading while empty returns a word never
written (underflow). The flags exist to prevent both.

## 7.2 Two clocks: why the counter has to go

With the writer on `clk_w` and the reader on `clk_r`, the `count` register above would have to be
updated by both clocks, and no flop has two clocks. Each side can update only its own pointer. To
compute its flag, each side needs the other side's pointer, which is a multi-bit counter crossing a
clock boundary: exactly the case Gray code solves in chapter 6.

## 7.3 Architecture: a RAM and two Gray pointers

The writer stores a word at the write pointer and increments it. The reader takes the word at the read
pointer and increments that. Each side needs the other's pointer: the reader to know the FIFO is not
empty, the writer to know it is not full. Those two pointers are the only signals that cross:

![Schematic: wr_data into a 16 x 32 RAM in clk_w; wbin with a +1 loop, B to G into the wgray register, which crosses through FF1 and FF2 in clk_r to an equality compare and the empty_r flop; rbin and rgray in clk_r, rgray crossing back through FF1 and FF2 in clk_w to the full compare and full_w flop; rd_data leaves the RAM with no synchronizer](figures/ch07_block.svg)

The 32-bit `rd_data` bus also crosses, with no synchronizer. That is safe because the word is written
on the same edge that advances the pointer, and the pointer then needs 2 to 3 read cycles to cross. By
the time the reader is allowed to look, the RAM cell has been still for at least 2 read cycles. This is
the held bus of chapter 6, with the pointer acting as the enable and the RAM as the holding register.

A clock domain crossing (CDC) tool recognises this structure and reports the RAM path as covered by
the pointer synchronizers. Each synchronizer belongs to the domain that reads it: the write pointer's flops are clocked by `clk_r`,
the read pointer's by `clk_w`.

## 7.4 Pointer width: one extra bit tells full from empty

A FIFO of depth 2^n needs only n address bits, but with n-bit pointers "equal" means both empty and
full. The pointers carry one more bit (n + 1 bits in total, not depth + 1). It flips each time a
pointer wraps, so equal pointers mean empty, and pointers that differ only in that wrap bit mean the
writer is one full lap ahead:

![Depth 4 with 3-bit pointers: pointer 0 to 7 in binary and Gray, RAM address = pointer mod 4. rptr = 2 and wptr = 6 are 4 apart, so full. In Gray, full means the top two bits differ and the rest are equal; a test for only the top bit flags wptr = 5, rptr = 2 as full with 3 words stored](figures/ch07_pointers.svg)

In binary, full is "top bit differs, rest equal". In Gray the test changes, because the second half of a
reflected Gray code mirrors the first: two pointers a full lap apart differ in their top **two** bits
and match in the rest. [`cdc_async_fifo`](../rtl/cdc_async_fifo.sv) compares in Gray, so no conversion
sits in the flag path:

```systemverilog
full_w  <= (wgray_nx ^ rgray_w) == FULL_XOR;   // FULL_XOR = 'b11000 for depth 16
empty_r <=  rgray_nx == wgray_r;
```

> **Common mistake:** copying the binary full test onto Gray pointers. "Top bit differs, rest equal"
> is true one lap apart in binary, but in Gray it also matches pointers 3 apart in a depth-4 FIFO.

## 7.5 Crossing the pointers: register the Gray code first

Each pointer is held twice in its own domain: in binary, to address the RAM, and in Gray, to cross.
The Gray register is loaded from the next binary value, so both change on the same edge, and the Gray
register is the launching flop (chapter 4). All three Gray conditions of chapter 6 hold: a pointer
steps by one, wraps at a power of 2, and launches from a register.

A binary pointer sampled mid-change can arrive as any mix of old and new bits: 7 → 8 can read as 15 or
0. How much that hurts depends on what the reader does with the copy. With only an equality test for
empty and one read per cycle, a wrong sample lasts one cycle, and the one read it allows is of a word
that was really written: the pointer was moving only because that write had just landed.

A reader that trusts the number goes wrong. Here an audio DMA waits until 6 words (one 5.1 frame) are
stored, then reads 6 in a row. The writer runs at 100 MHz and the reader at 400 MHz, with chapter 4's
metastability model:

| Pointers | Reader | Words read | Unwritten entries read | Wrong words |
|---|---|---|---|---|
| Binary, `cdc_sync` per bit | Stalls on `empty_r` | 20,000 | 0 | 0 |
| Binary, `cdc_sync` per bit | 6-word bursts on the level | 20,022 | 4 | 19,917 |
| Gray (`cdc_async_fifo`) | 6-word bursts on the level | 19,998 | 0 | 0 |

After the first bad read, every later word is out by one. With plain RTL flops all three rows read 0.
The binary FIFO still fails when a wrong sample lasts two cycles: second-stage metastability, or bit
skew above one period. Fill levels, almost-full thresholds and burst requests are on nearly every
production FIFO. Only Gray pointers make them safe.

> **Common mistake:** synchronizing the binary pointer, or Gray-coding it with a combinational encoder
> between the binary register and the synchronizers. Either way several crossing bits can change at
> once.

> **Timing:** 1 source cycle plus 2–3 destination cycles before the other side sees a pointer.
> **Power:** one pointer bit switches per word. **Area:** an extra Gray register per side, n + 1
> bits, plus XOR encoders.

## 7.6 Full and empty flags: late but never wrong

Each flag compares a local pointer, which is current, with a copy of the other pointer that is 2 to 3
cycles old. The copy can only lag the truth. A late write pointer makes the reader think the FIFO
holds fewer words than it does; a late read pointer makes the writer think it holds more. Both errors
are on the safe side (pessimistic):

![Waveform: wgray changes at 3.2 ns; FF1 samples it at the 5 ns read edge, FF2 at 15 ns, empty_r falls at 25 ns and the first read happens at 35 ns; the shaded interval where one word is stored and empty_r is still 1 is marked safe](figures/ch07_flags.svg)

`empty_r` clears 2 to 3 read cycles after the first write, so the first read comes 3 to 4 cycles after
it. `full_w` likewise clears 2 to 3 write cycles after a read. The fill levels follow the same rule: `rd_level` never exceeds the truth and `wr_level`
never falls below it, which is why the 6-word burst of §7.5 is safe with Gray pointers.

The testbench checks every word, and an oracle checks the true occupancy on every access, at four clock
ratios with random enables and the metastability model:

| Writer → reader | Words | Wrong | Overflow | Underflow | Writes refused (full) |
|---|---|---|---|---|---|
| DMA 400 → CPU 100 MHz | 4,000 | 0 | 0 | 0 | 1,413 |
| CPU 100 → DMA 400 MHz | 4,000 | 0 | 0 | 0 | 0 |
| 100.0 → 100.3 MHz, two crystals | 4,000 | 0 | 0 | 0 | 0 |
| DMA 400 → CPU 50 MHz after DVFS | 4,000 | 0 | 0 | 0 | 12,049 |

The FIFO needs no knowledge of the frequencies, so a change of the CPU clock by dynamic voltage and
frequency scaling (DVFS) only changes the rate. The cost of the late flags is throughput when the FIFO
is shallow. At full rate, 400 → 100 MHz:

| Depth | Time per word | First read after first write |
|---|---|---|
| 2 | 20.0 ns | 3.3 read cycles |
| 16 | 10.0 ns (reader limit) | 3.3 read cycles |

A depth-2 FIFO is the second holding register mentioned in chapter 6, and it beats the 30 ns per word of
the multi-cycle path (MCP) with acknowledge. It runs at half rate because 2 entries cannot cover the
round trip of the pointers.

> **Common mistake:** using `full_w` in the read domain or `empty_r` in the write domain. Each flag is
> valid only in the domain that computes it.

## 7.7 Depth calculation: burst, read rate and start latency

A FIFO absorbs bursts. It cannot fix an average rate mismatch: if the writer sends more words per
second than the reader takes, no depth is enough. Within that limit, the depth must hold every word
that arrives during a burst minus every word that leaves:

> D ≥ B − ⌊(B · T_w − L) / T_r⌋, then round up to a power of 2

B is the burst length, B · T_w the time the burst takes to arrive, L the delay before the first read
(the pointer crossing of §7.6), and T_r the time per read.

**Worked numbers.** A 400 MHz DMA engine writes 64-word bursts, one every 1 µs, and cannot stall. A
100 MHz reader takes one word per cycle:

1. The burst arrives in 64 × 2.5 = 160 ns.
2. The first read comes L = 3.3 × 10 = 33 ns after the first write (measured above).
3. Reads during the burst: (160 − 33) / 10 = 12.7, so 12 complete reads.
4. Peak occupancy: 64 − 12 = 52 words. The testbench measured 51, and 52 as seen by the writer,
   whose copy of the read pointer is late.
5. Round up: depth 64. The average rate is 64 words per µs against a capacity of 100.

![Occupancy over time: rises at 0.4 words per ns, reads start at 33 ns, peak about 51 at 160 ns, then drains at 1 word per 10 ns to zero near 670 ns. Depth 32 line marked 798 of 2560 dropped, depth 64 line marked 0 dropped](figures/ch07_depth.svg)

| Depth | Reader | Words offered | Dropped | Peak (true / writer's view) |
|---|---|---|---|---|
| 32 | 100 MHz | 2,560 | 798 | 31 / 32 |
| 64 | 100 MHz | 2,560 | 0 | 51 / 52 |
| 64 | 50 MHz after DVFS | 2,560 | 536 | 64 / 64 |

The last row breaks the average-rate rule: 64 words per µs into a reader that takes 50. Size the depth
at the slowest reader clock, and if the reader can stall (idle cycles), use its sustained rate for T_r.

> **Common mistake:** sizing from the frequency ratio alone and leaving out the start latency L. Without
> it, step 3 gives 16 reads and a depth of 48, which still rounds to 64 here but not when the burst is
> close to a power of 2.

> **Timing:** depth adds no latency to the first word. **Power:** RAM leakage and clock load grow with
> depth. **Area:** 32 bits per entry; at depth 16 the RAM is 512 of the 552 flops.

## 7.8 Depths that are not a power of 2

The Gray conditions require the pointer to wrap at a power of 2, so most teams round the depth up. When
the RAM is wide, say 48 entries of 512 bits, the jump to 64 entries costs 8,192 flops.

A reflected Gray code allows another option. Any even-length run taken symmetrically from the middle of
the code still changes one bit per step, including at the wrap, because codes equidistant from the
centre differ only in the top bit. The pointer counts through that run. Empty is still equality, but
full can no longer use the two-top-bits test: each side converts to an index and compares there.

> **Common mistake:** a mod-N binary counter with a Gray encoder. The wrap from N − 1 to 0 changes
> several bits (chapter 6, condition 2).

> **Timing:** a conversion in the flag path. **Power:** n/a, same switching per word.
> **Area:** saves the RAM rows between the needed depth and the next power of 2.

## 7.9 Project hook: integrating an asynchronous FIFO

| Item | What to do |
|---|---|
| Depth | Burst formula of §7.7 at the slowest reader clock; check the average rate first |
| Pointers | Gray, registered, one `cdc_sync` per bit; `STAGES` from the failure-rate (MTBF) budget (chapter 2) |
| Flags and levels | Use each only in its own domain; burst on `rd_level`, never on a binary copy |
| Constraints | Max delay and bit-to-bit skew below one source period on both Gray buses; max delay on the RAM read path below the pointer latency (chapter 9) |
| Reset | Reset both sides together; a one-sided reset leaves a stale pointer in the other domain (chapter 8) |
| Verification | Random enables at several clock ratios, the metastability model, and a scoreboard on every word |
| CDC tool | Declare the FIFO so the RAM path is reported as covered, not waived |

---

## Key takeaways

- An asynchronous FIFO carries a stream at full rate between any two clocks; only its two Gray-coded pointers cross, and the RAM data is read only after its pointer has crossed.
- Pointers are n + 1 bits for depth 2^n. Equal means empty; full in Gray means the top two bits differ and the rest match.
- Register the Gray pointer before the synchronizers. Binary pointers produce invented fill levels, and a reader that trusts the level reads entries that were never written.
- Each side compares a current pointer with a late copy of the other, so empty and full clear late but never too early; the cost is a first read 3 to 4 cycles after the write, and lost throughput in shallow FIFOs.
- Depth ≥ burst − reads during the burst, counting the pointer start latency, rounded up to a power of 2, sized at the slowest reader and valid only if the average rate fits.
- Non-power-of-2 depths need a symmetric Gray run and index-based flags; most designs round up instead.
