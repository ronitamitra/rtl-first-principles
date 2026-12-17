# Interview angles: 04 Synchronizers

Companion to [chapter 4](../04_synchronizers.md).

## Mental anchor

- **"When is a bare synchronizer enough?"** For a single-bit held level whose reader tolerates N or N + 1 cycles of latency. Pulses and buses need more.
- **"What are the structural rules?"** Launch from a flop, nothing but wire before FF1, FF1 drives only FF2, fan out after the last stage, reset to the source's value.
- **"How many flops?"** Enough that the fleet MTBF clears the target at the worst corner. N flops give N − 1 periods of settling.
- **"What can the back end break?"** Merged or retimed stages, slow cells, scan flops, stages placed apart, and wildcard false paths.

## Q&A

| Question | Answer |
|---|---|
| Why is synchronizer latency 2 or 3 cycles, never exactly 2? | If FF1 settles to the old value, the change arrives one cycle later. The testbench measured 61,266 changes at 2 edges and 1,288 at 3, while RTL simulation always shows 2. |
| Why must FF1 drive only FF2 through the shortest wire? | Any wire or load comes out of the settling time. In the script's 1 GHz low-voltage case, another 100 ps divides the MTBF by about 150, from 7 days to about an hour. |
| Why does one extra flop help so much? | The chance FF1 is still unsettled is e^(−t_r/τ), and each further stage multiplies MTBF by e^(t_r/τ) again. In the testbench each stage divides failures by about 100. |
| Why does `cdc_sync` have no width parameter? | It must never be used per bit of a bus, which would create the skew bug of chapter 3. |
| What goes wrong if the stages reset to 0 but the source resets to 1? | After reset release the stages shift in the 1, and an edge detector reports a 0 → 1 event nobody sent. |
| Why write the synchronizer as one named module rather than inline? | The CDC checker, synthesis and constraint scripts can find every copy by one name, and the file list can swap in a library cell or a metastability model. |

## Staff-level follow-ups

| Question | Answer |
|---|---|
| A 2FF was safe on the last project at 1 GHz. Can you reuse it at 3 GHz? | No. With the chapter's cell and target, 1 GHz nominal needs 2 stages, 1 GHz low voltage needs 3 and 3 GHz needs 4. A low-power process flavour at low voltage needs 6. Rerun `tools/mtbf.py` with the library's τ and T_W. |
| How do you constrain a synchronizer for STA? | Bound the source-to-FF1 path with `set_max_delay`, and keep every stage-to-stage path timed with its own `set_max_delay`, such as 0.4 ns at 1 GHz. A wildcard `set_false_path` to the synchronizer removes the stage paths too, and place-and-route can spread the stages apart. |
| Where does 0.4 ns between stages come from? | Each stage must give 541 ps of settling at 1 GHz, so 1,000 − 541 − 30 ps of clock uncertainty leaves 429 ps for clock-to-Q, wire and setup. Derive it again for other clocks and corners. |
| What should DFT and library selection do with synchronizer flops? | Exclude them from scan, because scan flops raise τ by 6–10% in 65 nm data, and use low-threshold cells, because high-threshold flops have about 1.5× the τ. Mark the stages dont-touch so synthesis can't merge, retime or upsize them. |
