# 06 — Multi-bit crossings

**Run it:** `make -C sim ch06` ([MCP](../rtl/cdc_mcp.sv), [Gray](../rtl/cdc_gray_sync.sv), [testbench](../tb/tb_cdc_multi_bit.sv))

A single bit needs one synchronizer (chapter 4) and the right event structure (chapter 5). A bus needs
more: a 2-flop synchronizer (2FF) on every bit delivers 32 clean bits that may not belong to the same
moment. Every safe multi-bit crossing follows one rule:

> **The one-changing-bit rule:** when a destination edge samples a multi-bit value, at most one of its
> bits may be changing. Then the sample is either the old value or the new one, never a mix.

There are two ways to meet it. Hold every bit still and cross a single control bit (consolidation, the
multi-cycle path formulation, quasi-static configuration, and the FIFO of chapter 7). Or change only one
bit per step (Gray code).

## 6.1 Why a synchronizer per bit fails on a bus

When several bits change on the same source edge and a destination edge lands inside their sampling
window, each bit's first flop (FF1) resolves to old or new on its own (chapter 2). With k bits changing,
the destination can capture any of 2^k combinations:

![Counter steps 7 to 8; a destination edge between bit arrivals captures 1110 = 14](../03-functional-cdc-bugs/figures/ch03_bus_skew.svg)

Matching wire lengths doesn't fix it: even with zero skew every FF1 decides alone. The testbench runs
the counter with zero skew and still reads values it never held (§6.5).

## 6.2 Consolidation: cross one control instead of two

First ask whether the destination needs several bits at all. If it acts only on a combination, such as
"load" AND "enable", combine them in the source, launch the result from a flop, and cross one bit:

![Problem: ld and en each pass through their own 2FF and edge detector, and an AND combines the two pulses; ld is captured one cycle before en, so the pulses never overlap and no load happens. Fix: AND ld and en in the source, flop, cross once, and regenerate a second enable with a destination flop](figures/ch06_consolidate.svg)

Here a CPU raises `ld` and `en` on the same edge. Both change inside the window of the 1.9 ns DMA edge:
`ld`'s FF1 resolves to 1, `en`'s to 0 and catches up one cycle later. Each edge detector fires for one
cycle, the two pulses never overlap, and the load is lost. With one crossing there is one pulse, at
4.4 ns or 6.9 ns, and either is correct.

The same applies to sequenced controls: if `en2` must follow `en1` by one cycle, cross `en1` only and
regenerate `en2` with a destination flop (`load2` in the figure). Two separate crossings can arrive with
a gap or an overlap between them.

Consolidation fails when the bits encode a value. A DMA command `cmd[1:0]` (00 idle, 01 read, 10 write,
11 flush) that changes from read to write flips both bits. Crossed bit by bit, the DMA can see 11 or 00
for one cycle:

![Schematic: cmd[1] and cmd[0] each cross through FF1 and FF2, and an AND decodes flush. Waveform: cmd goes from 01 to 10 inside the window of the 1.9 ns edge; cmd_d[1] rises a cycle before cmd_d[0] falls, so flush is decoded for one cycle](figures/ch06_encoded.svg)

In the testbench the CPU switches between read and write 10,021 times and never sends flush or idle. The
DMA decodes flush on 44 cycles and idle on 33. An encoded value needs a held bus (§6.3, §6.4).

A CDC tool reports two separately synchronized signals that meet in logic as reconvergence. Treat that
report as a real bug until the bits are consolidated or held.

> **Common mistake:** crossing `valid` and `mode` separately and combining them downstream
> (reconvergence, chapter 3). The destination can act on the new `valid` with the old `mode`.

> **Timing:** one source cycle for the combining flop. **Power:** one synchronizer fewer.
> **Area:** saves 2–3 flops per merged control.

## 6.3 Held bus with a synchronized enable

When the data really is several bits, hold the word still in a source register and cross only a
one-bit enable through the toggle synchronizer of chapter 5. The destination loads the word on the
enable pulse. The data path gets several destination cycles to settle instead of one, so this is called
a multi-cycle path (MCP) formulation.

The destination register is a mux that recirculates the flop's own output until the enable arrives
(a mux-recirculation synchronizer):

![Schematic: data_q bus and tog_s toggle flop in clk_dma; tog_s crosses through FF1 and FF2, an XOR with a delayed copy makes load, which selects the mux in front of data_d. Waveform: the earliest load is 2 CPU periods after tog_s, the latest 3 periods when the first edge falls inside the window](figures/ch06_held_bus.svg)

The bus bits are never synchronized, so two timing requirements replace the synchronizer:

- **Arrive before the earliest load.** If a destination edge comes just after the toggle, the load
  follows N destination periods later (N = synchronizer stages). Static timing analysis (STA) can't
  infer this bound between asynchronous clocks; a max-delay constraint states it (chapter 9).
- **Stay stable past the latest load.** The clock phase is unknown, so the first edge that sees the
  toggle can be up to one period away, or one more if the toggle lands in its sampling window. The
  load then comes up to N + 1 periods after the toggle.

**Worked numbers.** A 400 MHz DMA sends 32-bit words to a 100 MHz CPU (T = 10 ns) with N = 2. The
toggle leaves its flop one DMA cycle (2.5 ns) after the word, so the latest load is
2.5 + 3 × 10 = 32.5 ns after the word changes. The testbench sends 1000 words:

| Word held | CPU clock | Latest load | Wrong words of 1000 |
|---|---|---|---|
| 8 DMA cycles, 20 ns | 100 MHz | 32.5 ns | 999 |
| 20 DMA cycles, 50 ns | 100 MHz | 32.5 ns | 0 |
| 20 DMA cycles, 50 ns | 50 MHz after DVFS | 2.5 + 3 × 20 = 62.5 ns | 621 |

In the last row dynamic voltage and frequency scaling (DVFS) halves the CPU clock, the latest load
moves past the next word, and 62% of the words arrive wrong with no error reported. Size a fixed hold
at the slowest destination clock.

A CDC tool accepts the unsynchronized bus only if it can trace the destination flops' load enable
back to a synchronized control. Otherwise it reports every data bit as a missing synchronizer.

> **Common mistake:** applying `set_false_path` to the data bus. It removes every bound, so place-and-route
> can make the bus slower than the enable, and the destination loads a word still in flight.

> **Timing:** N to N + 1 destination cycles of latency, one word per hold period. **Power:** the bus
> switches once per word and has no synchronizer flops. **Area:** 2 × 32 data flops plus 4 for the
> toggle path.

## 6.4 Closing the loop: MCP with acknowledge

Replace the fixed hold with an acknowledge. The source keeps the word until a 2-phase request/acknowledge
handshake (chapter 5) completes. `ack_d` flips on the same edge that loads `data_d`, so when the
acknowledge reaches the source the load has already happened, at any clock ratio:

![Schematic: data_hold with a recirculating mux and the req_s toggle in clk_dma, req1/req2 and ack_d in clk_cpu, the pulse_d XOR selecting the data_d mux, and ack1/ack2 back in clk_dma feeding the ready_s XNOR. Waveform: data_hold stays W0 until ack_s returns; data_d loads W0 at 23 ns and W1 at 53 ns](figures/ch06_mcp.svg)

[`cdc_mcp`](../rtl/cdc_mcp.sv) is the 2-phase handshake of chapter 5 plus two data registers:

```systemverilog
always @(posedge clk_s)                       // source: toggle req and hold the word
  if (send_s && ready_s) begin req_s <= ~req_s; data_hold <= data_s; end
assign ready_s = (req_s == ack_s);            // ack has caught up: free to send

assign avail_d = req_d ^ ack_d;               // destination: a word is waiting
assign load_d  = avail_d & (READY_ACK ? take_d : 1'b1);
always @(posedge clk_d) begin
  valid_d <= load_d;
  if (load_d) begin data_d <= data_hold; ack_d <= req_d; end   // ack leaves on the load edge
end
```

The testbench sends 1000 random 32-bit words as fast as `ready_s` allows:

| Direction | Wrong words of 1000 | Time per word |
|---|---|---|
| CPU 100 MHz → DMA 400 MHz | 0 | 29.9 ns |
| DMA 400 MHz → CPU 100 MHz | 0 | 30.0 ns |
| DMA 400 MHz → CPU 50 MHz after DVFS | 0 | 59.9 ns |
| DMA 400 MHz → CPU 100 MHz, ready-ack, receiver ready 1 cycle in 4 | 0 | 59.9 ns |

Every round trip costs about 3 cycles of the slower clock, in either direction. The arrive-before-load
bound of §6.3 still applies; the stay-stable bound is now met by construction.

With `READY_ACK = 0` the word loads on arrival, so the destination must always accept it. With
`READY_ACK = 1` (ready-ack), `avail_d` flags a waiting word, and the load and acknowledge wait for
`take_d`. A busy receiver then slows the sender instead of losing words: in the last row the time per
word doubles and all 1000 still arrive.

Like every 2-phase handshake, both sides must reset together (chapter 5). If the source needs to write
the next word while the first is still in flight, add a second holding register; that is a two-entry
FIFO (chapter 7).

> **Common mistake:** reading `data_hold` directly in the destination instead of the loaded copy
> `data_d`. The bus is guaranteed stable only at the load edge.

> **Timing:** about 3 slow-clock cycles per word at any ratio, plus any ready-ack wait. **Power:** 6
> control flops that clock whether or not a word is in flight. **Area:** 71 flops for 32 bits (2 × 32
> data, 1 valid, 6 handshake).

## 6.5 Gray code for counters and pointers

When the value is a counter or a pointer that steps by one, encode it so that each step changes exactly
one bit (Gray code). Then one synchronizer per bit is safe: a sample taken mid-change is the old count
or the new one, and both are real. The destination may skip counts but never sees one that didn't exist:

![Schematic: binary counter, an XOR encoder and the gray_s register in clk_dma, 8 bits through FF1 and FF2 in clk_cpu, then an XOR decoder to bin_d. Waveform: binary 7 to 8 changes four bits and each FF1 resolves alone; Gray 7 to 8 changes only g3, so FF1 holds 7 or 8](figures/ch06_gray.svg)

```systemverilog
always @(posedge clk_s) gray_s <= bin_s ^ (bin_s >> 1);  // encode, then register in the source
assign bin_d[i] = ^(gray_d >> i);                         // decode in the destination, bit i
```

Each Gray bit is 1 where two neighbouring binary bits differ. Decoding reverses it: binary bit i is
the XOR of all Gray bits from the top down to bit i, which is `^(gray_d >> i)`. A Gray counter can keep
a binary register beside the Gray one: twice the flops, but no decode in the path to the next count.

An 8-bit counter runs at 400 MHz and the 100 MHz CPU reads it, with the metastability model of
chapter 4:

| Crossing | Samples | Values the counter never held |
|---|---|---|
| Binary, `cdc_sync` per bit | 30,061 | 154 |
| Gray, steps of 1 | 30,061 | 0 |
| Gray, steps of 2 | 30,061 | 231 |

With plain RTL flops all three rows read 0, the same blind spot as chapter 3. Gray code holds only
under four conditions:

1. **One step per source cycle.** A step of 2 changes two Gray bits (last row).
2. **The wrap is a one-bit step too.** At a power of 2 it is free (1000 back to 0000). A plain count of
   0 to 5 that wraps from 5 to 0 changes Gray 111 to 000, three bits; other even lengths need a special
   Gray sequence (chapter 7).
3. **The Gray register launches the crossing.** A combinational encoder in front of the synchronizers
   can glitch several bits at once (chapter 4).
4. **Bit-to-bit skew below one source period** (2.5 ns at 400 MHz). Otherwise two successive one-bit
   changes reach the destination together. A max-delay constraint enforces it (chapter 9).

A CDC tool sees a bus with one synchronizer per bit and can't tell Gray from binary. Back the waiver
with an assertion in the source domain: `$countones(gray_s ^ $past(gray_s)) <= 1`.

This is also the answer to chapter 5's back-to-back events: count them in the source and cross the Gray
count. The CPU subtracts successive samples, so skipped samples lose no events.

> **Common mistake:** Gray-coding a value that can jump, such as a loadable counter or a plain count
> that wraps at 6. One jump changes several bits and breaks the rule.

> **Timing:** one source cycle plus N to N + 1 destination cycles of latency; the counter runs at
> full rate. **Power:** one bit switches per step, less than binary. **Area:** 24 flops for 8 bits
> (8 Gray, 16 synchronizer), plus XOR trees.

## 6.6 Quasi-static signals: configuration held by software

A configuration register written only while the logic that reads it is idle can cross with no
synchronizer (quasi-static). This is an MCP whose hold time comes from the software sequence instead
of hardware. A typical case is a DMA burst length, programmed once before each job:

![Schematic: cfg_len bus crosses directly to the DMA engine; en crosses through FF1 and FF2 as en_d; idle returns through cdc_sync. Waveform: cfg_len may change before en is set and after idle is seen, and is frozen in between](figures/ch06_quasi_static.svg)

Software writes `cfg_len`, then sets `en`, which crosses through `cdc_sync`. By the time `en_d` rises,
`cfg_len` has been stable for at least one CPU cycle plus the 2–3 DMA cycles `en` needs to cross. To
change it, software clears `en` and waits until the DMA's idle status has crossed back before writing.

A CDC tool reports `cfg_len` as an unsynchronized crossing. Declaring it quasi-static waives the report,
so the claim needs a check behind it:

```systemverilog
// DMA domain: cfg_len must not move while the engine runs
assert property (@(posedge clk_dma) disable iff (!rst_dma_n) en_d |-> $stable(cfg_len));
```

> **Common mistake:** waiving a register as quasi-static when firmware rewrites it while the block runs,
> for example to change a rate on the fly. Check the driver's write sequence, not only the RTL.

> **Timing:** none in hardware; software waits for idle. **Power:** no synchronizer flops. **Area:** none,
> which is why it is popular. The cost moves to verification and software.

## 6.7 Project hook: picking the structure

| What crosses | Example | Structure | Latency | Rate | Flops for 32 bits |
|---|---|---|---|---|---|
| Controls used together | load + enable | Consolidate, one `cdc_sync` | N to N + 1 dest cycles | As a single bit | 2–3 |
| Counter or pointer, ±1 per cycle | Event count, FIFO pointer | Gray + `cdc_sync` per bit | 1 source + N to N + 1 dest cycles | Every source cycle, samples skip | 32 + 32·N |
| Encoded control, word, any clocks | DMA command, status word | MCP with acknowledge (`cdc_mcp`), ready-ack if the receiver can stall | ~3 slow cycles | 1 word per ~3 slow cycles | 71 |
| Word, slowest clock known, sparse | Periodic sensor sample | Held bus + toggle enable | N to N + 1 dest cycles | 1 word per hold time | 68 |
| Configuration written while idle | Burst length | Quasi-static + assertion | Software | Rare | 0 |
| Stream of words, back to back | Packets | Asynchronous FIFO | Chapter 7 | 1 word per cycle | RAM + pointers |

A binary bus through one `cdc_sync` per bit is never on the list. For every held-bus row, add the data
max-delay constraint (chapter 9), and record any fixed hold time with the slowest destination clock it
was sized for.

---

## Key takeaways

- A multi-bit value crosses safely only if at most one of its bits is changing when the destination samples it.
- If the destination needs only a combination of controls, combine them in the source and cross one bit. Encoded bits can't be combined; they need a held bus.
- An MCP holds the word still and crosses one enable. The bus must arrive before the earliest load and stay stable past the latest, N + 1 destination periods after the enable.
- An acknowledge makes the hold time automatic at any clock ratio, for about 3 slow-clock cycles per word.
- Gray code makes a per-bit synchronizer safe for values that step by one, wrap at a power of 2 and launch from a register; skipped samples are fine, invented values are not.
- Quasi-static configuration needs no synchronizer, but the software sequence must guarantee it and an assertion must check it.
