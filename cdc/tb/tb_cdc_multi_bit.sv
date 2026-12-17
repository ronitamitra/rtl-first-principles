`timescale 1ns/1ps
// -----------------------------------------------------------------------------
// Chapter 6: multi-bit crossings, measured.
//
//   E1  An 8-bit counter in the 400 MHz DMA domain, read by the ~100 MHz CPU.
//       (a) binary, one cdc_sync per bit (the mistake)
//       (b) cdc_gray_sync, counter steps by 1
//       (c) cdc_gray_sync, counter steps by 2 (breaks the Gray rule)
//       Every destination sample must equal the value the source held at the
//       sampling edge, or the value just before it if the bits were changing.
//       Anything else is a value the source never held at that moment.
//   E2  cdc_mcp (held bus + 2-phase req/ack): 1000 random 32-bit words,
//       100 -> 400 MHz, 400 -> 100 MHz and 400 -> 50 MHz (DVFS).
//       Also READY_ACK = 1: the receiver takes each word only when its
//       logic is ready (about 1 cycle in 4), stalling the source.
//   E4  A 2-bit command (00 idle, 01 read, 10 write, 11 flush) changing 01 <-> 10
//       every 3 CPU cycles, one cdc_sync per bit into the 400 MHz DMA. The
//       source never sends flush; count the DMA cycles that decode it.
//   E3  Held bus with no acknowledge: the source changes the word every P
//       cycles and announces it through cdc_pulse_sync. Correct only if P
//       covers the load latency at the slowest destination clock.
//
// Two builds (see sim/Makefile):
//   RTL   cdc/rtl/cdc_sync_ff.sv, plain flops: every bit changes at the same
//         instant and is sampled cleanly, so E1(a) and E1(c) look correct.
//   META  cdc/tb/cdc_sync_ff_model.sv (-DMETA_MODEL), chapter 4's stage model:
//         each bit that changes inside the sampling window resolves on its own.
// The build exits non-zero if a result does not match chapter 6.
// -----------------------------------------------------------------------------

// E1 checker: compare each destination value with what the source held when
// FF1 sampled it, LAT destination edges earlier.
module seq_check #(parameter integer W = 8, parameter integer LAT = 2)
                  (input wire clk_d, input wire en, input wire [W-1:0] launch, input wire [W-1:0] out);
  integer samples = 0, bad = 0;
  reg [W-1:0] last = '0, prev = '0;
  real t_chg = -1.0e9;
  always @(launch) begin                       // several delta updates in one step count as one change
    if ($realtime != t_chg) prev = last;
    last  = launch;
    t_chg = $realtime;
  end

  reg [W-1:0] c_new [0:LAT-1];
  reg [W-1:0] c_old [0:LAT-1];
  reg         c_amb [0:LAT-1];
  reg         c_ok  [0:LAT-1];
  integer k;
  initial for (k = 0; k < LAT; k = k + 1) c_ok[k] = 1'b0;

  always @(posedge clk_d) begin
    if (c_ok[LAT-1]) begin
      samples = samples + 1;
      if (!(out === c_new[LAT-1] || (c_amb[LAT-1] && out === c_old[LAT-1]))) bad = bad + 1;
    end
    for (k = LAT - 1; k > 0; k = k - 1) begin
      c_new[k] = c_new[k-1]; c_old[k] = c_old[k-1]; c_amb[k] = c_amb[k-1]; c_ok[k] = c_ok[k-1];
    end
    c_new[0] = last;
    c_old[0] = prev;
    c_amb[0] = ($realtime - t_chg) < 0.1;      // bits were changing inside the window
    c_ok[0]  = en;
  end
endmodule

// E1: 8-bit counter, STEP per DMA cycle, binary per-bit or Gray
module cnt_lane #(parameter integer STEP = 1, parameter bit GRAY = 1'b1)
                 (input wire clk_s, input wire clk_d, input wire rst_n, input wire go);
  reg [7:0] cnt = 8'd0;
  always @(posedge clk_s) if (rst_n) cnt <= cnt + STEP[7:0];

  wire [7:0] out, launch;
  generate
    if (GRAY) begin : g_gray
      cdc_gray_sync #(.W(8)) u_dut (.clk_s(clk_s), .rst_s_n(rst_n), .bin_s(cnt),
                                    .clk_d(clk_d), .rst_d_n(rst_n), .bin_d(out));
      genvar i;
      for (i = 0; i < 8; i = i + 1) begin : g_l
        assign launch[i] = ^(u_dut.gray_s >> i);     // the value the Gray register holds
      end
    end else begin : g_bin
      genvar i;
      for (i = 0; i < 8; i = i + 1) begin : g_bit  // the mistake: a binary bus, bit by bit
        cdc_sync #(.STAGES(2)) u_cdc (.clk(clk_d), .rst_n(rst_n), .d(cnt[i]), .q(out[i]));
      end
      assign launch = cnt;
    end
  endgenerate

  seq_check #(.W(8), .LAT(2)) u_chk (.clk_d(clk_d), .en(go), .launch(launch), .out(out));
endmodule

// E2: MCP with acknowledge, the source sends whenever ready allows
module mcp_lane #(parameter integer N = 1000, parameter integer SEED = 1, parameter bit RA = 1'b0)
                 (input wire clk_s, input wire clk_d, input wire rst_n, input wire go);
  reg [31:0] mem [0:N-1];
  integer i, seed = SEED;
  initial for (i = 0; i < N; i = i + 1) mem[i] = $random(seed);

  integer sent = 0, rcvd = 0, wrong = 0;
  real    t0 = 0.0, t1 = 0.0;
  wire        ready, valid;
  wire [31:0] data_d;
  wire        send = go && (sent < N) && (ready === 1'b1);
  always @(posedge clk_s) if (send) begin
    if (sent == 0) t0 = $realtime;
    sent <= sent + 1;
  end

  // READY_ACK: the receiving logic is ready on about 1 cycle in 4
  reg take = 1'b0;
  integer tseed = SEED + 1000;
  always @(posedge clk_d) take <= (($random(tseed) & 3) == 0);
  wire avail;

  cdc_mcp #(.W(32), .READY_ACK(RA)) u_dut (.clk_s(clk_s), .rst_s_n(rst_n), .send_s(send), .data_s(mem[sent % N]),
                           .ready_s(ready), .clk_d(clk_d), .rst_d_n(rst_n), .avail_d(avail), .take_d(take),
                           .valid_d(valid), .data_d(data_d));

  always @(posedge clk_d) if (valid === 1'b1) begin
    if (rcvd >= N || data_d !== mem[rcvd]) wrong = wrong + 1;
    rcvd = rcvd + 1;
    t1 = $realtime;
  end
endmodule

// E4: 2-bit encoded command, one cdc_sync per bit
module cmd_lane (input wire clk_s, input wire clk_d, input wire rst_n, input wire go);
  reg [1:0] cmd = 2'b01;
  integer k = 0, changes = 0;
  always @(posedge clk_s) if (go) begin
    k <= (k == 2) ? 0 : k + 1;
    if (k == 2) begin cmd <= ~cmd; changes <= changes + 1; end   // 01 <-> 10
  end
  wire [1:0] cmd_d;
  cdc_sync u_cdc_c0 (.clk(clk_d), .rst_n(rst_n), .d(cmd[0]), .q(cmd_d[0]));
  cdc_sync u_cdc_c1 (.clk(clk_d), .rst_n(rst_n), .d(cmd[1]), .q(cmd_d[1]));
  integer flush = 0, idle = 0;
  always @(posedge clk_d) if (go) begin
    if (cmd_d === 2'b11) flush = flush + 1;
    if (cmd_d === 2'b00) idle  = idle + 1;
  end
endmodule

// E3: held bus with no acknowledge: new word every P source cycles
module ol_lane #(parameter integer P = 20, parameter integer N = 1000, parameter integer SEED = 1)
                (input wire clk_s, input wire clk_d, input wire rst_n, input wire go);
  reg [31:0] mem [0:N-1];
  integer i, seed = SEED;
  initial for (i = 0; i < N; i = i + 1) mem[i] = $random(seed);

  integer sent = 0, rcvd = 0, wrong = 0, gap = 0;
  reg [31:0] data_q = '0;
  reg        ps = 1'b0;
  always @(posedge clk_s) if (go) begin
    ps <= 1'b0;
    if (gap > 0) gap <= gap - 1;
    else if (sent < N) begin
      data_q <= mem[sent]; ps <= 1'b1; sent <= sent + 1; gap <= P - 1;
    end
  end

  wire pd;
  cdc_pulse_sync u_en (.clk_s(clk_s), .rst_s_n(rst_n), .pulse_s(ps),
                       .clk_d(clk_d), .rst_d_n(rst_n), .pulse_d(pd));
  // The destination register loads data_q on this edge: check what it captures
  always @(posedge clk_d) if (pd === 1'b1) begin
    if (rcvd >= N || data_q !== mem[rcvd]) wrong = wrong + 1;
    rcvd = rcvd + 1;
  end
endmodule

module tb_cdc_multi_bit;
  localparam real    T_DMA = 2.500;     // 400 MHz
  localparam real    T_CPU = 9.973;     // ~100 MHz, unrelated source
  localparam real    T_LOW = 19.946;    // the same CPU clock after a DVFS step to ~50 MHz
  localparam integer N     = 1000;

  reg clk_dma = 1'b0, clk_cpu = 1'b0, clk_low = 1'b0;
  initial begin #0.7; forever #(T_DMA/2) clk_dma = ~clk_dma; end
  initial begin #3.1; forever #(T_CPU/2) clk_cpu = ~clk_cpu; end
  initial begin #5.3; forever #(T_LOW/2) clk_low = ~clk_low; end

  reg rst_n = 1'b1, go = 1'b0;
  initial begin #0.05 rst_n = 1'b0; #50 rst_n = 1'b1; #100 go = 1'b1; end

  cnt_lane #(.STEP(1), .GRAY(1'b0)) u_e1_bin (.clk_s(clk_dma), .clk_d(clk_cpu), .rst_n(rst_n), .go(go));
  cnt_lane #(.STEP(1), .GRAY(1'b1)) u_e1_g1  (.clk_s(clk_dma), .clk_d(clk_cpu), .rst_n(rst_n), .go(go));
  cnt_lane #(.STEP(2), .GRAY(1'b1)) u_e1_g2  (.clk_s(clk_dma), .clk_d(clk_cpu), .rst_n(rst_n), .go(go));

  mcp_lane #(.SEED(31)) u_e2_up  (.clk_s(clk_cpu), .clk_d(clk_dma), .rst_n(rst_n), .go(go));
  mcp_lane #(.SEED(32)) u_e2_dn  (.clk_s(clk_dma), .clk_d(clk_cpu), .rst_n(rst_n), .go(go));
  mcp_lane #(.SEED(33)) u_e2_lo  (.clk_s(clk_dma), .clk_d(clk_low), .rst_n(rst_n), .go(go));
  mcp_lane #(.SEED(34), .RA(1'b1)) u_e2_ra (.clk_s(clk_dma), .clk_d(clk_cpu), .rst_n(rst_n), .go(go));
  cmd_lane u_e4 (.clk_s(clk_cpu), .clk_d(clk_dma), .rst_n(rst_n), .go(go));

  ol_lane #(.P(8),  .SEED(41)) u_e3_p8   (.clk_s(clk_dma), .clk_d(clk_cpu), .rst_n(rst_n), .go(go));
  ol_lane #(.P(20), .SEED(42)) u_e3_p20  (.clk_s(clk_dma), .clk_d(clk_cpu), .rst_n(rst_n), .go(go));
  ol_lane #(.P(20), .SEED(43)) u_e3_p20l (.clk_s(clk_dma), .clk_d(clk_low), .rst_n(rst_n), .go(go));

`ifdef META_MODEL
  `define SEED2(p, n) p.g_stage[0].u_ff.seed = n; p.g_stage[1].u_ff.seed = n + 1;
  integer b;
  initial begin
    `SEED2(u_e1_bin.g_bin.g_bit[0].u_cdc, 100) `SEED2(u_e1_bin.g_bin.g_bit[1].u_cdc, 102)
    `SEED2(u_e1_bin.g_bin.g_bit[2].u_cdc, 104) `SEED2(u_e1_bin.g_bin.g_bit[3].u_cdc, 106)
    `SEED2(u_e1_bin.g_bin.g_bit[4].u_cdc, 108) `SEED2(u_e1_bin.g_bin.g_bit[5].u_cdc, 110)
    `SEED2(u_e1_bin.g_bin.g_bit[6].u_cdc, 112) `SEED2(u_e1_bin.g_bin.g_bit[7].u_cdc, 114)
    `SEED2(u_e1_g1.g_gray.u_dut.g_bit[0].u_cdc_gray, 200) `SEED2(u_e1_g1.g_gray.u_dut.g_bit[1].u_cdc_gray, 202)
    `SEED2(u_e1_g1.g_gray.u_dut.g_bit[2].u_cdc_gray, 204) `SEED2(u_e1_g1.g_gray.u_dut.g_bit[3].u_cdc_gray, 206)
    `SEED2(u_e1_g1.g_gray.u_dut.g_bit[4].u_cdc_gray, 208) `SEED2(u_e1_g1.g_gray.u_dut.g_bit[5].u_cdc_gray, 210)
    `SEED2(u_e1_g1.g_gray.u_dut.g_bit[6].u_cdc_gray, 212) `SEED2(u_e1_g1.g_gray.u_dut.g_bit[7].u_cdc_gray, 214)
    `SEED2(u_e1_g2.g_gray.u_dut.g_bit[0].u_cdc_gray, 300) `SEED2(u_e1_g2.g_gray.u_dut.g_bit[1].u_cdc_gray, 302)
    `SEED2(u_e1_g2.g_gray.u_dut.g_bit[2].u_cdc_gray, 304) `SEED2(u_e1_g2.g_gray.u_dut.g_bit[3].u_cdc_gray, 306)
    `SEED2(u_e1_g2.g_gray.u_dut.g_bit[4].u_cdc_gray, 308) `SEED2(u_e1_g2.g_gray.u_dut.g_bit[5].u_cdc_gray, 310)
    `SEED2(u_e1_g2.g_gray.u_dut.g_bit[6].u_cdc_gray, 312) `SEED2(u_e1_g2.g_gray.u_dut.g_bit[7].u_cdc_gray, 314)
    `SEED2(u_e2_up.u_dut.u_cdc_req, 401) `SEED2(u_e2_up.u_dut.u_cdc_ack, 403)
    `SEED2(u_e2_dn.u_dut.u_cdc_req, 405) `SEED2(u_e2_dn.u_dut.u_cdc_ack, 407)
    `SEED2(u_e2_lo.u_dut.u_cdc_req, 409) `SEED2(u_e2_lo.u_dut.u_cdc_ack, 411)
    `SEED2(u_e2_ra.u_dut.u_cdc_req, 413) `SEED2(u_e2_ra.u_dut.u_cdc_ack, 415)
    `SEED2(u_e4.u_cdc_c0, 601) `SEED2(u_e4.u_cdc_c1, 603)
    `SEED2(u_e3_p8.u_en.u_cdc_tog, 501) `SEED2(u_e3_p20.u_en.u_cdc_tog, 503)
    `SEED2(u_e3_p20l.u_en.u_cdc_tog, 505)
  end
`endif

  // ---------------------------------------------------------------------------
  integer errors = 0;
  task check(input [8*48-1:0] what, input integer ok);
    if (!ok) begin errors = errors + 1; $display("  MISMATCH: %0s", what); end
  endtask
  task e1_row(input [8*44-1:0] what, input integer s, input integer bad);
    $display("  %-44s %8d %9d", what, s, bad);
  endtask
  task e2_row(input [8*44-1:0] what, input integer r, input integer w, input real t0, input real t1, input real td);
    $display("  %-44s %6d %6d %9.1f %8.1f", what, r, w, (t1 - t0) / (r - 1), (t1 - t0) / (r - 1) / td);
  endtask
  task e3_row(input [8*44-1:0] what, input integer r, input integer w);
    $display("  %-44s %6d %6d", what, r, w);
  endtask

  initial begin : run
    #300000;
`ifdef META_MODEL
    $display("\n=== Chapter 6 multi-bit crossings: META build (chapter 4 stage model) ===");
`else
    $display("\n=== Chapter 6 multi-bit crossings: RTL build (plain flops) ===");
`endif
    $display("  %-44s %8s %9s", "E1 8-bit counter, 400 -> 100 MHz", "samples", "never held");
    e1_row("binary, one cdc_sync per bit",     u_e1_bin.u_chk.samples, u_e1_bin.u_chk.bad);
    e1_row("Gray, counter steps by 1",         u_e1_g1.u_chk.samples,  u_e1_g1.u_chk.bad);
    e1_row("Gray, counter steps by 2",         u_e1_g2.u_chk.samples,  u_e1_g2.u_chk.bad);
    $display("  %-44s %6s %6s %9s %8s", "E2 MCP with ack, 32-bit words", "rcvd", "wrong", "ns/word", "dst cyc");
    e2_row("CPU 100 MHz -> DMA 400 MHz", u_e2_up.rcvd, u_e2_up.wrong, u_e2_up.t0, u_e2_up.t1, T_DMA);
    e2_row("DMA 400 MHz -> CPU 100 MHz", u_e2_dn.rcvd, u_e2_dn.wrong, u_e2_dn.t0, u_e2_dn.t1, T_CPU);
    e2_row("DMA 400 MHz -> CPU  50 MHz", u_e2_lo.rcvd, u_e2_lo.wrong, u_e2_lo.t0, u_e2_lo.t1, T_LOW);
    e2_row("DMA 400 MHz -> CPU 100 MHz, ready-ack", u_e2_ra.rcvd, u_e2_ra.wrong, u_e2_ra.t0, u_e2_ra.t1, T_CPU);
    $display("  %-44s %6s %6s", "E3 held bus, no ack, 400 MHz DMA source", "rcvd", "wrong");
    e3_row("held  8 cycles (20 ns), CPU 100 MHz", u_e3_p8.rcvd,    u_e3_p8.wrong);
    e3_row("held 20 cycles (50 ns), CPU 100 MHz", u_e3_p20.rcvd,   u_e3_p20.wrong);
    e3_row("held 20 cycles (50 ns), CPU  50 MHz", u_e3_p20l.rcvd,  u_e3_p20l.wrong);

    $display("  %-44s %8s %6s %6s", "E4 2-bit cmd 01 <-> 10, CPU -> DMA, per bit", "changes", "flush", "idle");
    $display("  %-44s %8d %6d %6d", "DMA cycles decoding a command never sent", u_e4.changes, u_e4.flush, u_e4.idle);
    check("E1 every lane sampled", u_e1_bin.u_chk.samples > 20000 && u_e1_g1.u_chk.samples > 20000);
    check("E1 Gray steps of 1 never wrong", u_e1_g1.u_chk.bad == 0);
`ifdef META_MODEL
    check("E1 binary per bit reads values never held", u_e1_bin.u_chk.bad > 0);
    check("E1 Gray steps of 2 reads values never held", u_e1_g2.u_chk.bad > 0);
`else
    check("E1 plain RTL hides the binary bug", u_e1_bin.u_chk.bad == 0 && u_e1_g2.u_chk.bad == 0);
`endif
    check("E2 MCP delivers every word intact", u_e2_up.rcvd == N && u_e2_dn.rcvd == N && u_e2_lo.rcvd == N &&
           u_e2_up.wrong == 0 && u_e2_dn.wrong == 0 && u_e2_lo.wrong == 0);
    check("E2 ready-ack delivers every word, slower", u_e2_ra.rcvd == N && u_e2_ra.wrong == 0 &&
           (u_e2_ra.t1 - u_e2_ra.t0) > (u_e2_dn.t1 - u_e2_dn.t0));
`ifdef META_MODEL
    check("E4 per-bit command decodes values never sent", u_e4.flush + u_e4.idle > 0);
`else
    check("E4 plain RTL hides the command glitch", u_e4.flush + u_e4.idle == 0);
`endif
    check("E3 short hold corrupts words",      u_e3_p8.wrong > N / 2);
    check("E3 50 ns hold is enough at 100 MHz", u_e3_p20.rcvd == N && u_e3_p20.wrong == 0);
    check("E3 same hold fails after DVFS",     u_e3_p20l.wrong > 0);
    if (errors == 0) $display("  CHECK PASS: results match chapter 6\n");
    else begin $display("  CHECK FAIL: %0d mismatches\n", errors); $fatal(1); end
    $finish;
  end
endmodule
