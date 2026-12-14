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

**Sleep power creates an always-on clock.** To sleep, the chip stops its main crystal and its
phase-locked loops (PLLs), the circuits that multiply a crystal up to GHz clocks. The wake-up logic
keeps running in an always-on (AON) domain on its own 32.768 kHz crystal.
*Crossings:* wake requests, PLL lock and the time value, between AON and the main clocks.

**External interfaces bring clocks set off-chip.** A camera sends pixels with a pixel clock made
from its own crystal, so the capture flops must run on that clock. PCIe, USB and Ethernet send no
clock wire at all: the physical-layer block (PHY) recovers one from the data.
*Crossings:* pixel data and received packets into the system clock.

**Independent scaling needs one PLL per cluster.** Dynamic voltage and frequency scaling (DVFS)
lowers a cluster's voltage and frequency when its workload drops. The CPU, GPU and AI accelerator
(NPU) each scale on their own PLL, which relocks at a new frequency and phase on every change.
*Crossings:* every bridge between a cluster and the interconnect.

**Large dies are balanced tile by tile.** Clock tree synthesis (CTS) balances a clock's buffer tree
so its edges reach every flop together. Across a 20 × 20 mm die that is expensive, so some designs
balance each tile separately and accept an unknown offset between tiles.
*Crossings:* every tile-to-tile path, even when both tiles share one PLL.

![SoC clock map: sources, PLLs, clock domains and crossings](figures/ch01_soc_map.svg)

One reference crystal feeds four PLLs, yet the only pair that static timing analysis (STA) can
time across clocks is the interconnect and its ÷4 peripheral bus (§1.2). Every red link is a crossing.

**Inside one IP.** The same pressures act inside a single block. An Ethernet controller (MAC)
talks to the SoC on the system bus clock, is configured over a slower register bus, transmits on a
125 MHz clock from its own PLL, and receives on the clock the PHY recovers from the cable:

![Ethernet MAC IP with four clocks: clk_axi and its derived clk_apb, tx_clk and rx_clk, with three crossings](figures/ch01_ip_clocks.svg)

Only `clk_axi` and `clk_apb` are related, because one is the other divided by 4. Every other pair
is asynchronous, so the IP has crossings for transmit data, receive data and receive status. Other
IPs follow the same pattern:

- **USB controller:** a system bus clock, a 60 MHz PHY interface clock and a slow suspend clock
  that keeps running in low-power states.
- **DDR memory controller:** a controller clock and a PHY clock at a fixed 1:2 or 1:4 ratio from
  one PLL. These are related, so STA times paths between them and no crossing is needed.

The IP's integration guide lists its clocks and says which pairs are asynchronous. At block level,
each port is declared with `create_clock`. When the IP is integrated into the SoC, the SoC decides
the real relationship: `clk_apb` may become a `create_generated_clock` derived from `clk_axi`, or
land in an asynchronous group on a separate peripheral PLL. By convention, the receiving domain owns
the synchronizer, and the sending domain guarantees a registered, glitch-free launch.

## 1.2 Synchronous clocks: what STA checks

A flop-to-flop path launches data on one clock edge and captures it on the next. With one clock and
a balanced tree, the time between those edges is exactly one period, and STA checks that the data
arrives within it.

![Launch and capture edges with a known 10 ns budget](figures/ch01_launch_capture.svg)

**Example.** A 100 MHz clock gives a 10 ns period. Flop A launches at 0 ns, its clock-to-Q delay is
0.2 ns, an adder takes 6.5 ns, and flop B needs its data 0.3 ns before the edge (setup) and held
0.05 ns after it (hold):

- **Setup check:** data arrives at 0.2 + 6.5 = 6.7 ns and is required by 10 − 0.3 = 9.7 ns. Slack
  is 3.0 ns, so the path meets setup.
- **Hold check:** data launched at an edge must not reach flop B before that same edge's hold time
  ends. Through a 0.1 ns shortest path it arrives at 0.2 + 0.1 = 0.3 ns, after 0.05 ns, so the path
  meets hold.

If the adder took 9.8 ns, setup slack would be −0.3 ns and STA would flag the path. The designer
shortens the logic or adds a pipeline stage before silicon.

The capture flop samples D across a short window around the edge. Data that changes inside the
window drives the flop metastable: Q hangs between 0 and 1 for an unpredictable time, then settles
to either value (chapter 2). STA's whole job is to keep data changes out of that window.

![Three cases: data changes before, inside and after the setup/hold window](figures/ch01_setup_hold.svg)

Two different clocks can still be synchronous. A 200 MHz and a 300 MHz clock from one PLL have
periods of 5.0 and 3.33 ns, and their edges line up again every 10 ns. STA checks every pair of
edges inside those 10 ns and times the path against the tightest gap, 5.0 − 3.33 = 1.67 ns. The
budget is small, but it is known, so no synchronizer is needed.

## 1.3 Asynchronous clocks: how to identify them

The phase relation of two clocks is where one clock's edges sit relative to the other's. For
synchronous clocks it is constant (a clock and its ÷4) or repeating (200 and 300 MHz from one
PLL). For asynchronous clocks it is unknown or drifting, so there is no budget for STA to check.
Sooner or later a data change lands inside the capture window.

Asynchronous pairs come in three kinds. All three need synchronizing hardware:

| Kind | Phase relation | Example |
|---|---|---|
| Mesochronous | Same frequency, unknown offset that moves with voltage and temperature | Two NPU tiles on one PLL, each with its own clock tree |
| Plesiochronous | Nearly the same frequency, offset drifts slowly through every value | Ethernet: 125 MHz ± 100 ppm (parts per million) at each end of the link |
| Unrelated | Different frequencies from different sources, offset takes every value | 32.768 kHz always-on clock and 800 MHz interconnect |

To identify them, ask these questions about each pair, in order. The first answer that matches
decides the class:

| # | Question | If the answer is… | Class |
|---|---|---|---|
| 1 | Can both clocks run the same logic at the same time? | No (a clock mux selects one) | **Exclusive**: not a crossing |
| 2 | Is one derived from the other (divider, enable, gate), or are both fixed-ratio outputs of one PLL? | No | **Asynchronous** |
| 3 | Does the ratio stay fixed at runtime? | No (independent DVFS) | **Asynchronous** |
| 4 | Does CTS balance both clocks as one tree? | No (separate tiles) | **Asynchronous** |
| — | All checks pass | — | **Synchronous** |

> **Common mistake:** treating two 125 MHz clocks as one clock because the numbers match. If they
> come from different crystals or different PLLs, their edges drift, and every path between them
> needs a synchronizer. A shared reference crystal doesn't change that.

## 1.4 Clock scenarios and their constraints

Each class becomes a specific set of timing constraints, written in SDC (Synopsys Design
Constraints) format:

| Scenario | Example | Class | Clock definition | Between the two clocks |
|---|---|---|---|---|
| Divided clock | 200 MHz peripheral bus = 800 MHz ÷ 4 | Synchronous | `create_generated_clock -divide_by 4` | Nothing: STA times every path |
| Two PLL outputs at a fixed ratio | 200 and 300 MHz from one PLL | Synchronous | One `create_generated_clock` per output | Nothing: STA times the 1.67 ns gap |
| Clock mux | PLL output or bypass reference clock | Exclusive | Both clocks defined | `set_clock_groups -logically_exclusive` |
| Separately balanced tiles | Two NPU tiles on one PLL | Mesochronous | One generated clock per tile root | `-asynchronous -allow_paths`, plus `set_max_delay` per crossing |
| Separate PLLs | CPU cluster and interconnect | Asynchronous | `create_clock` on each PLL output | `-asynchronous -allow_paths`, plus `set_max_delay` per crossing |
| External or recovered clock | Camera pixel clock, PCIe receive clock | Asynchronous | `create_clock` on the input pin or PHY output | `-asynchronous -allow_paths`, plus `set_max_delay` per crossing |

For the SoC map in §1.1:

```tcl
# 1. Primary roots: independent oscillators, PLL outputs, input pins, PHY clocks
create_clock -name clk_sys     -period 1.25 [get_pins u_pll_sys/clk_out]   ;# 800 MHz
create_clock -name clk_cpu     -period 0.50 [get_pins u_pll_cpu/clk_out]   ;# 2.0 GHz
create_clock -name clk_pix     -period 6.67 [get_ports pix_clk]            ;# 150 MHz camera
create_clock -name clk_aon     -period 30517 [get_ports clk_32k]           ;# 32.768 kHz AON

# 2. Synchronous derived clock: keeps parent source latency and STA relationship
create_generated_clock -name clk_per -source [get_pins u_pll_sys/clk_out] \
    -divide_by 4 [get_pins u_div4/clk_out]                                 ;# 200 MHz

# 3. Mesochronous tiles: one generated clock per tile root so tile-to-tile paths show as crossings
create_generated_clock -name clk_npu_t1 -source [get_pins u_pll_npu/clk_out] \
    -divide_by 1 [get_pins u_tile1_clkroot/Y]
create_generated_clock -name clk_npu_t2 -source [get_pins u_pll_npu/clk_out] \
    -divide_by 1 [get_pins u_tile2_clkroot/Y]

# 4. Asynchronous groups: -allow_paths (PrimeTime) keeps crossings visible for set_max_delay
set_clock_groups -asynchronous -allow_paths \
    -group {clk_sys clk_per} -group {clk_cpu} -group {clk_gpu} \
    -group {clk_npu_t1} -group {clk_npu_t2} \
    -group {clk_pix} -group {clk_pcie_rx} -group {clk_aon}

# 5. Bound crossing datapath delay (e.g., Gray pointers or MCP data bus < 1 fast/slow cycle)
set_max_delay 1.25 -from [get_cells u_pix_fifo/wptr_gray_reg*] \
                   -to   [get_cells u_pix_fifo/sync_wptr_ff1_reg*]

# 6. Exclusive mux clocks: both exist upstream (crosstalk checked), never clock the same path
set_clock_groups -logically_exclusive -group {clk_ref_bypass} -group {clk_pll_sys}
```

- **Primary vs. generated (`create_clock` vs. `create_generated_clock`):** never put `create_clock`
  on a divider output. Doing so drops the parent tree's insertion delay and hides the synchronous
  relationship from STA and CDC tools.
- **Clock groups:** without `-allow_paths` (a PrimeTime option), an asynchronous group removes every
  path between the groups from STA and silently overrides `set_max_delay`. In tools without
  `-allow_paths` (such as Vivado), omit skew-sensitive pairs from the group and constrain those
  crossings directly with `set_max_delay -datapath_only`.
- **Logically vs. physically exclusive:** use `-logically_exclusive` for muxed clocks that coexist
  on separate wires upstream (so STA still checks crosstalk between them); use
  `-physically_exclusive` when two clocks share the same pin and cannot exist at once (for example,
  functional clock and scan clock on one port).
- **One clock per tile:** with a single `clk_npu`, STA treats both tiles as one balanced tree and
  times tile-to-tile paths as ordinary synchronous paths, hiding the unknown offset.
- **Skew:** between synchronous clocks, CTS balances the trees, and before CTS
  `set_clock_uncertainty` reserves margin for skew and jitter. On a crossing, clock skew no longer
  matters, but skew between the bits of a bus does. Vivado bounds it with `set_bus_skew`; ASIC flows
  use a tight `set_max_delay` on every bit. Chapter 9 sets these limits for each structure.

> **Common mistake:** declaring every crossing asynchronous and stopping there. STA then reports
> nothing on those paths, and a long route between the bits of a Gray-coded pointer goes unnoticed.

## 1.5 Project hook: from clock sources to CDC connections

Repeat this on every design, and expect it as an interview task:

1. **List every clock in the spec:** its source (crystal, PLL, pin or recovered from data),
   anything between the source and the flops (divider, gate, mux), its frequency range, and the
   blocks it drives. The maps in §1.1 are this list drawn as a picture.
2. **Classify every pair** with the questions in §1.3.
3. **Mark every crossing:** any flop-to-flop path whose launch clock is asynchronous to its capture
   clock. On the maps, these are the red links.
4. **Choose a structure for each crossing** from what it carries:

| What crosses | Example | Structure | Chapter |
|---|---|---|---|
| One control bit, held as a level | Wake request from the always-on domain to the CPU | Synchronizer (2 or 3 flops) | 4 |
| An event or pulse | "Transfer done" interrupt from 400 MHz to 100 MHz | Toggle or pulse synchronizer, handshake | 5 |
| A multi-bit value that changes rarely | Ethernet MAC configuration from `clk_apb` to `tx_clk` | Held bus with a synchronized enable, or quasi-static | 6 |
| A counter | Time value from the always-on domain | Gray code | 6 |
| A data stream | Ethernet receive data to `clk_axi`; cluster to interconnect | Asynchronous FIFO (first-in, first-out buffer) | 7 |
| A reset release | Reset entering each clock domain | Reset synchronizer | 8 |

5. **Write the constraints** from §1.4 and check every crossing with a CDC tool (chapter 9).

---

## Key takeaways

- Chips and IPs carry many clocks because of sleep power, external interfaces, independent DVFS and large dies. Even one Ethernet MAC has four.
- Two clocks are synchronous when the distance between their edges is constant or repeating, whatever their frequencies. STA checks setup and hold against the tightest edge pair.
- Asynchronous clocks have an unknown or drifting phase relation: mesochronous, plesiochronous or unrelated. Same frequency and a shared crystal do not make clocks synchronous.
- Each class becomes constraints: generated clocks for derived pairs, exclusive groups for muxes, one clock per separately balanced tile, asynchronous groups with `-allow_paths` and a delay limit per crossing.
- Every crossing gets a structure chosen by what it carries: a bit, an event, a value, a counter, a stream or a reset.
