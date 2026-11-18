# CDC references

Cite by key, for example `[Ginosar11 p5]`. Web links were checked as accessible on **2026-11-17**.
**Authority:** A = primary or authoritative · B = solid secondary · C = introductory or low authority (use as a pointer only).
**ERR** = contains errors the chapters correct (see `sources/_inventory/` locally).

## Local sources (in `sources/`, not committed)

| Key | Source | Auth. | Notes |
|---|---|---|---|
| Notes | Your handwritten CDC notes, `CDC ADVANCED_NOTES.pdf`, 31 pp | — | Deep on 1, 3, 7, 8. ERR p7, 11, 20, 25, 29, 30, 31 |
| Cummings08 | C. Cummings, *CDC Design & Verification Techniques Using SystemVerilog*, SNUG Boston 2008 | A | ERR: `set_false_path` style (p39–40), Ex 5 `wrst_n` (p34). Publisher copy is login-gated, so keep the local copy |
| Gangadharan13 | S. Gangadharan, S. Churiwala, *Constraining Designs for Synthesis and Timing Analysis*, Springer 2013 | A (SDC) | Main source for 3A. ERR PDF p94, 162, 177 |
| Taraate21 | V. Taraate, *ASIC Design and Synthesis*, Springer 2021 | C | CDC in Ch7 (PDF 114–129). ERR PDF 117, 121, 125, 128 |
| Mohammady23 | A. A. Mohammady, *Clock Domain Crossing Part 1* (slides) | B | Good flop-internals walkthrough. ERR in MTBF arithmetic p18–21 |
| SiCrafters | *VLSI Design Interview QnA*, siliconcrafters.com | C | **No-share request: paraphrase only.** CDC questions: Q3, 4, 6, 7, 10, 15, 27, 40 |
| FIFOReport | *Exploring FIFO Design In-Depth* (no author) | C | Appears AI-generated. ERR p3, 6–8 |
| Kumari25 | A. Kumari (ST), *Low-Power Architectures for CDC in SoC Design*, likely WISH 2025 — [pdf](https://designthesolution.org/wp-content/uploads/2025/09/low-power-architectures-for-clock-domain-crossing-in-soc-design_wish25_aradhana_kumari.pdf) | B | Its FIFO technique needs phase-related clocks. Reference [4] is misattributed |

## Metastability and MTBF

| Key | Source | Auth. |
|---|---|---|
| Ginosar11 | R. Ginosar, *Metastability and Synchronizers: A Tutorial*, IEEE D&T 2011 — [pdf](https://www.ee.technion.ac.il/~ran/papers/Metastability-and-Synchronizers.IEEEDToct2011.pdf) | A |
| Ginosar03 | R. Ginosar, *Fourteen Ways to Fool Your Synchronizer*, ASYNC 2003 — [pdf](https://webee.technion.ac.il/%7Eran/papers/Sync_Errors_Feb03.pdf) | A |
| BeerGinosar14 | S. Beer, R. Ginosar, *Eleven Ways to Boost Your Synchronizer*, 2014 — [pdf](https://webee.technion.ac.il/~ran/papers/ElevenWaysToBoostYourSynchronizer-2014.pdf) | A |
| TI-SCZA004 | TI, *Metastability Performance of Clocked FIFOs* — [pdf](https://www.ti.com/lit/an/scza004a/scza004a.pdf) | A |
| TI-SDYA006 | TI, *Metastable Response in 5-V Logic Circuits* — [pdf](https://ti.com/lit/pdf/sdya006) | A |
| Chen10 | D. Chen et al. (Altera), *Modeling, Characterizing and Optimizing for Metastability in FPGAs*, FPGA 2010 — [pdf](https://www.eecg.utoronto.ca/~vaughn/papers/fpga2010_metastability.pdf) | A |
| Doulos09 | Doulos, *Asynchronous Signals and Metastability* — [pdf](https://doulos.com/media/1155/metastability-us.pdf) | B |
| Robucci | R. Robucci (UMBC), *Managing Metastability in Systems* — [html](https://eclipse.umbc.edu/robucci/cmpeRSD/Lectures/Lecture09__ManagingMetaStability/index.html) | B |

## CDC design: single-bit, multi-bit, FIFO

| Key | Source | Auth. |
|---|---|---|
| VP-CDC1 / 2 / 3 | J. Yu, Verilog Pro, *CDC Design Parts 1–3* — [1](https://www.verilogpro.com/clock-domain-crossing-part-1/) · [2](https://www.verilogpro.com/clock-domain-crossing-part-2/) · [3](https://www.verilogpro.com/clock-domain-crossing-design-part-3/) | B (free digest of Cummings08) |
| VP-AFIFO | J. Yu, *Dual-Clock Asynchronous FIFO in SystemVerilog* — [html](https://www.verilogpro.com/asynchronous-fifo-design/) | B (free stand-in for Cummings' 2002 FIFO paper, which is login-gated) |
| Zip17-CDC | D. Gisselquist, *Some Simple CDC Solutions* — [html](https://zipcpu.com/blog/2017/10/20/cdc.html) | B |
| Zip18-AFIFO | D. Gisselquist, *Crossing clock domains with an Async FIFO* (with formal proof) — [html](https://zipcpu.com/blog/2018/07/06/afifo.html) | B |
| Zip20-TFR | D. Gisselquist, *Moving values and strobes across clock domains* — [html](https://zipcpu.com/blog/2020/10/03/tfrvalue.html) | B |
| 01S-Domains | E. Billauer, 01signal, *Related and unrelated clocks* — [html](https://www.01signal.com/verilog-design/clockdomains/introduction/) | B |
| 01S-Basics | 01signal, *Metastability and CDC basics* — [html](https://www.01signal.com/verilog-design/clockdomains/crossing-basics/) | B |
| 01S-Vector | 01signal, *CDC with data* — [html](https://www.01signal.com/verilog-design/clockdomains/crossing-vector/) | B |
| LaForest | C. E. LaForest, *A Primer on CDC Theory* — [html](https://fpgacpu.ca/fpga/cdc.html) | B |
| Greaves | DJ Greaves (Cambridge), *CDC Bridge* — [html](https://www.cl.cam.ac.uk/research/srg/han/ACS-P35/obj-1.3/zhp716de701a.html) | B |
| AsicWorld-FIFO | asic-world, *Calculating FIFO Depth* — [html](https://asic-world.com/tidbits/fifo_depth.html) | B |
| UG974-HSK / -GRAY | AMD, XPM_CDC_HANDSHAKE / XPM_CDC_GRAY — [hsk](https://docs.amd.com/r/2022.1-English/ug974-vivado-ultrascale-libraries/XPM_CDC_HANDSHAKE) · [gray](https://docs.amd.com/r/2025.2-English/ug974-vivado-ultrascale-libraries/XPM_CDC_GRAY) | A |
| VLSIWeb-CDC | R. Gorla, *Clocking and Synchronisation in VLSI* — [html](https://vlsiweb.com/clocking-and-synchronization-in-vlsi/) | C |
| Maven22 | Shanthi V A, *CDC in VLSI Explained* (probable source of the Medium link, which is blocked) — [html](https://www.maven-blog-admin.maven-silicon.com/?p=2596) | C |
| Maven26-Bugs | Raghavendra H, *CDC bugs that pass simulation* — [html](https://www.maven-blog-admin.maven-silicon.com/?p=18871) | C |

## Clocking: dividers, gating, clock mux

| Key | Source | Auth. |
|---|---|---|
| Mahmud03 | R. Mahmud, *Techniques to make clock switching glitch free* — [html](https://us.design-reuse.com/articles/5827/techniques-to-make-clock-switching-glitch-free.html) | A |
| Emnett00 | F. Emnett, M. Biegel, *Power Reduction Through RTL Clock Gating*, SNUG 2000 — [pdf (mirror)](https://eng.auburn.edu/~agrawvd/COURSE/E6270_Fall07/PROJECT/LUO/snug2000.pdf) | A |
| Zip17-Timing | D. Gisselquist, *Controlling Timing within an FPGA* (enable vs divided clock) — [html](https://zipcpu.com/blog/2017/06/02/generating-timing.html) | B |

## Constraints, STA, tools, signoff

| Key | Source | Auth. |
|---|---|---|
| UG949-CG | AMD, *Defining Clock Groups and CDC Constraints* — [html](https://docs.amd.com/r/2023.2-English/ug949-vivado-design-methodology/Defining-Clock-Groups-and-CDC-Constraints) | A |
| UG903-Async | AMD, *Constraining Asynchronous Signals* — [html](https://docs.amd.com/r/2022.1-English/ug903-vivado-using-constraints/Constraining-Asynchronous-Signals) | A |
| UG903-MCP | AMD, *Multicycle Paths* — [html](https://docs.amd.com/r/2023.1-English/ug903-vivado-using-constraints/Multicycle-Paths) | A |
| UG903-Excl | AMD, *Exclusive Clock Groups* — [html](https://docs.amd.com/r/2023.2-English/ug903-vivado-using-constraints/Exclusive-Clock-Groups) | A |
| UG906-CI | AMD, *Clock Interaction Report* — [html](https://docs.amd.com/r/2023.2-English/ug906-vivado-design-analysis/Details-of-the-Clock-Interaction-Report) | A |
| UG906-CDC | AMD, *Report Clock Domain Crossings* — [html](https://docs.amd.com/r/2025.2-English/ug906-vivado-design-analysis/Report-Clock-Domain-Crossings) | A |
| Syn20-HierCDC | Synopsys, *CDC Signoff with Hierarchical CDC Flow* — [pdf](https://www.synopsys.com/content/dam/synopsys/verification/white-papers/achieving-cdc-signoff-with-hier-cdc-flow-wp.pdf) | B |
| Syn21-Chugh | R. Chugh, *What is CDC?* — [html](https://www.synopsys.com/blogs/chip-design/what-is-clock-domain-crossing.html) | C |
| Syn22-PowerCDC | Ahuja, Chaurasia, *Power-Aware CDC with ST* — [html](https://www.synopsys.com/blogs/chip-design/power-aware-cdc-with-stmicroelectronics.html) | B |
| Aldec18-CDC | Gnusin, Zaychenko, *CDC in the FPGA World* — [pdf (mirror)](https://research.ssl.berkeley.edu/~teq/research/Clock%20Domain%20Crossings%20in%20the%20FPGA%20World.pdf) | B |
| Kumar24 | Kumar et al., *Pragmatic Formal Verification Methodology for CDC*, DVCon EU — [arXiv](https://arxiv.org/abs/2406.06533) | B |
| Cunningham14 | Cunningham, Sobanski (Intel), *Closed Loop CDC Verification*, DVCon EU 2014 — [pdf](https://dvcon-proceedings.org/wp-content/uploads/implementation-of-a-closed-loop-cdc-verification-methodology.pdf) | A |
| Mills15 | D. Mills, *SVA for CDC Data Paths*, DVCon 2015 — [pdf](https://dvcon-proceedings.org/wp-content/uploads/systemverilog-assertions-for-clock-domain-crossing-data-paths.pdf) | A |
| Hari12 | Hari et al. (Mentor), *CDC Jitter & Metastability Tolerance using Emulation* — [pdf](https://dvcon-proceedings.org/wp-content/uploads/verification-of-clock-domain-crossing-jitter-and-metastability-tolerance-using-emulation.pdf) | B |

## Resets and RDC

| Key | Source | Auth. |
|---|---|---|
| CMG03 | Cummings, Mills, Golson, *Async & Sync Reset Design Techniques — Part Deux*, SNUG 2003 — [pdf (mirror)](https://docenti.ing.unipi.it/~a011468/didattica/SE/Ppt/CummingsSNUG2003Boston_Resets.pdf) | A |
| Aldec18-RDC | A. Gnusin, *Resets and RDC in ASIC and FPGA designs* — [pdf (mirror)](https://research.ssl.berkeley.edu/~teq/research/Resets%20and%20Reset%20Domain%20Crossings%20in%20ASIC%20and%20FPGA%20designs.pdf) | B |
| Viswanathan18 | Viswanathan et al. (Mentor), *Specification-Driven RDC Methodology*, DVCon 2018 — [pdf](https://dvcon-proceedings.org/wp-content/uploads/a-specification-driven-methodology-for-the-design-and-verification-of-reset-domain-crossing-logic.pdf) | A |
| Mirsky17 | Y. Mirsky (Intel), *Static Strategies for RDC*, DVCon 2017 — [pdf](https://dvcon-proceedings.org/wp-content/uploads/comprehensive-and-automated-static-tool-based-strategies-for-the-detection-and-resolution-of-reset-domain-crossings.pdf) | A |
| WP272 | K. Chapman (Xilinx), *Get Smart About Reset* — [html](https://docs.amd.com/v/u/en-US/wp272) | B |
| Siemens26-RDC | Reetika, *When thousands of RDC violations aren't real* — [html](https://blogs.sw.siemens.com/verificationhorizons/2026/07/17/when-thousands-of-rdc-violations-arent-real-making-rdc-verification-smarter/) | C |
| VLSIWeb-RDC | R. Gorla, *RDC and Reset Synchronisers Explained* — [html](https://vlsiweb.com/reset-domain-crossing/) | C |

## Not accessible (2026-11-17)

- Cummings FIFO1/FIFO2 (2002) and Resets (2002) — sunburst-design.com now redirects to a login-gated library.
  Use VP-AFIFO and CMG03 in the meantime.
- Medium / Maven Silicon "Clock Domain Crossing" — HTTP 403 (Maven22 is probably the same article).
- Intel/Altera WP-01082 and the Quartus design-recommendation pages — 404 after the Altera move.
- Cadence CDC white paper (403); Siemens Questa CDC-FX (form-gated).
