`timescale 1ns/1ps
// -----------------------------------------------------------------------------
// Chapter 5: single-bit event crossings, measured.
//
// A 400 MHz DMA engine sends 1000 "done" events to a CPU on an unrelated
// ~100 MHz clock, and to the same CPU slowed to ~50 MHz by DVFS.
//
//   E1  Stretched pulse -> cdc_sync -> edge detect.
//       Pulse held 2, 4 or 6 source cycles (5, 10, 15 ns), then 6 cycles into
//       the 50 MHz CPU. Width rule: hold >= 1.5 destination periods.
//   E2  Toggle synchronizer (cdc_pulse_sync), 1-cycle pulses.
//       Events far apart, 6 source cycles apart (15 ns), 2 apart (5 ns).
//   E3  Handshake (cdc_handshake), 4-phase and 2-phase, 100 and 50 MHz.
//       The source sends as fast as busy allows; time per event is measured.
//
// Two builds (see sim/Makefile):
//   RTL   cdc/rtl/cdc_sync_ff.sv, plain flops.
//   META  cdc/tb/cdc_sync_ff_model.sv (-DMETA_MODEL), chapter 4's stage model.
// The checks are the same in both builds; the build exits non-zero on a mismatch.
// -----------------------------------------------------------------------------

// E1: stretched pulse, held K source cycles
module ol_lane #(parameter integer K = 6, parameter integer N = 1000, parameter integer SEED = 1)
                (input wire clk_s, input wire clk_d, input wire rst_n);
  integer sent = 0, rcvd = 0, gap = 30, hold = 0, seed = SEED;
  reg p = 1'b0;
  always @(posedge clk_s) if (rst_n) begin
    if (hold > 0) begin
      hold <= hold - 1;
      if (hold == 1) p <= 1'b0;
    end else if (sent < N) begin
      if (gap == 0) begin
        p <= 1'b1; hold <= K; sent <= sent + 1;
        gap <= 40 + ($random(seed) & 15);
      end else gap <= gap - 1;
    end
  end

  wire q;
  reg  q_d = 1'b0;
  cdc_sync #(.STAGES(2)) u_cdc (.clk(clk_d), .rst_n(rst_n), .d(p), .q(q));
  always @(posedge clk_d) begin                    // rising-edge detector
    q_d <= q;
    if (q === 1'b1 && q_d === 1'b0) rcvd = rcvd + 1;
  end
endmodule

// E2: toggle synchronizer, events SP source cycles apart (SP = 0: 40..55 apart)
module tg_lane #(parameter integer SP = 0, parameter integer N = 1000, parameter integer SEED = 1)
                (input wire clk_s, input wire clk_d, input wire rst_n);
  integer sent = 0, rcvd = 0, gap = 30, seed = SEED;
  reg ps = 1'b0;
  always @(posedge clk_s) if (rst_n) begin
    ps <= 1'b0;
    if (sent < N) begin
      if (gap == 0) begin
        ps <= 1'b1; sent <= sent + 1;
        gap <= (SP > 0) ? SP - 1 : 40 + ($random(seed) & 15);
      end else gap <= gap - 1;
    end
  end

  wire pd;
  cdc_pulse_sync u_dut (.clk_s(clk_s), .rst_s_n(rst_n), .pulse_s(ps),
                        .clk_d(clk_d), .rst_d_n(rst_n), .pulse_d(pd));
  always @(posedge clk_d) if (pd === 1'b1) rcvd = rcvd + 1;
endmodule

// E3: handshake, source sends whenever busy allows
module hs_lane #(parameter bit FOUR = 1'b1, parameter integer N = 1000)
                (input wire clk_s, input wire clk_d, input wire rst_n, input wire go);
  integer sent = 0, rcvd = 0;
  real    t0 = 0.0, t1 = 0.0;
  wire    busy, pd;
  wire    send = go && (sent < N) && (busy === 1'b0);
  always @(posedge clk_s) if (send) begin
    if (sent == 0) t0 = $realtime;
    sent <= sent + 1;
  end
  cdc_handshake #(.FOUR_PHASE(FOUR)) u_dut (.clk_s(clk_s), .rst_s_n(rst_n), .send_s(send), .busy_s(busy),
                                            .clk_d(clk_d), .rst_d_n(rst_n), .pulse_d(pd));
  always @(posedge clk_d) if (pd === 1'b1) begin rcvd = rcvd + 1; t1 = $realtime; end
endmodule

module tb_cdc_single_bit;
  localparam real    T_DMA = 2.500;     // 400 MHz source
  localparam real    T_CPU = 9.973;     // ~100 MHz destination, unrelated source
  localparam real    T_LOW = 19.946;    // the same CPU clock after a DVFS step to ~50 MHz
  localparam integer N     = 1000;

  reg clk_dma = 1'b0, clk_cpu = 1'b0, clk_low = 1'b0;
  initial begin #0.7; forever #(T_DMA/2) clk_dma = ~clk_dma; end
  initial begin #3.1; forever #(T_CPU/2) clk_cpu = ~clk_cpu; end
  initial begin #5.3; forever #(T_LOW/2) clk_low = ~clk_low; end

  reg rst_n = 1'b1, go = 1'b0;
  initial begin #0.05 rst_n = 1'b0; #50 rst_n = 1'b1; #100 go = 1'b1; end

  ol_lane #(.K(2), .SEED(11)) u_e1_k2  (.clk_s(clk_dma), .clk_d(clk_cpu), .rst_n(rst_n));
  ol_lane #(.K(4), .SEED(12)) u_e1_k4  (.clk_s(clk_dma), .clk_d(clk_cpu), .rst_n(rst_n));
  ol_lane #(.K(6), .SEED(13)) u_e1_k6  (.clk_s(clk_dma), .clk_d(clk_cpu), .rst_n(rst_n));
  ol_lane #(.K(6), .SEED(14)) u_e1_k6l (.clk_s(clk_dma), .clk_d(clk_low), .rst_n(rst_n));

  tg_lane #(.SP(0), .SEED(21)) u_e2_far (.clk_s(clk_dma), .clk_d(clk_cpu), .rst_n(rst_n));
  tg_lane #(.SP(6))            u_e2_s6  (.clk_s(clk_dma), .clk_d(clk_cpu), .rst_n(rst_n));
  tg_lane #(.SP(2))            u_e2_s2  (.clk_s(clk_dma), .clk_d(clk_cpu), .rst_n(rst_n));

  hs_lane #(.FOUR(1'b1)) u_e3_4p  (.clk_s(clk_dma), .clk_d(clk_cpu), .rst_n(rst_n), .go(go));
  hs_lane #(.FOUR(1'b0)) u_e3_2p  (.clk_s(clk_dma), .clk_d(clk_cpu), .rst_n(rst_n), .go(go));
  hs_lane #(.FOUR(1'b1)) u_e3_4pl (.clk_s(clk_dma), .clk_d(clk_low), .rst_n(rst_n), .go(go));
  hs_lane #(.FOUR(1'b0)) u_e3_2pl (.clk_s(clk_dma), .clk_d(clk_low), .rst_n(rst_n), .go(go));

`ifdef META_MODEL
  `define SEED2(p, n) p.g_stage[0].u_ff.seed = n; p.g_stage[1].u_ff.seed = n + 1;
  initial begin
    `SEED2(u_e1_k2.u_cdc, 101)          `SEED2(u_e1_k4.u_cdc, 103)
    `SEED2(u_e1_k6.u_cdc, 105)          `SEED2(u_e1_k6l.u_cdc, 107)
    `SEED2(u_e2_far.u_dut.u_cdc_tog, 201) `SEED2(u_e2_s6.u_dut.u_cdc_tog, 203)
    `SEED2(u_e2_s2.u_dut.u_cdc_tog, 205)
    `SEED2(u_e3_4p.u_dut.u_cdc_req, 301)  `SEED2(u_e3_4p.u_dut.u_cdc_ack, 303)
    `SEED2(u_e3_2p.u_dut.u_cdc_req, 305)  `SEED2(u_e3_2p.u_dut.u_cdc_ack, 307)
    `SEED2(u_e3_4pl.u_dut.u_cdc_req, 309) `SEED2(u_e3_4pl.u_dut.u_cdc_ack, 311)
    `SEED2(u_e3_2pl.u_dut.u_cdc_req, 313) `SEED2(u_e3_2pl.u_dut.u_cdc_ack, 315)
  end
`endif

  // ---------------------------------------------------------------------------
  integer errors = 0;
  task check(input [8*48-1:0] what, input integer ok);
    if (!ok) begin errors = errors + 1; $display("  MISMATCH: %0s", what); end
  endtask
  task row(input [8*44-1:0] what, input integer s, input integer r);
    $display("  %-44s %6d %9d %7d", what, s, r, s - r);
  endtask
  task hs_row(input [8*44-1:0] what, input integer r, input real t0, input real t1);
    $display("  %-44s %6d %9.1f %9.1f", what, r, (t1 - t0) / (r - 1), (t1 - t0) / (r - 1) / T_DMA);
  endtask

  initial begin : run
    #300000;
`ifdef META_MODEL
    $display("\n=== Chapter 5 single-bit events: META build (chapter 4 stage model) ===");
`else
    $display("\n=== Chapter 5 single-bit events: RTL build (plain flops) ===");
`endif
    $display("  400 MHz DMA -> CPU at ~100 MHz (10 ns) or ~50 MHz (20 ns), %0d events per row", N);
    $display("  %-44s %6s %9s %7s", "E1 stretched pulse + edge detect", "sent", "received", "lost");
    row("held 2 cycles =  5 ns, CPU 100 MHz (0.5 T)", u_e1_k2.sent,  u_e1_k2.rcvd);
    row("held 4 cycles = 10 ns, CPU 100 MHz (1.0 T)", u_e1_k4.sent,  u_e1_k4.rcvd);
    row("held 6 cycles = 15 ns, CPU 100 MHz (1.5 T)", u_e1_k6.sent,  u_e1_k6.rcvd);
    row("held 6 cycles = 15 ns, CPU  50 MHz (0.75 T)", u_e1_k6l.sent, u_e1_k6l.rcvd);
    $display("  %-44s %6s %9s %7s", "E2 toggle synchronizer, 1-cycle pulses", "sent", "received", "lost");
    row("events 40-55 cycles apart",                u_e2_far.sent, u_e2_far.rcvd);
    row("events 6 cycles apart (15 ns = 1.5 T)",    u_e2_s6.sent,  u_e2_s6.rcvd);
    row("events 2 cycles apart ( 5 ns = 0.5 T)",    u_e2_s2.sent,  u_e2_s2.rcvd);
    $display("  %-44s %6s %9s %9s", "E3 handshake, source sends when !busy", "rcvd", "ns/event", "DMA cyc");
    hs_row("4-phase, CPU 100 MHz", u_e3_4p.rcvd,  u_e3_4p.t0,  u_e3_4p.t1);
    hs_row("2-phase, CPU 100 MHz", u_e3_2p.rcvd,  u_e3_2p.t0,  u_e3_2p.t1);
    hs_row("4-phase, CPU  50 MHz", u_e3_4pl.rcvd, u_e3_4pl.t0, u_e3_4pl.t1);
    hs_row("2-phase, CPU  50 MHz", u_e3_2pl.rcvd, u_e3_2pl.t0, u_e3_2pl.t1);

    check("every lane sent all events", u_e1_k2.sent == N && u_e1_k4.sent == N && u_e1_k6.sent == N &&
           u_e1_k6l.sent == N && u_e2_far.sent == N && u_e2_s6.sent == N && u_e2_s2.sent == N &&
           u_e3_4p.sent == N && u_e3_2p.sent == N && u_e3_4pl.sent == N && u_e3_2pl.sent == N);
    check("E1 0.5 T pulse loses events",          u_e1_k2.rcvd  < N);
    check("E1 1.5 T pulse loses nothing",         u_e1_k6.rcvd  == N);
    check("E1 same pulse after DVFS loses events", u_e1_k6l.rcvd < N);
    check("E1 never more events than sent",       u_e1_k4.rcvd <= N);
    check("E2 sparse toggle loses nothing",       u_e2_far.rcvd == N);
    check("E2 1.5 T spacing loses nothing",       u_e2_s6.rcvd  == N);
    check("E2 0.5 T spacing loses most events",   u_e2_s2.rcvd  < N / 2);
    check("E3 handshakes lose nothing",           u_e3_4p.rcvd == N && u_e3_2p.rcvd == N &&
                                                   u_e3_4pl.rcvd == N && u_e3_2pl.rcvd == N);
    check("E3 2-phase faster than 4-phase",       (u_e3_2p.t1 - u_e3_2p.t0) < (u_e3_4p.t1 - u_e3_4p.t0));
    if (errors == 0) $display("  CHECK PASS: results match chapter 5\n");
    else begin $display("  CHECK FAIL: %0d mismatches\n", errors); $fatal(1); end
    $finish;
  end
endmodule
