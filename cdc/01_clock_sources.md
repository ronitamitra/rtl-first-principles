# 01 — Why a chip has multiple clock sources

The clocking spec of a modern phone or AI system-on-chip (SoC) lists dozens of clocks, often
hundreds. Even a single IP block bought from a vendor usually arrives with three or four.

More clocks do not automatically mean clock domain crossings (CDC). A pair of clocks creates a
crossing only when the distance between their edges is not fixed. The RTL designer's first CDC job
is to read the clock spec, sort every pair into synchronous or asynchronous, mark where the
crossings fall, and describe all of it in the timing constraints.

## 1.1 Multiple clock sources: on the chip and inside one IP

A chip designer would gladly use one clock. Four pressures force more clocks onto a chip, most of
them unrelated to each other, and each one creates a specific set of crossings.

**Sleep power creates an always-on clock.** In deep sleep the chip stops its phase-locked loops
(PLLs), the circuits that multiply a crystal up to GHz clocks, and often the main crystal too. The
wake-up logic keeps running in an always-on (AON) domain on its own 32.768 kHz crystal.
*Crossings:* wake requests, PLL lock and the time value, between AON and the main clocks.

**External interfaces bring clocks set off-chip.** A camera sends pixels with a pixel clock made
from its own crystal, so the capture flops must run on that clock. PCIe, USB and Ethernet send no
clock wire at all: the physical-layer block (PHY) recovers one from the data.
*Crossings:* pixel data and received packets into the system clock.

**Independent scaling needs one PLL per cluster.** Dynamic voltage and frequency scaling (DVFS)
lowers a cluster's voltage and frequency when its workload drops. The CPU, GPU and AI accelerator
(NPU) each scale on their own PLL, so the ratio between clusters keeps changing.
*Crossings:* every bridge between a cluster and the interconnect.

**Large dies are balanced tile by tile.** Clock tree synthesis (CTS) balances a clock's buffer tree
so its edges reach every flop together. Across a 20 × 20 mm die that is expensive, so some designs
balance each tile separately and accept an unknown offset between tiles.
*Crossings:* every tile-to-tile path, even when both tiles share one PLL.

![SoC clock map: sources, PLLs, clock domains and crossings](figures/ch01_soc_map.svg)

One reference crystal feeds four PLLs, yet the only pair that static timing analysis (STA) can
time across clocks is the interconnect and its ÷4 peripheral bus. Every red link is a crossing.

**Inside one IP.** An Ethernet controller (MAC) talks to the SoC on the system bus clock, is
configured over a slower register bus, transmits on a 125 MHz clock from its own PLL, and receives
on the clock the PHY recovers from the cable:

![Ethernet MAC IP with four clocks: clk_axi and its derived clk_apb, tx_clk and rx_clk, with three crossings](figures/ch01_ip_clocks.svg)

Only `clk_axi` and `clk_apb` are related, because one is the other divided by 4. Every other pair
is asynchronous, so the IP has crossings for transmit data, receive data and receive status. The
IP's integration guide lists these relationships, and the SoC constraints must keep them.

## 1.2 Synchronous clocks: what STA checks

A flop-to-flop path launches data on one clock edge and captures it on the next. With one clock and
a balanced tree, the time between those edges is exactly one period, and STA checks that the data
arrives within it.

![Launch and capture edges with a known 10 ns budget](figures/ch01_launch_capture.svg)

**Example.** A 100 MHz clock gives a 10 ns period. Flop A's clock-to-Q delay is 0.2 ns, the logic
takes 6.5 ns (0.1 ns on its shortest path), and flop B needs 0.3 ns setup and 0.05 ns hold:

- **Setup:** data arrives at 0.2 + 6.5 = 6.7 ns, required by 10 − 0.3 = 9.7 ns. Slack 3.0 ns.
- **Hold:** new data reaches flop B at 0.2 + 0.1 = 0.3 ns, after the 0.05 ns hold time. Met.

Data that changes inside the setup/hold window drives the capture flop metastable: Q hangs between
0 and 1 for an unpredictable time, then settles to either value (chapter 2). STA's whole job is to
keep data changes out of that window.

![Three cases: data changes before, inside and after the setup/hold window](figures/ch01_setup_hold.svg)

Two different clocks can still be synchronous. 200 MHz and 300 MHz from one PLL have periods of 5.0
and 3.33 ns, and their edges line up again every 10 ns. STA checks every edge pair in that window
and times the path against the tightest gap, 5.0 − 3.33 = 1.67 ns.

That holds only if the PLL's output dividers leave reset together, so the two edges start aligned.
In practice, many teams treat such a pair as asynchronous anyway, because 1.67 ns is hard to meet.

## 1.3 Asynchronous clocks: how to identify them

The phase relation of two clocks is where one clock's edges sit relative to the other's. For
synchronous clocks it is constant (a clock and its ÷4) or repeating (200 and 300 MHz). For
asynchronous clocks it is unknown or drifting, so STA has no budget to check, and sooner or later a
data change lands inside the capture window.

| Kind | Phase relation | Example |
|---|---|---|
| Mesochronous | Same frequency, unknown offset that moves with voltage and temperature | Two NPU tiles on one PLL, each with its own clock tree |
| Plesiochronous | Nearly the same frequency, offset drifts slowly through every value | Ethernet: 125 MHz ± 100 ppm (parts per million) at each end, so up to 200 ppm apart |
| Unrelated | Different frequencies from different sources | 32.768 kHz always-on clock and 800 MHz interconnect |

To classify a pair, ask these questions in order. The first answer that matches decides:

| # | Question | If the answer is… | Class |
|---|---|---|---|
| 1 | Can both clocks run the same logic at the same time? | No (a clock mux selects one) | **Exclusive** |
| 2 | Is one derived from the other (divider, gate), or are both fixed-ratio outputs of one PLL? | No | **Asynchronous** |
| 3 | Does the ratio stay fixed at runtime? | No (independent DVFS) | **Asynchronous** |
| 4 | Does CTS balance the two clock trees against each other? | No (separate tiles) | **Asynchronous** |
| — | All checks pass | — | **Synchronous** |

Four cases change the answer, and interviewers probe all of them:

- **Dividers out of reset:** a ÷2 flop released from reset at an arbitrary time can start on either
  phase. It is synchronous only when its reset is synchronized to the source clock.
- **Clock-gate enables:** the gated clock stays synchronous, but an enable launched from another
  domain is itself a crossing and must be synchronized into the gated clock first.
- **DVFS operating points:** each voltage and frequency pair is a separate timing scenario. A path
  that meets timing at one point can fail at another.
- **Test mode:** in scan shift, one test clock often drives every domain, so the clocks become
  synchronous. Constraints are written per mode, and CDC is checked in functional mode.

> **Common mistake:** treating two 125 MHz clocks as one clock because the numbers match. If they
> come from different crystals or different PLLs, their edges drift, and every path between them
> needs a synchronizer. A shared reference crystal doesn't change that.

## 1.4 Clock scenarios and their constraints

By default, STA treats every pair of clocks as related. It times an asynchronous path against
whichever edges happen to be closest and reports violations, or passes, that mean nothing. The
constraints, written in SDC (Synopsys Design Constraints) format, must say which pairs are related:

| Scenario | Example | Clock definition | Between the two clocks |
|---|---|---|---|
| Divided clock | 200 MHz = 800 MHz ÷ 4 | `create_generated_clock -divide_by 4` | Nothing: STA times every path |
| Two PLL outputs at a fixed ratio | 200 and 300 MHz from one PLL | One `create_generated_clock` per output | Nothing: STA times the 1.67 ns gap |
| Clock mux | PLL output or crystal bypass | One generated clock per input, at the mux output | `-logically_exclusive` on those two only |
| Separately balanced tiles | Two NPU tiles on one PLL | One generated clock per tile root | `-asynchronous -allow_paths` + `set_max_delay` |
| Separate PLLs, external or recovered clocks | CPU cluster, camera, PCIe receive | `create_clock` on each source | `-asynchronous -allow_paths` + `set_max_delay` |

For the SoC map in §1.1:

```tcl
# 1. Primary clocks: PLL outputs, input pins, PHY outputs
create_clock -name clk_sys     -period 1.25  [get_pins u_pll_sys/clk_out]   ;# 800 MHz
create_clock -name clk_cpu     -period 0.50  [get_pins u_pll_cpu/clk_out]   ;# 2 GHz, top DVFS point
create_clock -name clk_gpu     -period 1.00  [get_pins u_pll_gpu/clk_out]   ;# 1 GHz
create_clock -name clk_npu     -period 1.00  [get_pins u_pll_npu/clk_out]   ;# 1 GHz
create_clock -name clk_pix     -period 6.67  [get_ports pix_clk]            ;# 150 MHz camera
create_clock -name clk_pcie_rx -period 4.00  [get_pins u_pcie_phy/rx_clk]   ;# 250 MHz
create_clock -name clk_aon     -period 30517 [get_ports clk_32k]            ;# 32.768 kHz

# 2. Derived clocks: generated, so STA keeps the relationship and the parent's tree delay
create_generated_clock -name clk_per -source [get_pins u_pll_sys/clk_out] \
    -divide_by 4 [get_pins u_div4/clk_out]
create_generated_clock -name clk_npu_t1 -source [get_pins u_pll_npu/clk_out] \
    -divide_by 1 [get_pins u_tile1_clkroot/Y]
create_generated_clock -name clk_npu_t2 -source [get_pins u_pll_npu/clk_out] \
    -divide_by 1 [get_pins u_tile2_clkroot/Y]

# 3. Asynchronous groups. -allow_paths keeps the crossings timed so step 4 can bound them
set_clock_groups -asynchronous -allow_paths \
    -group {clk_sys clk_per} -group {clk_cpu} -group {clk_gpu} \
    -group {clk_npu_t1} -group {clk_npu_t2} \
    -group {clk_pix} -group {clk_pcie_rx} -group {clk_aon}

# 4. Bound each crossing. Gray write pointer, clk_pix -> clk_sys: keep bit-to-bit skew
#    under one write-clock period (6.67 ns), so a sample sees at most one bit changing
set_max_delay 6.0 -ignore_clock_latency \
    -from [get_cells u_pix_fifo/wptr_gray_reg*] -to [get_cells u_pix_fifo/wptr_sync_ff1_reg*]
```

- **Generated, not primary:** never put `create_clock` on a divider output. It drops the parent
  tree's delay and hides the relationship from STA and the CDC tool.
- **`-allow_paths` (PrimeTime option):** without it, an asynchronous group removes every path between the groups and
  overrides `set_max_delay`. Vivado has no such option; there, crossings that need a limit stay out
  of the group and get `set_max_delay -datapath_only`.
- **`-ignore_clock_latency` (PrimeTime option):** clock tree delays between unrelated clocks mean nothing, so the
  limit covers the data path only. STA also runs hold checks on these paths, which are just as
  meaningless; chapter 9 shows how each tool handles them.
- **One clock per tile:** with a single `clk_npu`, STA times tile-to-tile paths as ordinary
  synchronous paths and never reports the unknown offset.

**Clock muxes need care.** Declaring the two *source* clocks exclusive would also remove real
crossings elsewhere, such as boot logic on the crystal clock writing into the PLL domain. Define a
generated clock per input at the mux output, and declare only those two exclusive:

![Clock mux: generated clocks at the mux output are exclusive; boot logic on clk_ref to core logic remains a real crossing; the select must be synchronized into both clocks](figures/ch01_clock_mux.svg)

```tcl
create_generated_clock -name clk_mux_pll -master_clock clk_pll \
    -source [get_pins u_pll/clk_out] -divide_by 1 [get_pins u_clkmux/Y]
create_generated_clock -name clk_mux_ref -master_clock clk_ref -add \
    -source [get_ports xtal_in] -divide_by 1 [get_pins u_clkmux/Y]
set_clock_groups -logically_exclusive -group {clk_mux_pll} -group {clk_mux_ref}
```

The switch itself is a crossing too. Changing the select while both clocks run can cut a pulse
short, so a glitch-free clock mux synchronizes the select into each input clock before it switches
(Low-power RTL series).

> **Common mistake:** declaring every crossing asynchronous and stopping there. STA then reports
> nothing on those paths, and a long route between the bits of a Gray-coded pointer goes unnoticed.

## 1.5 Project hook: from clock sources to CDC connections

Repeat this on every design, and expect it as an interview task:

1. **List every clock in the spec:** its source (crystal, PLL, pin or recovered from data), what
   sits between the source and the flops (divider, gate, mux), its frequency range and the blocks
   it drives. The maps in §1.1 are this list drawn as a picture.
2. **Classify every pair** with the questions in §1.3, and check the four special cases.
3. **Mark every crossing:** any flop-to-flop path whose launch clock is asynchronous to its capture
   clock. On the maps, these are the red links.
4. **Choose a structure for each crossing** from what it carries:

| What crosses | Example | Structure | Chapter |
|---|---|---|---|
| One control bit, held as a level | Wake request from the always-on domain to the CPU | Synchronizer (2 or 3 flops) | 4 |
| An event or pulse | "Transfer done" interrupt from 400 MHz to 100 MHz | Toggle or pulse synchronizer, handshake | 5 |
| A multi-bit value that changes rarely | Ethernet MAC configuration from `clk_apb` to `tx_clk` | Held bus with a synchronized enable | 6 |
| A counter | Time value from the always-on domain | Gray code | 6 |
| A data stream | Ethernet receive data to `clk_axi`; cluster to interconnect | Asynchronous FIFO (first-in, first-out buffer) | 7 |
| A reset release | Reset entering each clock domain | Reset synchronizer | 8 |

5. **Write the constraints** from §1.4 and check every crossing with a CDC tool (chapter 9).

---

## Key takeaways

- Chips and IPs carry many clocks because of sleep power, external interfaces, independent DVFS and large dies. Even one Ethernet MAC has four.
- Two clocks are synchronous when the distance between their edges is constant or repeating, whatever their frequencies. Dividers and PLL outputs qualify only when they start in a known phase.
- Asynchronous clocks have an unknown or drifting phase relation. Same frequency and a shared crystal do not make clocks synchronous.
- STA assumes every pair of clocks is related. The constraints must group the asynchronous ones, keep crossings timed with `-allow_paths`, and bound each one with `set_max_delay`.
- Declare clock-mux inputs exclusive only at the mux output; the mux select and clock-gate enables from other domains are crossings themselves.
- Every crossing gets a structure chosen by what it carries: a bit, an event, a value, a counter, a stream or a reset.
