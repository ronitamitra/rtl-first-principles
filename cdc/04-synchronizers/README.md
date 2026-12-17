# 04 — Synchronizers

**Run it:** `make -C sim ch04` ([RTL](../rtl/cdc_sync.sv), [testbench](../tb/tb_cdc_sync.sv))

Every single-bit asynchronous crossing on a system-on-chip (SoC) lands on a synchronizer. It is the
smallest clock domain crossing (CDC) structure, and pulse synchronizers, handshakes and asynchronous
FIFOs (first-in, first-out buffers) all contain one.

## 4.1 What is a synchronizer, and when is it enough?

A synchronizer is a chain of N flops in the destination domain with nothing between them. FF1 may go
metastable. It gets almost a full clock period to settle before FF2 samples it, and only the last flop
drives logic. The red numbers are the rules in §4.2.

![Source flop, FF1 and FF2 in one synchronizer instance, fanned out to three consumers, with the five rules numbered](figures/ch04_rules.svg)

Settling costs latency. If FF1 settles to the old value, the change arrives one cycle later. In the
testbench, 62,555 level changes pass through a 2-flop synchronizer (2FF): 61,266 take 2 destination
edges and 1,288 take 3.

**Where a bare `cdc_sync` is enough:** a single-bit held level (`pll_lock`, `wake_req`, a status flag)
whose reader tolerates N or N + 1 cycles of latency. Pulses → chapter 5. Buses → chapters 6 and 7.

> **Common mistake:** designing downstream logic for a fixed 2-cycle latency because RTL simulation
> always shows 2. On silicon it is 2 or 3.

## 4.2 Which rules keep it safe?

Every rule protects FF1's settling time or stops false events from entering. MTBF (mean time between
failures) is the measure of how often a synchronizer fails (chapter 2).

1. **Leave the source domain from a flop.** The destination can sample a glitch from combinational
   logic (chapter 3). Registering the result costs one source cycle and one flop. Glitch-free-looking
   RTL isn't enough, because synthesis can restructure the gates.
2. **Nothing between the source flop and FF1 but wire.** If the logic needs signals from two source
   clocks (multi-clock fan-in, chapter 3), synchronize one into the other's domain, combine them there,
   register the result, then cross once. This costs one more synchronizer and one flop.
3. **FF1 drives only FF2, through the shortest wire.** In the script's 1 GHz low-voltage 2FF case, the
   fleet MTBF is 7.0 days. Another 100 ps of wire divides it by e⁵ ≈ 150, to about an hour.
4. **Fan out only after the last stage.** A synchronizer per consumer makes the copies disagree for a
   cycle (divergence, chapter 3).
5. **Reset the stages to the source flop's reset value** (§4.4).

Rule 2 removes the short pulse but doesn't order events between the two source clocks. In chapter 3's
`cpu_idle & dma_idle`, the CPU must still hold `cpu_idle` low until the DMA reports busy.

```systemverilog
module cdc_sync #(
  parameter int STAGES    = 2,
  parameter bit RESET_VAL = 1'b0   // must equal the source flop's reset value
) (
  input  wire clk, rst_n,          // destination clock and reset
  input  wire d,                   // straight from a source-domain flop
  output wire q
);
  wire [STAGES:0] s;
  assign s[0] = d;
  genvar k;
  for (k = 0; k < STAGES; k = k + 1) begin : g_stage
    cdc_sync_ff #(.RESET_VAL(RESET_VAL)) u_ff (.clk(clk), .rst_n(rst_n), .d(s[k]), .q(s[k+1]));
  end
  assign q = s[STAGES];
endmodule

// Instantiation: the u_cdc_ prefix is what constraint scripts and CDC setup match on
cdc_sync #(.STAGES(3), .RESET_VAL(1'b1)) u_cdc_dma_idle (.clk(clk_cpu), .rst_n(rst_cpu_n),
                                                         .d(dma_idle_q), .q(dma_idle_cpu));
```

`cdc_sync` has no width parameter, because it must never be used per bit of a bus. Each stage is a
separate module, so the file list can swap the [plain flop](../rtl/cdc_sync_ff.sv) for a library
synchronizer cell or for the [metastability model](../tb/cdc_sync_ff_model.sv).

> **Common mistake:** writing the synchronizer inline, as `always @(posedge clk) {s2, s1} <= {s1, d};`.
> It works, but the CDC checker, synthesis and constraint scripts can't find every copy by one name.

## 4.3 How many flops?

Pick N with `python3 tools/mtbf.py` so that the fleet MTBF clears the target at the worst corner.

The table uses the script's example cell, 10 million synchronizers and a target of 1,000 years. The
low-voltage rows cover dynamic voltage and frequency scaling (DVFS):

| Destination clock | Corner | τ | Settling needed | One stage gives | N |
|---|---|---|---|---|---|
| 1 GHz | nominal | 10 ps | 541 ps | 910 ps | 2 |
| 1 GHz | low voltage | 20 ps | 1,082 ps | 865 ps | 3 |
| 3 GHz | nominal | 10 ps | 552 ps | 243 ps | 4 |
| 1 GHz | low voltage, low-power process flavour (τ ×3.4) | 68 ps | 3,679 ps | 865 ps | 6 |

The first flop only captures, so N flops give N − 1 periods of settling. A faster clock shrinks what
one stage gives, and a slower corner or library raises what is needed. For your own clock, run
`python3 tools/mtbf.py --f-clk 2e9` with your library's τ and window T_W.

**Why one more flop helps so much.** The settling time t_r is the clock period minus what the flops, the
wire and the clock uncertainty use up. The chance that FF1 is still unsettled is e^(−t_r/τ), where τ is
the cell's settling constant (chapter 2). Each further stage multiplies the MTBF by e^(t_r/τ) again.

The testbench runs a 3-stage chain for one million 1 GHz cycles, with flops that go metastable and
settle after a random time:

![Measured metastable events per stage against the formula: 43,764 at FF1, 453 at FF2, 4 at FF3, 3,287 after 0.4 ns of logic](figures/ch04_measured.svg)

| Event | Measured | Formula |
|---|---|---|
| FF1 goes metastable | 43,764 | 43,807 |
| FF2 samples FF1 unresolved: a 2FF failure | 453 | 440 |
| FF3 samples FF2 unresolved: a 3FF failure | 4 | 4.6 |
| Flop after FF1 through 0.4 ns of logic | 3,287 | 3,251 |

Each stage divides the failures by about 100. Putting 0.4 ns of logic between the stages makes them 7×
more frequent. The model's τ is 200 ps so that failures appear in a short run; the example cell above
has 10–20 ps.

> **Common mistake:** carrying the stage count over from the last project. A 2FF that was safe at
> 1 GHz nominal needs 3 stages at the low-voltage corner and 4 at 3 GHz.

> **Timing:** each stage adds one destination cycle of latency. **Power:** one clocked flop per stage.
> **Area:** one flop per stage.

## 4.4 What should it reset to?

A synchronizer whose reset value differs from its source's produces an event that never happened. When
destination reset is released, the stages shift in the source's value, and the output changes N cycles
later.

![ready held at 1 by the source through reset; stages reset to 0 produce a rising edge two cycles after reset release, which an edge detector reports as an event](figures/ch04_reset.svg)

> **Common mistake:** resetting the stages to 0 for a signal that resets to 1 at its source, such as
> `ready` or `dma_idle`. Logic that detects the 0 → 1 edge starts a sequence nobody requested.

A synchronizer without reset is acceptable when its reader stays in reset for at least N destination
cycles after the source value is stable. Until the chain flushes, RTL simulation shows X on its output.

> **Timing:** a reset input raises τ by about 6% (published 65 nm simulations). **Power:** negligible.
> **Area:** a reset flop is slightly larger.

## 4.5 What can the tools break?

Synthesis, place-and-route and test insertion (DFT, design for test) can each undo the RTL rules:

| Step | What goes wrong | What prevents it |
|---|---|---|
| Synthesis | Stages merged, retimed or swapped for a larger flop, which raises τ | Library synchronizer cell, `set_dont_touch`, no retiming |
| Threshold voltage | Slow high-threshold flops chosen to save leakage, with about 1.5× the τ in 65 nm data | Low-threshold stages |
| DFT | Scan flops load the storage node, with 6–10% higher τ in 65 nm data | Exclude the stages from scan |
| Placement | Stages placed apart, or buffers inserted between them | `set_max_delay` on every stage pair |
| Timing exceptions | A wildcard false path also removes the stage-to-stage paths | Keep those paths timed for setup and hold |

The path into FF1 and the paths between stages need different constraints for static timing analysis
(STA):

![Synchronizer timing constraints: bounded crossing and tightly timed abutted stages vs a wildcard false path that lets place-and-route spread FF1 and FF2 apart](figures/ch04_constraints.svg)

```tcl
# Source flop -> FF1: bounded, not ignored. The full recipe is in chapter 9.
set_max_delay 0.5 -from [get_cells dma_idle_q_reg] \
    -to [get_cells {u_cdc_dma_idle/g_stage[0].u_ff/q_reg}] -ignore_clock_latency

# Every adjacent pair g_stage[k] -> g_stage[k+1], up to the deepest synchronizer in the design
set MAX_STAGES 6
for {set k 0} {$k < $MAX_STAGES - 1} {incr k} {
  set from [get_cells -quiet "u_cdc_*/g_stage\[$k\].u_ff/q_reg"]
  set to   [get_cells -quiet "u_cdc_*/g_stage\[[expr {$k + 1}]\].u_ff/q_reg"]
  if {[sizeof_collection $to] > 0} { set_max_delay 0.4 -from $from -to $to }
}
set_dont_touch [get_cells u_cdc_*]
```

The 0.4 ns limit is for the 1 GHz rows with N = 2 and 3. Each stage must provide 541 ps of settling, so
1,000 − 541 − 30 ps of clock uncertainty leaves 429 ps for clock-to-Q, wire and setup. Derive it again
for other clocks and corners. Cell names after synthesis depend on the flow.

> **Common mistake:** a wildcard such as `set_false_path -to [get_cells *sync*]`. It also removes the
> stage-to-stage paths, so nothing stops place-and-route from spreading the stages.

## 4.6 Project hook: checklist

Declare `cdc_sync`, or the library cell it wraps, as the synchronizer in the CDC tool's setup. Don't
rely on the tool to infer it from flop patterns. The structural check then covers rules 1, 2 and 4 and
per-bit use on a bus. These four stay with the designer:

| Check | Where it is enforced |
|---|---|
| N from `tools/mtbf.py` at the worst corner, with the library's τ and T_W | Design review, recorded per crossing |
| `RESET_VAL` matches the source, or the no-reset case of §4.4 is justified | Code review, reset-sequence simulation |
| Every reader tolerates N or N + 1 cycles | Metastability-injection simulation |
| Every stage pair is constrained, dont-touch and out of scan | STA, synthesis and DFT reports on `u_cdc_*` |

---

## Key takeaways

- A bare synchronizer is enough for a single-bit held level whose reader tolerates one extra cycle. Pulses and buses need more.
- Launch from a flop, put nothing before FF1, let FF1 drive only FF2, and fan out after the last stage.
- Pick N from the fleet MTBF target at the worst corner. Each extra flop multiplies MTBF, and fast clocks, low voltage and low-power libraries need more of them.
- Reset the stages to the source's reset value, or a false edge follows reset.
- Constrain every stage pair, never false-path it, and use one named module so every tool can find it.
