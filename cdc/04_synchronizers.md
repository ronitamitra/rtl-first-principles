# 04 — Synchronizers

**Run it:** `make -C sim ch04` ([RTL](rtl/cdc_sync.sv), [testbench](tb/tb_cdc_sync.sv))

Every single-bit asynchronous crossing on a system-on-chip (SoC) lands on a synchronizer: a chain
of N flops in the destination domain with nothing between them. It is the smallest clock domain
crossing (CDC) structure, and every larger one contains it: pulse synchronizers, handshakes,
multicycle-path (MCP) transfers and asynchronous FIFOs (first-in, first-out buffers).

Its only job is to give a metastable first flop time to settle before anything else reads it. How
well it does that depends on the number of stages, a handful of RTL rules, and how synthesis,
place-and-route and test insertion (DFT, design for test) treat the flops.

## 4.1 What each stage buys

FF1 samples an asynchronous signal and sometimes goes metastable. FF2 samples FF1 one destination
period later, and a failure happens only if FF1 is still unsettled then. That has probability
e^(−t_r/τ), with t_r = T − t_cq − t_setup (chapter 2).

Each further stage gives the previous one another t_r and multiplies the mean time between failures
(MTBF) by e^(t_r/τ) again. No stage count makes failure impossible; it only makes it rare enough.

The testbench builds this with a stage model that goes metastable when D moves inside its window,
or when D is itself still unresolved, and resolves after a random time drawn from P(t_res > t) =
e^(−t/τ). It runs a 3-stage chain on a crossing that toggles every source cycle, for one million
1 GHz destination cycles:

![Measured metastable events per stage against the formula: 43,764 at FF1, 453 at FF2, 4 at FF3, 3,287 after 0.4 ns of logic](figures/ch04_measured.svg)

| Event | Measured | Formula |
|---|---|---|
| FF1 metastable (data edge inside T_W) | 43,764 | 43,807 |
| FF2 samples FF1 unresolved: a 2FF failure | 453 | 440 |
| FF3 samples FF2 unresolved: a 3FF failure | 4 | 4.6 |
| Flop after FF1 through 0.4 ns of logic | 3,287 | 3,251 |

τ is scaled to 200 ps and T_W to 40 ps so that failures appear in a 10-second run. With a real
τ of 10–20 ps no feasible simulation would show a single 2FF failure, yet a fleet still sees them
(chapter 2).

What the run checks is the mechanism: each stage divides the failure count by the same factor
e^(t_r/τ), here about 100. The last row puts 0.4 ns of logic between FF1 and the next flop: t_r
shrinks by 0.4 ns, and failures go up 7×.

The same run shows the other cost of settling. When FF1 resolves to the old value, the change
arrives one destination cycle later. A 2FF delivers a level change in 2 destination edges
(61,266 of 62,555 changes) or 3 (1,288). The zero-delay RTL build always gives exactly 2.

> **Common mistake:** designing downstream logic for a fixed 2-cycle latency because RTL simulation
> always shows 2. On silicon it is 2 or 3, which is why chapter 3's rule is to synchronize once and
> fan out.

> **Timing:** N destination cycles of latency, +1 on any event. **Power:** N flops clocked every
> destination cycle. **Area:** N flops per crossing bit.

## 4.2 How many stages

Set the stage count from the MTBF target, not from habit. Solving the chapter 2 formula for N gives:

**N = ⌈ τ · ln(MTBF_target · f_clk · f_data · T_W) / (T − t_cq − t_setup − t_wire) ⌉ + 1**

The numerator is the settling time the target demands; the denominator is what one stage provides.
Take illustrative parameters (T_W = 20 ps, t_cq + t_setup = 60 ps, f_data = 50 MHz) and a fleet of
10 million synchronizers that must not fail once in 1,000 years. Check both nominal voltage and the
lowest voltage that dynamic voltage and frequency scaling (DVFS) uses:

| Destination clock | Corner | τ | Resolution needed | One stage gives | N |
|---|---|---|---|---|---|
| 1 GHz | nominal | 10 ps | 541 ps | 940 ps | 2 |
| 1 GHz | low-voltage DVFS | 20 ps | 1,082 ps | 940 ps | 3 |
| 3 GHz | nominal | 10 ps | 552 ps | 273 ps | 4 |
| 1 GHz | low voltage, low-power process flavour (τ ×3.4) | 68 ps | 3,679 ps | 940 ps | 5 |

- **The needed resolution time barely moves.** It depends on the target through a logarithm.
  Doubling f_data or the fleet adds 0.7 τ.
- **The stage budget is what moves.** A faster destination clock shrinks it; a slower corner
  inflates τ. A 3 GHz core needs 4 stages, because 3 stages fall short of the
  1,000-year target.
- **τ follows the library, not the RTL.** Published 65 nm simulations show τ about 3.4× higher in a
  low-power process flavour than in a high-performance one, 1.8× higher at the slow-slow corner,
  and more than 3.5× higher at 15% below nominal V_DD. A synchronizer designed on one library must
  be re-checked when the design moves to another.

Compute N per crossing at the worst corner with `python3 tools/mtbf.py`, which takes the library's τ
and T_W. Libraries usually provide 2- and 3-stage synchronizer cells. A crossing whose N exceeds
the largest cell uses cells in series.

> **Common mistake:** carrying the stage count over from the last project. A 2FF that was safe at
> 1 GHz nominal needs 3 stages at the low-voltage corner and 4 at 3 GHz.

> **Timing:** each stage adds one destination cycle of latency. **Power:** one flop per stage per
> bit. **Area:** one flop per stage per bit. All three are small next to a single field failure.

## 4.3 RTL rules

Every rule keeps either the resolution time t_r or the event rate f_data from being worse than the
MTBF calculation assumed.

![Source flop, FF1 and FF2 in one synchronizer instance, fanned out to three consumers, with the five rules numbered](figures/ch04_rules.svg)

1. **Leave the source domain from a flop.** Combinational logic glitches, which raises f_data and
   lets the destination sample a value that never settled (chapter 3). Registering the result in the
   source domain costs one source cycle and one flop. Glitch-free-looking RTL isn't enough, because
   synthesis can restructure the gates.
2. **Nothing between the source flop and FF1 but wire.** No logic, and no signal from a second
   source clock (multi-clock fan-in, chapter 3). Synchronize one signal into the other's domain,
   combine them there, register the result, then cross once. This costs one more synchronizer and one
   flop.
3. **FF1 drives only FF2, through the shortest wire.** Logic, wire and extra load between the stages
   are subtracted from t_r, and t_r sits in an exponent. At τ = 20 ps, 100 ps of extra wire divides
   MTBF by e⁵ ≈ 150; in the 1 GHz low-voltage 2FF case of `tools/mtbf.py` the fleet MTBF drops from
   7 days to about an hour.
4. **Fan out only after the last stage.** One synchronizer per signal. A synchronizer per consumer
   makes the copies disagree for a cycle (divergence, chapter 3).
5. **Reset the stages to the source flop's reset value** (§4.4).

Rule 2 removes the short pulse but doesn't order events between the two source clocks. In chapter 3's
`cpu_idle & dma_idle`, the CPU must still hold `cpu_idle` low until the DMA reports busy.

Two more rules are not visible on a schematic:

- **One bit per synchronizer.** A synchronizer per bit of a bus reads values the source never held
  (chapter 3). Buses use Gray code, MCP or an asynchronous FIFO (chapters 6 and 7). That is why
  `cdc_sync` has no width parameter.
- **One module for every crossing.** Synthesis, the CDC checker and the constraint scripts all
  have to find the synchronizers. A single module, instantiated with a fixed name prefix, makes
  every one of them findable by one rule.

> **Common mistake:** writing the synchronizer inline in each module, as
> `always @(posedge clk) {s2, s1} <= {s1, d};`. It works, but the CDC checker, synthesis and
> constraint scripts can no longer find every synchronizer by one name.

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
cdc_sync #(.STAGES(3), .RESET_VAL(1'b1)) u_cdc_pll_lock (.clk(clk_cpu), .rst_n(rst_cpu_n),
                                                         .d(pll_lock_q), .q(pll_lock_cpu));
```

Each stage is a separate module, `cdc_sync_ff`, and that is deliberate. The file list chooses what
it is: the plain flop in [`cdc/rtl/cdc_sync_ff.sv`](rtl/cdc_sync_ff.sv) for RTL simulation and
FPGA, a wrapper around the library synchronizer cell for ASIC synthesis, or the metastability model
in [`cdc/tb/cdc_sync_ff_model.sv`](tb/cdc_sync_ff_model.sv) for the simulation above.

The RTL that instantiates `cdc_sync` never changes. `make -C sim lint` synthesizes `cdc_sync` with
Yosys and fails if it contains anything other than its two flops.

## 4.4 Reset

A synchronizer whose reset value differs from its source's produces an event that never happened.
The source flop holds its reset value through reset; the stages hold theirs. When destination reset
is released, the stages shift in the source's value, and if the two differ, the synchronized signal
changes N cycles later.

![ready held at 1 by the source through reset; stages reset to 0 produce a rising edge two cycles after reset release, which an edge detector reports as an event](figures/ch04_reset.svg)

> **Common mistake:** resetting the stages to 0 for a signal that resets to 1 in its source domain,
> such as a phase-locked loop (PLL) lock or "ready". The destination sees a 0 → 1 edge two cycles
> after reset, and logic that edge-detects it starts a sequence nobody requested. `RESET_VAL` exists
> so the stages can match the source.

Reset is not free on the synchronizer itself. The reset transistors load the flop's storage nodes;
published 65 nm simulations put the cost at about 6% higher effective τ, which is 6% off the
exponent. Libraries ship synchronizer cells with and without reset.

A no-reset synchronizer is acceptable when the logic that reads it stays in reset for at least N
destination cycles after the source value is stable, so the chain has flushed before anyone looks.
That is usually true for status signals read by software, and usually false for signals that start
hardware sequences right out of reset.

Without reset, RTL simulation also shows X on the synchronizer output until the chain flushes, and
that X must not reach a consumer that is out of reset.

> **Timing:** a reset input adds about 6% to τ (65 nm data); compensate with margin in N if the
> MTBF budget is tight. **Power:** negligible. **Area:** a reset flop is slightly larger.

## 4.5 What implementation must preserve

The RTL rules are lost if synthesis, place-and-route or DFT rebuild the synchronizer. Each tool
step has one way to break it.

| Step | What goes wrong | What prevents it |
|---|---|---|
| Synthesis | Stages merged, retimed, or replaced by a scan flop of a larger size | Map stages to the library synchronizer cell; `set_dont_touch` on the instances; exclude them from retiming |
| Cell choice | A large drive-strength flop: its bigger output stage loads the storage node and raises τ | The library synchronizer cell, or the smallest flop. In the 65 nm data, τ rose with every size step, about 27% from the smallest to the largest |
| Threshold voltage | High-threshold-voltage (high-V_T) flops chosen to save leakage | Low-V_T stages: in the 65 nm data high-V_T had about 1.5× the τ of low-V_T |
| DFT | Scan insertion turns the stages into scan flops; the scan path loads the storage node | Exclude the stages from scan chains; in the 65 nm data the scan flops had 6–10% higher effective τ |
| Placement | FF1 and FF2 placed apart, buffers inserted between them | A tight `set_max_delay` on FF1 → FF2 (below); library cells contain the stages already abutted |
| Timing exceptions | A wildcard false path through the synchronizer also removes FF1 → FF2 | FF1 → FF2 is an ordinary destination-domain path: keep it timed, both setup and hold |

The crossing path into FF1 and the path between stages need different constraints for static
timing analysis (STA):

```tcl
# Crossing path (source flop -> FF1): bounded, not ignored. The full recipe is in chapter 9.
set_max_delay 0.5 -from [get_cells pll_lock_q_reg] -to [get_cells u_cdc_pll_lock/g_stage[0].u_ff] \
    -ignore_clock_latency

# Stage-to-stage paths: same clock, so STA already times them. The tighter max delay is what
# keeps place-and-route from spreading them; derive it from the MTBF budget.
set_max_delay 0.1 -from [get_cells u_cdc_*/g_stage[0].u_ff] -to [get_cells u_cdc_*/g_stage[1].u_ff]
set_dont_touch [get_cells u_cdc_*/g_stage*]
```

Cell names after synthesis depend on the flow; the `u_cdc_` prefix and the stage names give the
scripts something stable to match.

The stage-to-stage limit comes from §4.2. The amount by which one stage's budget exceeds the needed
settling time is the most that wire between the stages may use. At 1 GHz nominal that is about
400 ps; at the low-voltage corner a 2FF has none, which is why it needed 3 stages.

> **Common mistake:** a wildcard false path such as `set_false_path -to [get_cells *sync*]`. It
> also removes the FF1 → FF2 path, so nothing stops place-and-route from spreading the stages.

> **Timing:** none on the functional path. **Power:** low-V_T stages leak more, on a handful of flops
> per crossing. **Area:** a synchronizer cell is slightly larger than two flops; test coverage loses
> the excluded flops.

## 4.6 How the CDC checker sees it

A structural CDC tool reports a crossing as synchronized only if it recognizes the structure at the
destination. It recognizes a synchronizer in one of three ways: a library cell declared as a
synchronizer, a module declared as one, or a pattern of N back-to-back flops that it infers.

The first two are explicit and survive RTL changes. Declaring `cdc_sync` (or the cell it wraps) as
the synchronizer module makes "this crossing is safe" one setup line, and any crossing that bypasses
it shows up as an unsynchronized violation.

> **Common mistake:** relying on the tool to infer synchronizers from flop patterns. The inference
> breaks the moment someone adds a reset mux or a spare flop between stages.

The checker verifies the structure. It does not check the stage count against the MTBF target, the
reset value against the source, or whether consumers tolerate the ±1 cycle. Those stay with the
designer (§4.7).

## 4.7 Project hook: synchronizer checklist

For each single-bit crossing:

| # | Check | Where it is enforced |
|---|---|---|
| 1 | Driven by a flop in the source domain, nothing in between | CDC structural check |
| 2 | Goes through the one synchronizer module, instance name `u_cdc_*` | Code review; CDC setup declares the module |
| 3 | N from `tools/mtbf.py` at the worst corner of the destination clock, with the library's τ and T_W | Design review, recorded per crossing |
| 4 | `RESET_VAL` equals the source flop's reset value, or the no-reset case of §4.4 is justified | Code review; reset-sequence simulation |
| 5 | Exactly one synchronizer per signal; consumers tolerate N or N + 1 cycles of latency | CDC divergence check; metastability-injection simulation |
| 6 | Stages mapped to the synchronizer cell, dont-touch, no scan, low V_T, stage-to-stage max delay | Synthesis and DFT reports; STA report on `u_cdc_*` |
| 7 | Not used per bit of a bus | CDC multi-bit check (chapter 6) |

`make -C sim ch04` runs both builds: the RTL build checks the 2-cycle latency, and the metastability
build checks every count in §4.1 against the formula. `make -C sim lint` checks that the module is
two flops and nothing else.

---

## Key takeaways

- A synchronizer gives FF1 one destination period to resolve; each extra stage multiplies MTBF by e^(t_r/τ). The simulation in this chapter measures that factor, stage by stage, against the formula.
- Choose N from the MTBF target at the worst corner. The needed resolution time hardly moves; the per-stage budget does, so fast clocks, low voltage and low-power process flavours need more stages.
- RTL rules protect t_r and f_data: source from a flop, nothing before FF1, FF1 drives only FF2, fan out after the last stage, one bit per synchronizer.
- Reset the stages to the source's reset value, or a false edge leaves reset. Reset costs a few percent of τ and can be dropped only when the chain flushes before anyone reads it.
- Implementation can undo all of it: use the synchronizer cell, dont-touch, no scan, low V_T, and a tight stage-to-stage max delay. Never false-path the stage-to-stage path.
- One synchronizer module, with a fixed instance prefix, lets synthesis, STA scripts and the CDC checker all find every crossing.
