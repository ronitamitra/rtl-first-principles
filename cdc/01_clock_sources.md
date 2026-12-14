# 01 — Why a chip has multiple clock sources

> **Status:** draft for review · **Prerequisites:** none · **Code:** none

The clocking spec of any modern mobile or AI SoC lists dozens—often hundreds—of clocks. In a
single-clock design, every flop shares one balanced tree and STA closes every register-to-register
path against a single period. Real silicon breaks that model for four reasons: power budgets,
external I/O protocols, independent DVFS islands, and die-wide CTS skew. Adding clocks does not
automatically create a CDC—only clocks without a fixed, bounded phase relationship do. The rest of
the chapter names those relationships, shows where each kind of clock comes from, and turns a
clocking spec into constraints.

## 1.1 Single-clock baseline

A register-to-register path launches on one clock edge and captures on the next. With one clock and
a balanced tree, the launch-to-capture interval is fixed at one period. STA closes the path by
proving that data arrives within it.

![Launch and capture edges with a known 10 ns budget](figures/ch01_launch_capture.svg)

The capture flop samples D across a window, not at an instant. D must be stable for the setup time
before the edge and for the hold time after it. Data that settles before the window is captured.
Data that changes after the window is captured on the next edge. Data that changes inside the window
drives the flop metastable: Q hangs between 0 and 1 for an unbounded time, then resolves to either
value (chapter 2).

![Three cases: data changes before, inside and after the setup/hold window](figures/ch01_setup_hold.svg)

STA keeps data transitions out of that window on every path. It can do so only when it knows where
the capture edge sits relative to the launch edge.

## 1.2 Phase relationship: the CDC test

Frequency sets how often edges occur. Phase sets where one clock's edges sit relative to another's.
Measure phase as the offset from each capture-clock edge (`clk_b`) back to the most recent
launch-clock edge (`clk_a`):

![Offset between clk_a and clk_b edges for derived, same-PLL and two-crystal clocks](figures/ch01_phase.svg)

- **Constant offset** (a clock and its ÷4): STA closes against one known interval.
- **Repeating set of offsets** (200 MHz and 300 MHz from one PLL): STA expands both waveforms over
  their common period (10 ns here) and checks every launch/capture edge pair inside it. The pattern
  repeats after that, so the tightest pair found is the tightest pair for good.
- **Drifting offset** (two crystals): the offset sweeps through every value, including the capture
  flop's setup/hold window. No interval exists to close against.

Clocks in the first two classes are synchronous, whatever their frequency ratio. Clocks in the third
class are asynchronous, and every path between them is a clock domain crossing (CDC). A CDC must be
handled with synchronizing hardware, not timing closure. Raising the capture frequency does not help:
more capture edges means more edges that land in the window.

## 1.3 Naming the relationship

Interviews and clocking specs use five names for a clock pair. Each name is one answer to the
phase test in §1.2, and each one decides what handles the crossing:

| Class | Concept | Example | Handled by |
|---|---|---|---|
| **Synchronous** | One source, integer ratio, constant offset | 800 MHz interconnect and its ÷4 200 MHz peripheral bus | STA |
| **Ratioed** (rational) | One PLL, rational ratio, offsets repeat | 200 and 300 MHz from one PLL: the pattern repeats every 10 ns, tightest gap 1.67 ns | STA over the common period |
| **Mesochronous** | Same frequency, unknown offset that moves slowly | Two NPU tiles on one PLL with separately balanced trees | Synchronizer or FIFO, never plain STA |
| **Plesiochronous** | Nearly the same frequency, offset drifts steadily | Ethernet: 125 MHz ± 100 ppm on each end of the link | Async FIFO or elastic buffer |
| **Asynchronous** | Unrelated frequencies, offset takes every value | 32.768 kHz always-on clock vs 800 MHz interconnect | Synchronizers, handshake or async FIFO |

The first two are synchronous for timing purposes. The last three are crossings.

**Worked example: how fast does a plesiochronous offset walk?** Take two 125 MHz crystals
(period 8 ns) that differ by 100 ppm:

- Each cycle, the offset moves by 8 ns × 100 ppm = **0.8 ps**.
- A full 8 ns walk takes 8 ns / 0.8 ps = 10,000 cycles = **80 µs**. That is the beat period; the
  beat frequency is |f₁ − f₂| = 12.5 kHz.
- With a 20 ps setup/hold window, 20 / 0.8 = **25 consecutive edges** land inside it on every pass.

![Edge offset between two 125 MHz crystals 100 ppm apart, drifting through the setup/hold window](figures/ch01_beat.svg)

Two lessons follow. The offset passes through the window 12,500 times a second, so an
unsynchronized crossing fails almost at once. And the hits arrive in bursts of about 25 consecutive
edges every 80 µs, so a short simulation can miss them entirely while the lab sees them at once.

Traps that look synchronous but are not, or look like crossings but are not:

- **Same frequency is not synchronous.** Two 125 MHz crystals drift (above). Two tiles on one PLL
  have an unknown offset (§1.7).
- **A shared reference crystal is not synchronous.** CPU and GPU PLLs can both lock to one
  38.4 MHz crystal, yet each PLL sets its own output phase and relocks on every DVFS change (§1.6).
- **A faster capture clock does not help.** More capture edges means more edges in the window.
- **Two inputs of a clock mux are not a crossing.** They never clock the same logic at once (§1.8).
- **Mesochronous tiles share a PLL but not a timing clock.** Each tile needs its own clock in the
  constraints, or STA times tile-to-tile paths as if they were synchronous (§1.9).

## 1.4 Power budgets: derived clocks, gating and the always-on clock

Dynamic power scales with switching frequency (P = αCV²f). Within a fixed-frequency subsystem, one
system PLL feeds every block at the lowest rate it needs: the interconnect at 800 MHz, the peripheral
bus at 200 MHz, low-speed peripherals at 50 MHz. Three mechanisms lower the effective rate without
leaving that PLL's phase family:

![Clock enable, ICG and divider, with waveforms](figures/ch01_enable_icg_divider.svg)

- **Clock enable (a):** a recirculating mux holds the flop's value while `en = 0`. The clock pin still
  toggles every cycle; only the data stops.
- **ICG (b):** synthesis maps enables onto integrated clock-gating cells, which stop the clock to a
  whole register bank. The latch samples `en` while `clk` is low, so the gated clock carries only full
  pulses. A bare AND gate truncates a pulse whenever `en` changes during the high phase.
- **Divider (c):** a ÷N circuit creates a generated clock with its own tree. CTS balances it against the
  source clock, and STA times paths between the two using the known ratio.

All three stay synchronous to the PLL. The Low-power RTL series compares their timing, power and DFT cost.

Sleep power requires the opposite: stop the main crystal and PLL altogether. The logic that must keep
running, the real-time clock (RTC) and the wake-up controller, moves to an always-on (AON) domain on
a separate 32.768 kHz crystal. That frequency is 2¹⁵ Hz, so a 15-bit counter overflows once per second.
A divided clock cannot serve this role because it stops with its source. The AON clock is
asynchronous to every main-domain clock. Wake requests, PLL lock and RTC values cross between the two
in both directions.

## 1.5 External I/O protocols

An interface protocol fixes the clock of the data it delivers. A camera sensor transmits pixels with a
source-synchronous pixel clock generated from its own crystal. Only `pix_clk` has a fixed phase
relationship to the pixel data, so the capture flops run on `pix_clk`. The pixels then cross into
the system domain through an asynchronous FIFO (chapter 7).

Serial links such as PCIe, USB and Ethernet carry no clock wire. The PHY recovers a clock from data
transitions (clock and data recovery, CDR). That recovered clock tracks the link partner's crystal,
so it is asynchronous to the SoC, and it can stop or jump during link training.

## 1.6 Independent DVFS islands

Dynamic voltage and frequency scaling (DVFS) lowers voltage and frequency together to track the
workload, since power falls with V²·f. Each cluster with its own workload (CPU, GPU, NPU) gets its own
PLL and supply rail, so it can scale without disturbing the rest. The PLLs may share a reference
crystal, but their outputs have no known phase relationship. Each PLL locks through its own feedback
loop, so its output phase is set at lock and is neither controlled nor balanced against the other
PLLs. Every DVFS change relocks the PLL at a new frequency and phase, so the ratio between islands
keeps changing. Every boundary between DVFS islands is therefore designed as asynchronous, typically
with asynchronous FIFOs in the interconnect bridges. Where the supply rails differ, the same
boundaries also get level shifters (Low-power RTL series).

## 1.7 Die-wide CTS skew

Balancing one GHz clock tree across a reticle-scale die (about 20 × 20 mm) is expensive. The
buffering costs power, and on-chip variation (OCV) can still leave skew larger than the timing
margin. Some designs pay for a clock mesh or a carefully matched global tree. Others balance each
tile's tree locally and accept an unknown offset between tiles. Two tiles can run at the same frequency from the same PLL, yet the
offset between their edges is unknown and drifts with voltage and temperature (mesochronous). Tile
boundaries are therefore designed as crossings. This is the globally asynchronous, locally
synchronous (GALS) pattern.

## 1.8 Muxed clocks: one source at a time

Every clocking spec also contains clock muxes, which select one source at a time for the same logic:

- **PLL bypass:** the reference clock runs the logic at boot, until the PLL locks.
- **Functional vs scan clock:** test mode replaces the functional clock with a slow scan clock.
- **DVFS fallback:** a block switches to a backup clock while its PLL relocks.

The two inputs of a mux never clock the same path at the same time. They are mutually exclusive, not
a crossing. STA analyses each selection separately, and the constraints declare the pair exclusive.
The switch itself must not produce a glitch or a short pulse on the output clock (glitch-free clock
mux, Low-power RTL series).

## 1.9 Project hook: classify every clock pair

This is the exercise to repeat on any real clocking spec, and a common interview task. Apply these
questions, in order, to every pair of clocks. The first answer that matches decides the class.

| # | Question | If the answer is… | Class |
|---|---|---|---|
| 1 | Can both clocks run the same logic at the same time? | No (a mux selects one) | **Exclusive**: not a crossing |
| 2 | Is one derived from the other (divider, enable, gate), or are both fixed-ratio outputs of one PLL? | No | **Asynchronous**: CDC |
| 3 | Does the ratio stay fixed at runtime? | No (independent DVFS) | **Asynchronous**: CDC |
| 4 | Does CTS balance both clocks as one tree? | No (separate tiles, GALS) | **Asynchronous**: CDC |
| — | All checks pass | — | **Synchronous**: STA closes it |

Each class becomes one kind of timing constraint (SDC). For the clock map in §1.10:

```tcl
# Synchronous: describe the relationship so STA times it
create_generated_clock -name clk_per -source [get_pins u_pll_sys/clk_out] \
    -divide_by 4 [get_pins u_div4/clk_out]

# Mesochronous: one clock per NPU tile root, so tile-to-tile paths are visible as crossings
create_generated_clock -name clk_npu_t1 -source [get_pins u_pll_npu/clk_out] \
    -divide_by 1 [get_pins u_tile1_clkroot/Y]
create_generated_clock -name clk_npu_t2 -source [get_pins u_pll_npu/clk_out] \
    -divide_by 1 [get_pins u_tile2_clkroot/Y]

# Asynchronous: no phase relationship. -allow_paths keeps the crossings visible to STA
set_clock_groups -asynchronous -allow_paths \
    -group {clk_sys clk_per} -group {clk_cpu} -group {clk_gpu} \
    -group {clk_npu_t1} -group {clk_npu_t2} \
    -group {clk_pix} -group {clk_pcie_rx} -group {clk_aon}

# Exclusive: the two mux inputs never clock the same path together
set_clock_groups -logically_exclusive -group {clk_ref_bypass} -group {clk_pll_sys}
```

With a single `clk_npu`, STA would treat both tiles as one balanced clock and time tile-to-tile
paths as ordinary synchronous paths, which is exactly the unknown offset it cannot see. Splitting
the tiles into two generated clocks and two groups makes those paths crossings.

Declaring a pair asynchronous does not make the crossing safe. It still needs synchronizing hardware,
and its paths still need delay limits (`set_max_delay`). Without `-allow_paths`, the clock group
removes every path between the groups from STA and overrides those limits: a 5 ns route on a crossing
goes unreported. With `-allow_paths`, STA times every crossing, so each one needs its own limit.
Vivado has no such option; there, crossings that need a limit are left out of the clock group and
constrained with `set_max_delay -datapath_only`. Chapter 9 covers the choice and the limit for
each structure.

## 1.10 The SoC clock map

![SoC clock map: sources, PLLs, clock domains and crossings](figures/ch01_soc_map.svg)

One reference crystal feeds four PLLs. The only path STA closes across clocks is the ÷4 peripheral
bus, because it is derived from the interconnect clock. Every red link is a crossing that needs
synchronizing hardware and CDC verification:

- DVFS islands ↔ interconnect (§1.6)
- NPU tile ↔ tile (§1.7)
- interface clocks → interconnect (§1.5)
- always-on ↔ peripheral bus (§1.4)

---

## Key takeaways

- The CDC test is phase, not frequency: STA closes a path only when the launch-to-capture interval is fixed or repeats.
- Five names cover every pair: synchronous and ratioed (STA closes them), mesochronous, plesiochronous and asynchronous (crossings).
- Same frequency is not synchronous, and a shared reference crystal is not synchronous. Two 125 MHz crystals 100 ppm apart hit the window in bursts every 80 µs.
- Clock enables, ICG gating and dividers lower the clock rate inside one phase family, so STA still closes those paths.
- Four forces create asynchronous clocks: sleep power (the AON clock), external I/O (pixel clocks, CDR), DVFS islands, and die-wide CTS skew (GALS).
- Classification becomes constraints: generated clocks for derived pairs, exclusive groups for muxes, one clock per mesochronous tile, and asynchronous groups with `-allow_paths` for the rest. Every asynchronous pair still needs CDC hardware.
