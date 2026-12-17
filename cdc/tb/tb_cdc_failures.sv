`timescale 1ns/1ps
// -----------------------------------------------------------------------------
// Chapter 3: functional CDC bugs, reproduced in simulation.
//
// Five experiments run side by side. Each pairs a broken crossing with the
// structure that fixes it (the fixes are explained in chapters 4 to 7):
//
//   E1  data loss       1-cycle pulse, 400 MHz -> 100 MHz   fix: toggle + edge detect
//   E2  duplication     1-cycle pulse, 100 MHz -> 400 MHz   fix: edge detect after sync
//   E3  multi-bit skew  4-bit counter, 100 MHz -> 400 MHz   fix: Gray code
//   E4  divergence      one level, two synchronizers        fix: synchronize once, fan out
//   E5  glitch          OR of two flops crosses unflopped   fix: register in source domain
//
// Two builds (see sim/Makefile):
//   RTL   zero-delay simulation, as RTL regressions run.
//   PHYS  (-DPHYS) adds per-wire routing delay and a first-flop model that
//         resolves to the old or the new value at random when D changes
//         inside its sampling window.
//
// The testbench checks that each count matches chapter 3 and exits non-zero
// otherwise.
// -----------------------------------------------------------------------------

// Routing delay on one wire. Zero in the RTL build.
module wire_dly #(parameter real D = 0.0) (input wire a, output wire y);
`ifdef PHYS
  assign #(D) y = a;
`else
  assign y = a;
`endif
endmodule

// First synchronizer flop. In the PHYS build, a D change less than WIN before
// the clock edge resolves to the old or the new value at random. WIN is a
// 50 ps aperture: larger than a real cell's, so events show up in 1000 transfers.
module ff_meta #(parameter real WIN = 0.050, parameter integer SEED = 1)
                (input wire clk, input wire d, output reg q);
  real    t_chg;
  reg     d_old, d_new;
  integer seed;
  initial begin t_chg = -1.0e9; d_old = 1'b0; d_new = 1'b0; q = 1'b0; seed = SEED; end
  always @(d) begin d_old = d_new; d_new = d; t_chg = $realtime; end
  always @(posedge clk) begin
`ifdef PHYS
    if ($realtime - t_chg < WIN) q <= ($random(seed) & 1) ? d_new : d_old;
    else
`endif
      q <= d;
  end
endmodule

// 2-flop synchronizer (chapter 4) built on the model above.
module sync2 #(parameter integer SEED = 1) (input wire clk, input wire d, output reg q);
  wire m;
  ff_meta #(.SEED(SEED)) u_ff1 (.clk(clk), .d(d), .q(m));
  initial q = 1'b0;
  always @(posedge clk) q <= m;
endmodule

module tb_cdc_failures;
  localparam real    T_FAST = 2.500;  // ~400 MHz core clock
  localparam real    T_SLOW = 9.973;  // ~100 MHz clock from an unrelated source
  localparam integer N      = 1000;   // events per experiment

  reg clk_fast = 1'b0, clk_slow = 1'b0;
  initial begin #0.7; forever #(T_FAST/2) clk_fast = ~clk_fast; end
  initial begin #3.1; forever #(T_SLOW/2) clk_slow = ~clk_slow; end

  integer seed = 7;

  // ===========================================================================
  // E1  Data loss: 1-cycle pulse from the 400 MHz domain into the 100 MHz domain
  // ===========================================================================
  reg     e1_pulse = 1'b0, e1_tog = 1'b0;
  integer e1_sent = 0, e1_gap = 20;
  always @(posedge clk_fast) begin
    e1_pulse <= 1'b0;
    if (e1_sent < N) begin
      if (e1_gap == 0) begin
        e1_pulse <= 1'b1;            // broken: send the pulse itself
        e1_tog   <= ~e1_tog;         // fixed:  flip a level once per event
        e1_sent  <= e1_sent + 1;
        e1_gap   <= 40 + ($random(seed) & 15);
      end else e1_gap <= e1_gap - 1;
    end
  end

  wire    e1_p_s, e1_t_s;
  reg     e1_p_d = 1'b0, e1_t_d = 1'b0;
  integer e1_rx_pulse = 0, e1_rx_tog = 0;
  sync2 #(.SEED(11)) s_e1p (.clk(clk_slow), .d(e1_pulse), .q(e1_p_s));
  sync2 #(.SEED(12)) s_e1t (.clk(clk_slow), .d(e1_tog),   .q(e1_t_s));
  always @(posedge clk_slow) begin
    e1_p_d <= e1_p_s;
    e1_t_d <= e1_t_s;
    if (e1_p_s & ~e1_p_d) e1_rx_pulse = e1_rx_pulse + 1;
    if (e1_t_s ^  e1_t_d) e1_rx_tog   = e1_rx_tog + 1;
  end

  // ===========================================================================
  // E2  Duplication: 1-cycle pulse from the 100 MHz domain into the 400 MHz domain
  // ===========================================================================
  reg     e2_pulse = 1'b0;
  integer e2_sent = 0, e2_gap = 5;
  always @(posedge clk_slow) begin
    e2_pulse <= 1'b0;
    if (e2_sent < N) begin
      if (e2_gap == 0) begin
        e2_pulse <= 1'b1;
        e2_sent  <= e2_sent + 1;
        e2_gap   <= 3 + ($random(seed) & 3);
      end else e2_gap <= e2_gap - 1;
    end
  end

  wire    e2_s;
  reg     e2_d = 1'b0;
  integer e2_rx_level = 0, e2_rx_edge = 0;
  sync2 #(.SEED(21)) s_e2 (.clk(clk_fast), .d(e2_pulse), .q(e2_s));
  always @(posedge clk_fast) begin
    e2_d <= e2_s;
    if (e2_s)          e2_rx_level = e2_rx_level + 1;   // broken: every high cycle is an event
    if (e2_s & ~e2_d)  e2_rx_edge  = e2_rx_edge + 1;    // fixed:  rising edge is the event
  end

  // ===========================================================================
  // E3  Multi-bit skew: 4-bit counter, 100 MHz -> 400 MHz, bit by bit
  // ===========================================================================
  reg  [3:0] e3_bin = 4'd0, e3_gray = 4'd0;
  integer    e3_steps = 0;
  always @(posedge clk_slow) begin
    if (e3_steps < N) begin
      e3_bin   <= e3_bin + 4'd1;
      e3_gray  <= (e3_bin + 4'd1) ^ ((e3_bin + 4'd1) >> 1);   // registered Gray copy
      e3_steps <= e3_steps + 1;
    end
  end

  // Same routing skew on both buses: bit i arrives after E3_DLY[i].
  wire [3:0] e3_bin_w, e3_gray_w, e3_bin_s, e3_gray_s;
  wire_dly #(.D(0.00)) wb0 (e3_bin[0],  e3_bin_w[0]);   wire_dly #(.D(0.00)) wg0 (e3_gray[0], e3_gray_w[0]);
  wire_dly #(.D(0.31)) wb1 (e3_bin[1],  e3_bin_w[1]);   wire_dly #(.D(0.31)) wg1 (e3_gray[1], e3_gray_w[1]);
  wire_dly #(.D(0.09)) wb2 (e3_bin[2],  e3_bin_w[2]);   wire_dly #(.D(0.09)) wg2 (e3_gray[2], e3_gray_w[2]);
  wire_dly #(.D(0.44)) wb3 (e3_bin[3],  e3_bin_w[3]);   wire_dly #(.D(0.44)) wg3 (e3_gray[3], e3_gray_w[3]);

  genvar gi;
  generate for (gi = 0; gi < 4; gi = gi + 1) begin : g_e3
    sync2 #(.SEED(30 + gi)) sb (.clk(clk_fast), .d(e3_bin_w[gi]),  .q(e3_bin_s[gi]));
    sync2 #(.SEED(40 + gi)) sg (.clk(clk_fast), .d(e3_gray_w[gi]), .q(e3_gray_s[gi]));
  end endgenerate

  function [3:0] gray2bin(input [3:0] g);
    gray2bin = {g[3], g[3]^g[2], g[3]^g[2]^g[1], g[3]^g[2]^g[1]^g[0]};
  endfunction

  // A synchronized value is legal if it equals the source counter now or one
  // step back (the synchronizer latency is shorter than one source period).
  wire [3:0] e3_bin_rx  = e3_bin_s;
  wire [3:0] e3_gray_rx = gray2bin(e3_gray_s);
  reg        e3_bin_bad_q = 1'b0, e3_gray_bad_q = 1'b0;
  integer    e3_bin_bad = 0, e3_gray_bad = 0;
  always @(posedge clk_fast) begin : chk_e3
    reg [3:0] now, prev;
    reg       bb, gb;
    now  = e3_bin;
    prev = e3_bin - 4'd1;
    bb = (e3_bin_rx  != now) && (e3_bin_rx  != prev);
    gb = (e3_gray_rx != now) && (e3_gray_rx != prev);
    if (bb && !e3_bin_bad_q) begin                              // count each episode once
      e3_bin_bad = e3_bin_bad + 1;
      if (e3_bin_bad <= 3)
        $display("  E3 example: source stepped %0d -> %0d, destination read %0d (%b)",
                 prev, now, e3_bin_rx, e3_bin_rx);
    end
    if (gb && !e3_gray_bad_q) e3_gray_bad = e3_gray_bad + 1;
    e3_bin_bad_q  <= bb;
    e3_gray_bad_q <= gb;
  end

  // ===========================================================================
  // E4  Divergence: one level synchronized twice vs once
  // ===========================================================================
  reg     e4_go = 1'b0;
  integer e4_flips = 0, e4_gap = 4;
  always @(posedge clk_slow) begin
    if (e4_flips < N) begin
      if (e4_gap == 0) begin
        e4_go    <= ~e4_go;
        e4_flips <= e4_flips + 1;
        e4_gap   <= 3 + ($random(seed) & 3);
      end else e4_gap <= e4_gap - 1;
    end
  end

  // Two consumers in different places: each route has its own delay.
  wire e4_go_a, e4_go_b, e4_sa, e4_sb, e4_s1;
  wire_dly #(.D(0.05)) w4a (e4_go, e4_go_a);
  wire_dly #(.D(0.30)) w4b (e4_go, e4_go_b);
  sync2 #(.SEED(51)) s_e4a (.clk(clk_fast), .d(e4_go_a), .q(e4_sa));   // broken: sync in block A
  sync2 #(.SEED(52)) s_e4b (.clk(clk_fast), .d(e4_go_b), .q(e4_sb));   // broken: sync in block B
  sync2 #(.SEED(53)) s_e4o (.clk(clk_fast), .d(e4_go_a), .q(e4_s1));   // fixed:  one sync ...
  wire e4_s1_a = e4_s1, e4_s1_b = e4_s1;                               //         ... fanned out
  integer e4_split = 0, e4_once = 0;
  always @(posedge clk_fast) begin
    if (e4_sa   != e4_sb)   e4_split = e4_split + 1;   // cycles the two copies disagree
    if (e4_s1_a != e4_s1_b) e4_once  = e4_once + 1;
  end

  // ===========================================================================
  // E5  Glitch: busy = a | b crosses without a flop in the source domain
  // ===========================================================================
  // a and b swap on the same edge, so a | b is always 1 in the source domain.
  reg     e5_a = 1'b1, e5_b = 1'b0, e5_busy_q = 1'b1;
  integer e5_swaps = 0, e5_gap = 4;
  always @(posedge clk_slow) begin
    if (e5_swaps < N) begin
      if (e5_gap == 0) begin
        e5_a     <= ~e5_a;
        e5_b     <= ~e5_b;
        e5_swaps <= e5_swaps + 1;
        e5_gap   <= 3 + ($random(seed) & 3);
      end else e5_gap <= e5_gap - 1;
    end
    e5_busy_q <= e5_a | e5_b;        // fixed: registered copy
  end

  wire e5_a_w, e5_b_w, e5_busy_comb, e5_busy_q_w, e5_comb_s, e5_reg_s;
  wire_dly #(.D(0.10)) w5a (e5_a, e5_a_w);
  wire_dly #(.D(0.45)) w5b (e5_b, e5_b_w);
  assign e5_busy_comb = e5_a_w | e5_b_w;                               // broken
  wire_dly #(.D(0.20)) w5q (e5_busy_q, e5_busy_q_w);
  sync2 #(.SEED(61)) s_e5c (.clk(clk_fast), .d(e5_busy_comb), .q(e5_comb_s));
  sync2 #(.SEED(62)) s_e5r (.clk(clk_fast), .d(e5_busy_q_w),  .q(e5_reg_s));
  integer e5_idle_comb = 0, e5_idle_reg = 0;
  always @(posedge clk_fast) begin
    if ($realtime > 20.0) begin                                        // past reset
      if (!e5_comb_s) e5_idle_comb = e5_idle_comb + 1;                 // false "idle" cycles
      if (!e5_reg_s)  e5_idle_reg  = e5_idle_reg + 1;
    end
  end

  // ===========================================================================
  // Report and self-check
  // ===========================================================================
  integer errors = 0;
  task expect_eq(input [8*40-1:0] what, input integer got, input integer want);
    if (got != want) begin errors = errors + 1; $display("  MISMATCH %0s: got %0d, expected %0d", what, got, want); end
  endtask
  task expect_ne(input [8*40-1:0] what, input integer got, input integer want);
    if (got == want) begin errors = errors + 1; $display("  MISMATCH %0s: got %0d, expected a value other than %0d", what, got, want); end
  endtask

  initial begin
    wait (e1_sent == N && e2_sent == N && e3_steps == N && e4_flips == N && e5_swaps == N);
    #200;
`ifdef PHYS
    $display("\n=== Chapter 3 functional CDC bugs: PHYS build (routing skew + metastability model) ===");
`else
    $display("\n=== Chapter 3 functional CDC bugs: RTL build (zero delay) ===");
`endif
    $display("  %-42s %-20s %-20s", "experiment", "broken", "fixed");
    $display("  %-42s %-20s %-20s", "E1 pulse 400->100 MHz: events received",
             $sformatf("%0d / %0d", e1_rx_pulse, N), $sformatf("%0d / %0d", e1_rx_tog, N));
    $display("  %-42s %-20s %-20s", "E2 pulse 100->400 MHz: events counted",
             $sformatf("%0d / %0d", e2_rx_level, N), $sformatf("%0d / %0d", e2_rx_edge, N));
    $display("  %-42s %-20s %-20s", "E3 counter, values that never existed",
             $sformatf("%0d (binary)", e3_bin_bad), $sformatf("%0d (Gray)", e3_gray_bad));
    $display("  %-42s %-20s %-20s", "E4 cycles two copies of 'go' disagree",
             $sformatf("%0d (2 syncs)", e4_split), $sformatf("%0d (1 sync)", e4_once));
    $display("  %-42s %-20s %-20s", "E5 false 'idle' cycles seen",
             $sformatf("%0d (comb)", e5_idle_comb), $sformatf("%0d (flopped)", e5_idle_reg));

    // Functional failures show in both builds.
    expect_ne("E1 pulse loss", e1_rx_pulse, N);   expect_eq("E1 toggle", e1_rx_tog, N);
    expect_ne("E2 duplication", e2_rx_level, N);  expect_eq("E2 edge detect", e2_rx_edge, N);
    // Fixed structures are clean in both builds.
    expect_eq("E3 Gray", e3_gray_bad, 0);
    expect_eq("E4 single sync", e4_once, 0);
    expect_eq("E5 flopped", e5_idle_reg, 0);
`ifdef PHYS
    // Physical failures appear only with skew and metastability modelled.
    expect_ne("E3 binary", e3_bin_bad, 0);
    expect_ne("E4 two syncs", e4_split, 0);
    expect_ne("E5 comb", e5_idle_comb, 0);
`else
    // Zero-delay RTL simulation hides them.
    expect_eq("E3 binary", e3_bin_bad, 0);
    expect_eq("E4 two syncs", e4_split, 0);
    expect_eq("E5 comb", e5_idle_comb, 0);
`endif
    if (errors == 0) $display("  CHECK PASS: results match chapter 3\n");
    else begin $display("  CHECK FAIL: %0d mismatches\n", errors); $fatal(1); end
    $finish;
  end
endmodule
