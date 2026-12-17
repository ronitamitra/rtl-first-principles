# Interview angles: 06 Multi-bit crossings

Companion to [chapter 6](README.md).

## Mental anchor

- **"What is the one rule for multi-bit crossings?"** When the destination samples, at most one bit may be changing; then the sample is the old value or the new one, never a mix.
- **"Why not put a 2FF on every bit of a bus?"** Each first flop resolves on its own, so with k bits changing the destination can capture any of 2^k combinations.
- **"What are the two ways to meet the rule?"** Hold every bit still and cross one control bit (consolidation, MCP, quasi-static, FIFO), or change only one bit per step (Gray code).
- **"MCP or Gray?"** Gray for counters and pointers that step by one; an MCP with acknowledge for an arbitrary word at any clock ratio.
- **"What is a quasi-static signal?"** A configuration register written only while its reader is idle, so it needs no synchronizer, but the software sequence must guarantee it and an assertion must check it.

## Q&A

| Question | Answer |
|---|---|
| Does matching the wire lengths make a per-bit synchronized bus safe? | No. Even with zero skew every first flop decides alone; the testbench runs a binary counter with zero skew and still reads 154 values it never held in 30,061 samples. |
| A CPU raises `ld` and `en` on the same edge and the DMA needs both. What do you build? | AND them in the CPU domain, launch the result from a flop and cross one bit. Crossed separately, one can be captured a cycle before the other, the two pulses never overlap and the load is lost. |
| When does consolidation not work? | When the bits encode a value. A `cmd[1:0]` going from read (01) to write (10) crossed bit by bit decoded flush on 44 cycles and idle on 33 in the testbench; an encoded value needs a held bus. |
| What is the MCP formulation? | Hold the word still in a source register, cross only a one-bit enable through a toggle synchronizer, and load the word in the destination on the enable pulse with a recirculating mux. The data path gets several destination cycles to settle instead of one. |
| What two timing bounds replace the synchronizer on a held bus? | The bus must arrive before the earliest load, N destination periods after the toggle, which a max-delay constraint states. It must stay stable past the latest load, up to N + 1 periods after the toggle. |
| What does the acknowledge add? | The source keeps the word until the 2-phase handshake completes, and `ack_d` flips on the same edge that loads `data_d`. The hold time is then met by construction at any clock ratio, for about 3 slow-clock cycles per word. |
| What does ready-ack (`READY_ACK = 1`) change? | The load and acknowledge wait for `take_d`, so a busy receiver slows the sender instead of losing words. With the receiver ready 1 cycle in 4, the time per word doubled to 59.9 ns and all 1000 words arrived. |
| Which conditions must hold for Gray code to be safe? | One step per source cycle, a one-bit step at the wrap (free at a power of 2), the Gray register launching the crossing, and bit-to-bit skew below one source period. A step of 2 read 231 values never held. |

## Staff-level follow-ups

| Question | Answer |
|---|---|
| A held bus without acknowledge was signed off with a 50 ns hold at 100 MHz. The CPU gets a 50 MHz DVFS point. What happens? | The latest load moves to 2.5 + 3 × 20 = 62.5 ns, past the next word, and 621 of 1000 words arrived wrong with no error reported. Size a fixed hold at the slowest destination clock, or close the loop with an acknowledge. |
| Someone puts `set_false_path` on the MCP data bus. What is wrong? | It removes every bound, so place-and-route can make the bus slower than the enable and the destination loads a word still in flight. The bus needs a max-delay constraint below the earliest load (chapter 9). |
| A CDC tool shows a Gray bus with one synchronizer per bit. How do you sign it off? | The tool can't tell Gray from binary, so the waiver needs evidence: an assertion in the source domain that `$countones(gray_s ^ $past(gray_s)) <= 1`, plus the bit-to-bit skew constraint. |
| A register is waived as quasi-static. What do you check before accepting the waiver? | That the driver writes it only while the engine is idle: clear `en`, wait for idle to cross back, then write. Firmware that rewrites it on the fly breaks the claim, and an assertion like `en_d |-> $stable(cfg_len)` catches it in simulation. |
| Compare the cost of an MCP with acknowledge and a Gray crossing for 32 bits. | The MCP uses 71 flops and moves one word per ~3 slow cycles, for any value. Gray uses 32 + 32·N flops and runs every source cycle, but only for values that step by one. |
