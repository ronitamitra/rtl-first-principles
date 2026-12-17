`timescale 1ns/1ps
// -----------------------------------------------------------------------------
// Chapter 7: asynchronous FIFO, measured.
//
//   E1  cdc_async_fifo, depth 16, random write and read enables, 4000 words,
//       at four clock ratios. Writer and reader stall on full_w / empty_r.
//   E2  The mistake: the same FIFO with binary pointers synchronized bit by bit,
//       read once with an empty-only reader and once with a level reader.
//   Reader styles: random reads that stall on empty_r, or a DMA-style reader
//   that waits until rd_level >= 6 and then reads 6 words back to back
//   without looking at empty_r (it trusts the level).
//   E3  Throughput at full rate, 400 -> 100 MHz: depth 2 vs depth 16.
//   E4  Depth sizing: a 400 MHz writer that cannot stall sends 64-word bursts
//       every 1 us; a 100 MHz reader drains. Words that meet full_w are lost.
//
// Scoreboard: every word read must equal the next word accepted by the writer.
// Oracle: on each accepted write the true occupancy (wbin - rbin, read across
// both domains by the testbench) must be below DEPTH (no overflow); on each
// accepted read it must be above 0 (no read of an unwritten entry).
//
// Two builds (see sim/Makefile):
//   RTL   plain synchronizer flops: E2 looks correct, as in chapters 3 and 6.
//   META  chapter 4's stage model (-DMETA_MODEL): bits sampled mid-change
//         resolve on their own, and E2 reads entries that were never written.
// The build exits non-zero if a result does not match chapter 7.
// -----------------------------------------------------------------------------

// The mistake: binary pointers, one cdc_sync per bit. Same ports as cdc_async_fifo.
module fifo_bin_ptr #(parameter int W = 32, parameter int AW = 4) (
  input  wire clk_w, rst_w_n, wr_en, input wire [W-1:0] wr_data, output reg full_w, output wire [AW:0] wr_level,
  input  wire clk_r, rst_r_n, rd_en, output wire [W-1:0] rd_data, output reg empty_r, output wire [AW:0] rd_level);
  reg  [W-1:0] mem [0:(1<<AW)-1];
  reg  [AW:0]  wbin, rbin;
  wire [AW:0]  rbin_w, wbin_r;
  wire         wr_ok = wr_en && !full_w, rd_ok = rd_en && !empty_r;
  wire [AW:0]  wbin_nx = wbin + wr_ok, rbin_nx = rbin + rd_ok;
  always @(posedge clk_w) if (wr_ok) mem[wbin[AW-1:0]] <= wr_data;
  always @(posedge clk_w or negedge rst_w_n)
    if (!rst_w_n) begin wbin <= '0; full_w <= 1'b0; end
    else begin
      wbin   <= wbin_nx;
      full_w <= wbin_nx[AW-1:0] == rbin_w[AW-1:0] && wbin_nx[AW] != rbin_w[AW];
    end
  assign rd_data  = mem[rbin[AW-1:0]];
  assign wr_level = wbin - rbin_w;
  assign rd_level = wbin_r - rbin;
  always @(posedge clk_r or negedge rst_r_n)
    if (!rst_r_n) begin rbin <= '0; empty_r <= 1'b1; end
    else begin rbin <= rbin_nx; empty_r <= rbin_nx == wbin_r; end
  genvar i;
  for (i = 0; i <= AW; i = i + 1) begin : g_ptr
    cdc_sync u_cdc_wgray (.clk(clk_r), .rst_n(rst_r_n), .d(wbin[i]), .q(wbin_r[i]));
    cdc_sync u_cdc_rgray (.clk(clk_w), .rst_n(rst_w_n), .d(rbin[i]), .q(rbin_w[i]));
  end
endmodule

// One FIFO under test with its writer, reader, scoreboard and oracle.
module fifo_lane #(
  parameter integer AW = 4, BAD = 0, BURSTY = 0, WR_PCT = 100, RD_PCT = 100,
  parameter integer RD_BURST = 0,                    // 0: stall on empty_r; >0: burst on rd_level
  parameter integer N = 4000,                        // words to send (stream mode)
  parameter integer BURST = 64, PERIOD = 400, NBURST = 40,   // burst mode, in write cycles
  parameter integer SEED = 1
) (input wire clk_w, input wire clk_r, input wire rst_n, input wire go);
  localparam integer DEPTH = 1 << AW, NMAX = 4096;
  reg [31:0] src [0:NMAX-1];
  integer k, ws = SEED * 7 + 1, rs = SEED * 13 + 5, ds = SEED;
  initial for (k = 0; k < NMAX; k = k + 1) src[k] = $random(ds);

  integer acc = 0, rcvd = 0, wrong = 0, under = 0, over = 0, dropped = 0;
  integer w_refused = 0, r_refused = 0, cyc = 0, peak = 0, peak_w = 0;
  real    t_w0 = -1.0, t_r0 = -1.0, t_r1 = 0.0;
  reg        wr_en = 1'b0, rd_en = 1'b0;
  reg [31:0] wr_data = '0;
  wire       full_w, empty_r;
  wire [31:0] rd_data;
  wire [AW:0] wr_level, rd_level;

  generate
    if (BAD) begin : g_dut
      fifo_bin_ptr #(.W(32), .AW(AW)) u_dut (.clk_w(clk_w), .rst_w_n(rst_n), .wr_en(wr_en), .wr_data(wr_data),
        .full_w(full_w), .wr_level(wr_level), .clk_r(clk_r), .rst_r_n(rst_n), .rd_en(rd_en), .rd_data(rd_data),
        .empty_r(empty_r), .rd_level(rd_level));
    end else begin : g_dut
      cdc_async_fifo #(.W(32), .AW(AW)) u_dut (.clk_w(clk_w), .rst_w_n(rst_n), .wr_en(wr_en), .wr_data(wr_data),
        .full_w(full_w), .wr_level(wr_level), .clk_r(clk_r), .rst_r_n(rst_n), .rd_en(rd_en), .rd_data(rd_data),
        .empty_r(empty_r), .rd_level(rd_level));
    end
  endgenerate

  // true occupancy, read across both domains (testbench only)
  function automatic integer occ(input [AW:0] w, input [AW:0] r);
    reg [AW:0] d;
    d = w - r;
    return d;
  endfunction
  function automatic [AW:0] g2b(input [AW:0] g);
    integer j;
    for (j = 0; j <= AW; j = j + 1) g2b[j] = ^(g >> j);
  endfunction

  // ---------------- writer
  reg take;
  always @(posedge clk_w) if (go) begin
    take = wr_en && !full_w;
    if (take) begin
      if (occ(g_dut.u_dut.wbin, g_dut.u_dut.rbin) >= DEPTH) over = over + 1;
      if (t_w0 < 0) t_w0 = $realtime;
      acc = acc + 1;
    end else if (wr_en) begin
      w_refused = w_refused + 1;
      if (BURSTY) dropped = dropped + 1;       // this writer cannot wait: the word is lost
    end
    if (BURSTY) begin
      wr_en <= (cyc % PERIOD) < BURST && (cyc / PERIOD) < NBURST;
      cyc = cyc + 1;
    end else
      wr_en <= acc < N && (($random(ws) & 32'h7fff_ffff) % 100) < WR_PCT;
    wr_data <= src[acc % NMAX];
  end

  // ---------------- reader
  integer burst_left = 0;
  reg     rtake;
  always @(posedge clk_r) if (go) begin
    rtake = RD_BURST ? rd_en : rd_en && !empty_r;   // a level reader does not look at empty_r
    if (rtake) begin
      if (occ(g_dut.u_dut.wbin, g_dut.u_dut.rbin) == 0) under = under + 1;
      if (rd_data !== src[rcvd % NMAX]) wrong = wrong + 1;
      if (t_r0 < 0) t_r0 = $realtime;
      t_r1 = $realtime;
      rcvd = rcvd + 1;
    end else if (rd_en && rcvd < N)
      r_refused = r_refused + 1;
    if (RD_BURST == 0)
      rd_en <= (($random(rs) & 32'h7fff_ffff) % 100) < RD_PCT;
    else begin
      if (rd_en) burst_left = burst_left - 1;
      else if (rd_level >= RD_BURST) burst_left = RD_BURST;  // decide only while rbin is still
      rd_en <= burst_left > 0;
    end
  end

  // ---------------- peak occupancy: true, and as the writer sees it
  generate
    if (!BAD) begin : g_peak
      integer o;
      always @(posedge clk_w) if (go) begin
        o = occ(g_dut.u_dut.wbin, g_dut.u_dut.rbin);
        if (o > peak) peak = o;
        o = occ(g_dut.u_dut.wbin, g2b(g_dut.u_dut.rgray_w));
        if (o > peak_w) peak_w = o;
      end
    end
  endgenerate

`ifdef META_MODEL
  genvar i;
  for (i = 0; i <= AW; i = i + 1) begin : g_seed
    initial begin
      g_dut.u_dut.g_ptr[i].u_cdc_wgray.g_stage[0].u_ff.seed = SEED * 100 + 4 * i;
      g_dut.u_dut.g_ptr[i].u_cdc_wgray.g_stage[1].u_ff.seed = SEED * 100 + 4 * i + 1;
      g_dut.u_dut.g_ptr[i].u_cdc_rgray.g_stage[0].u_ff.seed = SEED * 100 + 4 * i + 2;
      g_dut.u_dut.g_ptr[i].u_cdc_rgray.g_stage[1].u_ff.seed = SEED * 100 + 4 * i + 3;
    end
  end
`endif
endmodule

module tb_cdc_async_fifo;
  localparam real    T_DMA = 2.500;     // 400 MHz
  localparam real    T_CPU = 9.973;     // ~100 MHz, unrelated source
  localparam real    T_REF = 10.000;    // 100 MHz from another crystal: drifts against T_CPU
  localparam real    T_LOW = 19.946;    // the CPU clock after a DVFS step to ~50 MHz
  localparam integer N     = 4000;

  reg clk_dma = 1'b0, clk_cpu = 1'b0, clk_ref = 1'b0, clk_low = 1'b0;
  initial begin #0.7; forever #(T_DMA/2) clk_dma = ~clk_dma; end
  initial begin #3.1; forever #(T_CPU/2) clk_cpu = ~clk_cpu; end
  initial begin #1.3; forever #(T_REF/2) clk_ref = ~clk_ref; end
  initial begin #5.3; forever #(T_LOW/2) clk_low = ~clk_low; end

  reg rst_n = 1'b1, go = 1'b0;
  initial begin #0.05 rst_n = 1'b0; #50 rst_n = 1'b1; #100 go = 1'b1; end

  // E1: depth 16, random enables, any ratio
  fifo_lane #(.AW(4), .WR_PCT(30), .RD_PCT(90), .SEED(1)) u_e1_dn  (.clk_w(clk_dma), .clk_r(clk_cpu), .rst_n(rst_n), .go(go));
  fifo_lane #(.AW(4), .WR_PCT(90), .RD_PCT(30), .SEED(2)) u_e1_up  (.clk_w(clk_cpu), .clk_r(clk_dma), .rst_n(rst_n), .go(go));
  fifo_lane #(.AW(4), .WR_PCT(100), .RD_PCT(100), .SEED(3)) u_e1_eq (.clk_w(clk_ref), .clk_r(clk_cpu), .rst_n(rst_n), .go(go));
  fifo_lane #(.AW(4), .WR_PCT(50), .RD_PCT(100), .SEED(4)) u_e1_lo  (.clk_w(clk_dma), .clk_r(clk_low), .rst_n(rst_n), .go(go));
  fifo_lane #(.AW(4), .WR_PCT(90), .RD_BURST(6), .N(19998), .SEED(11)) u_e1_lv (.clk_w(clk_cpu), .clk_r(clk_dma), .rst_n(rst_n), .go(go));
  // E2: binary pointers, bit by bit
  fifo_lane #(.AW(4), .BAD(1), .WR_PCT(90), .RD_PCT(90), .N(20000), .SEED(5)) u_e2 (.clk_w(clk_cpu), .clk_r(clk_dma), .rst_n(rst_n), .go(go));
  fifo_lane #(.AW(4), .BAD(1), .WR_PCT(90), .RD_BURST(6), .N(19998), .SEED(12)) u_e2_lv (.clk_w(clk_cpu), .clk_r(clk_dma), .rst_n(rst_n), .go(go));
  // E3: full-rate throughput
  fifo_lane #(.AW(1), .SEED(6)) u_e3_d2  (.clk_w(clk_dma), .clk_r(clk_cpu), .rst_n(rst_n), .go(go));
  fifo_lane #(.AW(4), .SEED(7)) u_e3_d16 (.clk_w(clk_dma), .clk_r(clk_cpu), .rst_n(rst_n), .go(go));
  // E4: bursts from a writer that cannot stall
  fifo_lane #(.AW(5), .BURSTY(1), .SEED(8))  u_e4_32  (.clk_w(clk_dma), .clk_r(clk_cpu), .rst_n(rst_n), .go(go));
  fifo_lane #(.AW(6), .BURSTY(1), .SEED(9))  u_e4_64  (.clk_w(clk_dma), .clk_r(clk_cpu), .rst_n(rst_n), .go(go));
  fifo_lane #(.AW(6), .BURSTY(1), .SEED(10)) u_e4_lo  (.clk_w(clk_dma), .clk_r(clk_low), .rst_n(rst_n), .go(go));

  // ---------------------------------------------------------------------------
  integer errors = 0;
  task check(input [8*52-1:0] what, input integer ok);
    if (!ok) begin errors = errors + 1; $display("  MISMATCH: %0s", what); end
  endtask
  task row(input [8*40-1:0] what, input integer r, input integer w, input integer ov, input integer un,
           input integer wf, input integer re);
    $display("  %-40s %6d %6d %5d %6d %7d %7d", what, r, w, ov, un, wf, re);
  endtask
  task trow(input [8*40-1:0] what, input integer r, input integer w, input real t0, input real t1, input real tw, input real td);
    $display("  %-40s %6d %6d %8.1f %10.1f", what, r, w, (t1 - t0) / (r - 1), (t0 - tw) / td);
  endtask
  task brow(input [8*40-1:0] what, input integer a, input integer d, input integer w, input integer p, input integer pw);
    $display("  %-40s %6d %7d %6d %6d %8d", what, a + d, d, w, p, pw);
  endtask

  initial begin : run
    #300000;
`ifdef META_MODEL
    $display("\n=== Chapter 7 asynchronous FIFO: META build (chapter 4 stage model) ===");
`else
    $display("\n=== Chapter 7 asynchronous FIFO: RTL build (plain flops) ===");
`endif
    $display("  %-40s %6s %6s %5s %6s %7s %7s", "E1 Gray pointers, depth 16", "rcvd", "wrong",
             "over", "under", "full", "empty");
    row("DMA 400 -> CPU 100 MHz (w 30%, r 90%)",  u_e1_dn.rcvd, u_e1_dn.wrong, u_e1_dn.over, u_e1_dn.under, u_e1_dn.w_refused, u_e1_dn.r_refused);
    row("CPU 100 -> DMA 400 MHz (w 90%, r 30%)",  u_e1_up.rcvd, u_e1_up.wrong, u_e1_up.over, u_e1_up.under, u_e1_up.w_refused, u_e1_up.r_refused);
    row("REF 100.0 -> CPU 100.3 MHz (every cycle)", u_e1_eq.rcvd, u_e1_eq.wrong, u_e1_eq.over, u_e1_eq.under, u_e1_eq.w_refused, u_e1_eq.r_refused);
    row("DMA 400 -> CPU 50 MHz after DVFS",       u_e1_lo.rcvd, u_e1_lo.wrong, u_e1_lo.over, u_e1_lo.under, u_e1_lo.w_refused, u_e1_lo.r_refused);
    row("CPU 100 -> DMA 400, 6-word level reads", u_e1_lv.rcvd, u_e1_lv.wrong, u_e1_lv.over, u_e1_lv.under, u_e1_lv.w_refused, u_e1_lv.r_refused);
    $display("  %-40s", "E2 the mistake: binary pointers, CPU 100 -> DMA 400");
    row("reader stalls on empty_r, 20000 words", u_e2.rcvd, u_e2.wrong, u_e2.over, u_e2.under, u_e2.w_refused, u_e2.r_refused);
    row("6-word level reads, 20000 words",             u_e2_lv.rcvd, u_e2_lv.wrong, u_e2_lv.over, u_e2_lv.under, u_e2_lv.w_refused, u_e2_lv.r_refused);
    $display("  %-40s %6s %6s %8s %10s", "E3 full rate, DMA 400 -> CPU 100 MHz", "rcvd", "wrong", "ns/word", "1st (cyc)");
    trow("depth 2",  u_e3_d2.rcvd,  u_e3_d2.wrong,  u_e3_d2.t_r0,  u_e3_d2.t_r1,  u_e3_d2.t_w0,  T_CPU);
    trow("depth 16", u_e3_d16.rcvd, u_e3_d16.wrong, u_e3_d16.t_r0, u_e3_d16.t_r1, u_e3_d16.t_w0, T_CPU);
    $display("  %-40s %6s %7s %6s %6s %8s", "E4 64-word bursts every 1 us, no stall", "sent", "dropped", "wrong",
             "peak", "peak(w)");
    brow("depth 32, CPU 100 MHz", u_e4_32.acc, u_e4_32.dropped, u_e4_32.wrong, u_e4_32.peak, u_e4_32.peak_w);
    brow("depth 64, CPU 100 MHz", u_e4_64.acc, u_e4_64.dropped, u_e4_64.wrong, u_e4_64.peak, u_e4_64.peak_w);
    brow("depth 64, CPU  50 MHz", u_e4_lo.acc, u_e4_lo.dropped, u_e4_lo.wrong, u_e4_lo.peak, u_e4_lo.peak_w);

    check("E1 every word arrives intact at every ratio",
          u_e1_dn.rcvd == N && u_e1_up.rcvd == N && u_e1_eq.rcvd == N && u_e1_lo.rcvd == N &&
          u_e1_dn.wrong + u_e1_up.wrong + u_e1_eq.wrong + u_e1_lo.wrong == 0);
    check("E1 level reader gets every word intact",
          u_e1_lv.rcvd == 19998 && u_e1_lv.wrong == 0 && u_e1_lv.under == 0);
    check("E1 no overflow, no underflow",
          u_e1_dn.over + u_e1_up.over + u_e1_eq.over + u_e1_lo.over +
          u_e1_dn.under + u_e1_up.under + u_e1_eq.under + u_e1_lo.under == 0);
    check("E1 full and empty both exercised", u_e1_dn.w_refused > 100 && u_e1_up.r_refused > 100);
`ifdef META_MODEL
    check("E2 empty-only reader masks the wrong samples", u_e2.rcvd == 20000 && u_e2.wrong == 0 && u_e2.under == 0);
    check("E2 level reader reads unwritten entries", u_e2_lv.under > 0 && u_e2_lv.wrong > 0);
`else
    check("E2 plain RTL hides the binary-pointer bug", u_e2.rcvd == 20000 && u_e2.wrong == 0 && u_e2.under == 0 &&
          u_e2_lv.rcvd == 19998 && u_e2_lv.wrong == 0 && u_e2_lv.under == 0);
`endif
    check("E3 both depths deliver intact", u_e3_d2.wrong == 0 && u_e3_d16.wrong == 0 && u_e3_d2.rcvd == N);
    check("E3 depth 2 is slower than depth 16",
          (u_e3_d2.t_r1 - u_e3_d2.t_r0) / (u_e3_d2.rcvd - 1) > 1.5 * (u_e3_d16.t_r1 - u_e3_d16.t_r0) / (u_e3_d16.rcvd - 1));
    check("E4 depth 32 drops words",       u_e4_32.dropped > 0 && u_e4_32.wrong == 0);
    check("E4 depth 64 drops none",        u_e4_64.dropped == 0 && u_e4_64.wrong == 0 && u_e4_64.peak_w <= 64);
    check("E4 slower reader drops words",  u_e4_lo.dropped > 0 && u_e4_lo.wrong == 0);
    if (errors == 0) $display("  CHECK PASS: results match chapter 7\n");
    else begin $display("  CHECK FAIL: %0d mismatches\n", errors); $fatal(1); end
    $finish;
  end
endmodule
