# Clock Domain Crossing (CDC)

> **Outline status:** locked 2026-11-17. Chapters not yet written.
> Source keys → [`references/cdc.md`](../references/cdc.md). Page refs are PDF page indices.

## The thesis

A flop is reliable only when its input is outside a small timing window around the clock edge.
Within a clock domain, STA guarantees that. Between unrelated clocks there is no fixed phase,
so **no timing closure can guarantee it**. CDC design accepts that the capture flop *will*
sometimes go metastable, then:

1. **gives it time to resolve** (synchronizers, MTBF),
2. **lets at most one bit be in doubt, or holds data stable while it is sampled** (Gray, MCP, handshake, FIFO),
3. **tells STA and the CDC checker exactly what was done** (constraints, waivers, signoff).

## Legend

- **●** = source coverage is good. **◐** = thin. **★** = no source covers it well, so we write it from first principles.
- **⚠** = a source gets this wrong, and the chapter corrects it.

## Outline

### 1 · Why a chip has multiple clock sources  → [`01_clock_sources.md`](01_clock_sources.md) · **done (v1)**
| § | Section |
|---|---|
| 1.1 | Single-clock baseline: launch/capture, the setup/hold window, metastability (effect only) |
| 1.2 | Phase relationship: the CDC test (constant / repeating / drifting offset) |
| 1.3 | Power budgets: clock enable, ICG, divider (synchronous); the always-on clock (asynchronous) |
| 1.4 | External I/O protocols: source-synchronous pixel clock, CDR recovered clock |
| 1.5 | Independent DVFS islands: why a shared reference crystal doesn't make PLL outputs synchronous |
| 1.6 | Die-wide CTS skew: GALS tiles |
| 1.7 | Muxed clocks: PLL bypass, scan, DVFS fallback (exclusive, not a crossing) |
| 1.8 | Classifying a clock pair: 4-question checklist → SDC (`generated`, `-asynchronous`, `-logically_exclusive`) |
| 1.9 | SoC clock map |

Moved out of chapter 1: the IP-vs-SoC ownership of synchronizers goes to ch 10 (hierarchical CDC signoff).
Mesochronous, plesiochronous and the beat frequency go to ch 2. Enable/ICG/divider cost goes to ch 3.

### 2 · Synchronous vs asynchronous clocks  → `02_clock_relationships.md`
| § | Section | Sources |
|---|---|---|
| 2.1 | Synchronous means a known, fixed phase, **not** the same frequency | ● Gangadharan13 PDF 82, 95–99 · ⚠ Notes p7 |
| 2.2 | Ratioed / divided clocks (still synchronous; worst edge pair) | ● Gangadharan13 PDF 95–99 |
| 2.3 | Mesochronous and plesiochronous | ★ (no hits in either book) · ⚠ SiCrafters Q6 |
| 2.4 | Asynchronous; the 99/100 MHz beat-frequency case | ◐ 01S-Domains, Mohammady23 p11–12 ★ |
| 2.5 | Quasi-static signals (config registers) | ★ |
| 2.6 | Consequence table: relationship → can STA close it? → what structure is needed | ★ (01S-Domains) |

### 3 · Frequency dividers vs clock enables (IP vs SoC)  → `03_divider_vs_enable.md`
| § | Section | Sources |
|---|---|---|
| 3.1 | A divider creates a new clock: `create_generated_clock`, a new clock tree, master-to-divided skew, hold violations | ● Notes p5 · Gangadharan13 PDF 82–94 |
| 3.2 | A clock enable stays on one clock; MCP constraint (setup N / hold N−1) | ● Notes p4–6 · UG903-MCP · ⚠ Notes p5 (hold MCP missing) |
| 3.3 | Data-path enable (recirculating mux) vs ICG clock gating: they are not the same | ● Taraate21 PDF 134–135 · Emnett00 · ⚠ Notes p4–6, SiCrafters Q11 |
| 3.4 | Decision table (timing closure, power, DFT, SDC; <10k vs >10k flops) | ● Notes p6 |
| 3.5 | Glitch-free clock mux | ● Mahmud03 · UG903-Excl · ◐ SiCrafters Q19 |

### 3A · The flop timing window and how STA treats clock pairs  → `03a_timing_window_sta.md`
| § | Section | Sources |
|---|---|---|
| 3A.1 | Setup/hold as a sampling window; the metastability window T0 ≠ setup+hold | ◐ Taraate21 PDF 92–93 · Gangadharan13 PDF 56–60 · ⚠ Mohammady23 p18 |
| 3A.2 | STA times **every** launch/capture pair by default; for unrelated frequencies it picks the worst edge pair (the source of impossible violations) | ● Gangadharan13 PDF 95–99 · UG906-CI |
| 3A.3 | Interclock uncertainty, jitter, skew | ● Gangadharan13 PDF 107–110 |
| 3A.4 | `set_clock_groups -asynchronous / -logically_exclusive / -physically_exclusive` | ● Gangadharan13 PDF 99–104 · UG903-Excl |
| 3A.5 | `set_false_path` vs `set_max_delay -datapath_only` vs `set_bus_skew`, and precedence | ● UG949-CG · UG903-Async · 01S-Vector · ⚠ Cummings08 p39–40, Taraate21 PDF 121, Gangadharan13 PDF 177 |

### 4 · What CDC is, why simulation misses it, how it's caught  → `04_cdc_overview.md`
| § | Section | Sources |
|---|---|---|
| 4.1 | Failure types: corruption, loss, duplication, incoherence, reconvergence | ● Mohammady23 p13 · ⚠ ("chip burning") |
| 4.2 | Why zero-delay RTL simulation can never show metastability | ★ · Hari12 · Maven26-Bugs |
| 4.3 | How it's caught: structural CDC, assertions, formal, injection, gate-level simulation (overview; details in 10) | ◐ Cummings08 p36, 41–47 · Syn21-Chugh |

### 5 · Metastability and MTBF  → `05_metastability_mtbf.md`
| § | Section | Sources |
|---|---|---|
| 5.1 | Transistor-level mechanism (cross-coupled inverters, balance point) | ● Mohammady23 p5–9 · Notes p8–10 |
| 5.2 | MTBF = e^(t_r/τ) / (T0·f_clk·f_data): derived, not quoted | ● Ginosar11 · TI-SCZA004 · ⚠ Mohammady23 p21, Kumari25 p1 |
| 5.3 | Which knobs matter: t_r/τ is exponential, frequency only linear | ● Ginosar11 · ⚠ Cummings08 p10 |
| 5.4 | Where T0 and τ come from (library characterization) | ● Chen10 · TI-SDYA006 |
| 5.5 | Worked example with checked arithmetic; system MTBF = 1/Σ(1/MTBFᵢ) | ★ (Doulos09, Robucci) |

### 6 · Synchronizers: 2FF and 3FF  → `06_synchronizers.md`
| § | Section | Sources |
|---|---|---|
| 6.1 | 2FF: what the second flop buys (it **reduces** the probability; it doesn't guarantee) | ● Cummings08 p8–9 · ⚠ Notes p11 |
| 6.2 | When 3FF, justified by an MTBF number | ◐ Cummings08 p10 ★ |
| 6.3 | Rules: register in the source domain, no logic before the sync, synchronize once then fan out | ● Cummings08 p10–12 · Notes p11, 20 · Ginosar03 |
| 6.4 | Physical: synchronizer cells, placement, don't-touch, hold check between stages, Vt/VDD | ● BeerGinosar14 · Cummings08 p39 |
| 6.5 | Reset, scan and DFT of synchronizer flops | ● BeerGinosar14 ★ |

### 7 · Single-bit crossings  → `07_single_bit.md`
| § | Section | Sources |
|---|---|---|
| 7.1 | Level, slow→fast: the 1.5× and three-edge rule | ● Cummings08 p13 · Notes p12–17 · ⚠ Notes p20 (period, not f) |
| 7.2 | Fast→slow pulse loss (short pulse; "long but not long enough") | ● Cummings08 p14–15 |
| 7.3 | Open loop: pulse stretching plus an SVA check | ● Cummings08 p16 · VP-CDC1 |
| 7.4 | Closed loop: request/acknowledge | ● Cummings08 p17 · Notes p18–19 |
| 7.5 | Toggle / pulse synchronizer with edge detect | ● Cummings08 p25–26 · Notes p15–16 |
| 7.6 | 2-phase vs 4-phase handshake; back-to-back throughput | ◐ Zip17-CDC · Zip20-TFR · Greaves ★ |
| 7.7 | Application table: interrupt, start, status, config bit → technique | ◐ Notes p15 ★ |

### 8 · Multi-bit crossings  → `08_multi_bit.md`
| § | Section | Sources |
|---|---|---|
| 8.1 | Why a bus breaks: bit skew, **reconvergence and divergence** | ◐ Cummings08 p18 · Notes p20 ★ |
| 8.2 | Consolidation (one control; regenerate the phase-shifted second one) | ● Cummings08 p18–22 · Notes p21–22 |
| 8.3 | MCP formulation: toggle enable, feedback, ack; data stable for sync latency + 1 cycle; max-delay on the data path | ● Cummings08 p24–28 · VP-CDC2/3 · ⚠ Notes p22, 27, Taraate21 PDF 117 |
| 8.4 | Mux-recirculation synchronizer | ● Notes p26–27 · SiCrafters Q3 |
| 8.5 | Gray code: only for ±1-step values | ● Cummings08 p29–34 · UG974-GRAY · ⚠ Taraate21 PDF 128, Notes p25 |
| 8.6 | 1-deep / 2-register FIFO | ● Cummings08 p35, 55–56 · VP-CDC3 |
| 8.7 | Decision table: technique vs latency, throughput, area, power | ★ |

### 9 · Async FIFO  → `09_async_fifo.md`
| § | Section | Sources |
|---|---|---|
| 9.1 | Architecture; pointers are log₂N+1 bits | ● VP-AFIFO · Zip18-AFIFO · ⚠ Notes p29 |
| 9.2 | Register the Gray pointer **before** the synchronizer | ● VP-AFIFO · Cummings08 p32 · ⚠ FIFOReport p7–8 |
| 9.3 | Full/empty in the Gray domain (full inverts the two MSBs); pessimism and why it's safe | ● VP-AFIFO · ⚠ FIFOReport p3, 6 |
| 9.4 | Non-power-of-2 depth | ◐ ⚠ FIFOReport p7 ★ |
| 9.5 | Parameterized RTL plus a self-checking testbench (any clock ratio) | ★ (we write) · ⚠ Notes p30 |
| 9.6 | **Depth calculation**: burst, idle cycles, synchronizer latency | ◐ AsicWorld-FIFO · ⚠ Taraate21 PDF 127–128 ★ |
| 9.7 | Gray-bus constraints (max-delay plus skew) | ● 01S-Vector · UG949-CG |

### 10 · CDC constraints, tools, signoff  → `10_constraints_signoff.md`
| § | Section | Sources |
|---|---|---|
| 10.1 | Constraint recipes per structure (2FF, MCP, Gray, FIFO, reset) | ● UG949-CG · UG903-Async · Gangadharan13 PDF 233–237 · ⚠ Cummings08 p39–40 |
| 10.2 | Tool flow: clock/reset spec → structural → functional/protocol → waivers | ◐ UG906-CDC · Syn20-HierCDC ★ |
| 10.3 | Metastability injection and random-delay simulation; formal | ● Cummings08 p46–47 · Cunningham14 · Kumar24 · Mills15 |
| 10.4 | Gate-level X at first-stage synchronizers | ● Cummings08 p41–45 |
| 10.5 | Signoff checklist and criteria | ★ |

### 11 · Reset domain crossing  → `11_rdc.md`
| § | Section | Sources |
|---|---|---|
| 11.1 | Reset synchronizer: async assert, sync deassert | ● CMG03 · Kumari25 p3 · ⚠ SiCrafters Q40 |
| 11.2 | Recovery/removal, minimum pulse width, timing the deassertion | ● CMG03 · Gangadharan13 PDF 54–55, 159 · ⚠ Gangadharan13 PDF 162 |
| 11.3 | RDC: an async reset in one domain corrupting another (even on the same clock) | ● Mirsky17 · Aldec18-RDC |
| 11.4 | Reset sequencing across domains; RDC verification flow | ● Viswanathan18 · Siemens26-RDC · WP272 |

### 12 · Low-power CDC  → `12_low_power_cdc.md`
| § | Section | Sources |
|---|---|---|
| 12.1 | Power-domain crossings: isolation, level shifters, UPF-induced crossings | ◐ Syn22-PowerCDC ★ |
| 12.2 | Clock-gated synchronizers, and why gating the destination is itself a crossing | ◐ Kumari25 p2–3 (critique) ★ |
| 12.3 | Phase-aligned "FIFOs" for related clocks only | ◐ Kumari25 p2 (critique) |
| 12.4 | Synchronizer power: flop count vs MTBF vs leakage | ◐ BeerGinosar14 ★ |

## Code (planned, written per chapter)

`rtl/` + `tb/`: sync_2ff/3ff · toggle/pulse sync · req/ack handshake · MCP (feedback, ack) ·
mux-recirc sync · Gray converters/counter · async FIFO (parameterized) · reset sync · glitch-free clock mux.
Every testbench must **fail when the protection is removed**.

## Revision

One-page cheat sheet: `../revision/cdc_cheatsheet.md` · Interview drill: `interview/questions.md` (both created with the chapters).
