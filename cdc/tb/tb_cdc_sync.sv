`timescale 1ns/1ps
// -----------------------------------------------------------------------------
// Chapter 6: what the synchronizer stages buy, measured.
//
// Two builds (see sim/Makefile):
//   RTL   cdc/rtl/cdc_sync_ff.sv, a plain flop: no metastability exists.
//   META  cdc/tb/cdc_sync_ff_model.sv (-DMETA_MODEL): each stage goes metastable
//         when D moves inside its window or is still unresolved, and resolves
//         after a random time with P(t_res > t) = exp(-t / tau).
//
//   E1  3-stage chain on a toggling crossing: metastable events at FF1, FF2, FF3.
//       FF2 metastable = a 2FF failure; FF3 metastable = a 3FF failure.
//   E2  FF1 -> 0.4 ns of logic -> next flop: the same, with t_r cut by 0.4 ns.
//   E3  2FF on a slow level: latency is 2 or 3 destination edges, never other.
//
// In the META build every count is checked against the chapter-5 formula
//   failures = events_at_previous_stage * exp(-t_r / tau),  t_r = T - t_cq - T_W - t_logic
// within a Poisson tolerance. The build exits non-zero on a mismatch.
// -----------------------------------------------------------------------------
module tb_cdc_sync;
  localparam real    T_DST   = 1.000;    // 1 GHz destination
  localparam real    T_SRC   = 0.9131;   // ~1.1 GHz source, unrelated
  localparam real    T_LOGIC = 0.400;    // E2: logic between FF1 and the next flop
  localparam integer CYCLES  = 1000000;  // measured destination cycles
  // Model parameters (must match cdc_sync_ff_model.sv)
  localparam real    TAU = 0.200, T_W = 0.040, T_CQ = 0.040;

  reg clk_dst = 1'b0, clk_src = 1'b0;
  initial begin #0.3;  forever #(T_DST/2) clk_dst = ~clk_dst; end
  initial begin #0.11; forever #(T_SRC/2) clk_src = ~clk_src; end

  reg rst_n = 1'b1;
  initial begin #0.05 rst_n = 1'b0; #10 rst_n = 1'b1; end

  // Source flops (plain RTL; they are not the crossing)
  reg tog = 1'b0;                      // E1/E2: toggles every source cycle
  always @(posedge clk_src) if (rst_n) tog <= ~tog;

  // E1: one 3-stage synchronizer
  wire q3;
  cdc_sync #(.STAGES(3)) u_cdc_e1 (.clk(clk_dst), .rst_n(rst_n), .d(tog), .q(q3));

  // E2: FF1, then logic delay (transport, so short X pulses are kept), then FF2
  wire ff1_q, ff2_q;
  reg  ff1_late = 1'b0;
  cdc_sync_ff u_e2_ff1 (.clk(clk_dst), .rst_n(rst_n), .d(tog),      .q(ff1_q));
  always @(ff1_q) ff1_late <= #(T_LOGIC) ff1_q;
  cdc_sync_ff u_e2_ff2 (.clk(clk_dst), .rst_n(rst_n), .d(ff1_late), .q(ff2_q));

  // E3: 2FF on a level that changes every 12..19 destination cycles
  reg     lvl = 1'b0;
  integer lvl_gap = 20, lvl_changes = 0;
  integer n_edge = 0, e0 = 0, pending = 0;
  integer lat2 = 0, lat3 = 0, lat_other = 0;
  integer seed = 3;
  wire    q_lvl;
  cdc_sync #(.STAGES(2)) u_cdc_e3 (.clk(clk_dst), .rst_n(rst_n), .d(lvl), .q(q_lvl));

  always @(posedge clk_dst) n_edge = n_edge + 1;
  always @(posedge clk_src) if (rst_n && n_edge > 20) begin
    if (lvl_gap == 0) begin
      if (pending) lat_other = lat_other + 1;      // previous change never arrived
      lvl <= ~lvl; e0 = n_edge; pending = 1; lvl_changes = lvl_changes + 1;
      lvl_gap <= 13 + ($random(seed) & 7);
    end else lvl_gap <= lvl_gap - 1;
  end
  always @(q_lvl) if (pending && q_lvl === lvl) begin
    case (n_edge - e0)
      2:       lat2 = lat2 + 1;
      3:       lat3 = lat3 + 1;
      default: lat_other = lat_other + 1;
    endcase
    pending = 0;
  end

  // ---------------------------------------------------------------------------
  integer errors = 0;
  task check_close(input [8*44-1:0] what, input integer got, input real want);
    real tol;
    tol = 4.0 * $sqrt(want) + 2.0;                 // Poisson, 4 sigma
    if ((got - want) > tol || (want - got) > tol) begin
      errors = errors + 1;
      $display("  MISMATCH %0s: got %0d, formula %0.1f (tolerance %0.1f)", what, got, want, tol);
    end
  endtask
  task check_eq(input [8*44-1:0] what, input integer got, input integer want);
    if (got != want) begin
      errors = errors + 1; $display("  MISMATCH %0s: got %0d, expected %0d", what, got, want);
    end
  endtask

`ifdef META_MODEL
  integer m1_0, m2_0, m3_0, b1_0, b2_0;
  initial begin
    u_cdc_e1.g_stage[0].u_ff.seed = 101;  u_cdc_e1.g_stage[1].u_ff.seed = 102;
    u_cdc_e1.g_stage[2].u_ff.seed = 103;  u_e2_ff1.seed = 201;  u_e2_ff2.seed = 202;
    u_cdc_e3.g_stage[0].u_ff.seed = 301;  u_cdc_e3.g_stage[1].u_ff.seed = 302;
  end
`endif

  initial begin : run
    real    p, p_logic, n1, n_win;
    integer m1, m2, m3, b1, b2;
    wait (rst_n === 1'b1);
    repeat (10) @(posedge clk_dst);
`ifdef META_MODEL
    m1_0 = u_cdc_e1.g_stage[0].u_ff.n_meta; m2_0 = u_cdc_e1.g_stage[1].u_ff.n_meta;
    m3_0 = u_cdc_e1.g_stage[2].u_ff.n_meta; b1_0 = u_e2_ff1.n_meta; b2_0 = u_e2_ff2.n_meta;
`endif
    repeat (CYCLES) @(posedge clk_dst);
    #0.01;
    p       = $exp(-(T_DST - T_CQ - T_W) / TAU);
    p_logic = $exp(-(T_DST - T_CQ - T_W - T_LOGIC) / TAU);
    n_win   = CYCLES * T_W / T_SRC;                 // edges with a data change in the window
`ifdef META_MODEL
    m1 = u_cdc_e1.g_stage[0].u_ff.n_meta - m1_0; m2 = u_cdc_e1.g_stage[1].u_ff.n_meta - m2_0;
    m3 = u_cdc_e1.g_stage[2].u_ff.n_meta - m3_0; b1 = u_e2_ff1.n_meta - b1_0;
    b2 = u_e2_ff2.n_meta - b2_0;
    $display("\n=== Chapter 6 synchronizer: META build (tau %0.0f ps, T_W %0.0f ps, 1 GHz, %0d cycles) ===",
             TAU*1000, T_W*1000, CYCLES);
    $display("  %-46s %10s %12s", "metastable events", "measured", "formula");
    $display("  %-46s %10d %12.1f", "E1 FF1 (data edge inside the window)", m1, n_win);
    $display("  %-46s %10d %12.1f", "E1 FF2 samples FF1 unresolved = 2FF failure", m2, m1 * p);
    $display("  %-46s %10d %12.1f", "E1 FF3 samples FF2 unresolved = 3FF failure", m3, m2 * p);
    $display("  %-46s %10d %12.1f", "E2 flop after 0.4 ns of logic samples FF1", b2, b1 * p_logic);
    $display("  E3 2FF latency in destination edges: 2 = %0d, 3 = %0d, other = %0d (of %0d changes)",
             lat2, lat3, lat_other, lvl_changes);
    check_close("E1 FF1 events",  m1, n_win);
    check_close("E1 2FF failures", m2, m1 * p);
    check_close("E1 3FF failures", m3, m2 * p);
    check_close("E2 logic-between failures", b2, b1 * p_logic);
    if (lat3 == 0) begin errors = errors + 1; $display("  MISMATCH E3: no 3-edge latency seen"); end
    if (lat_other > u_cdc_e3.g_stage[1].u_ff.n_meta) begin
      errors = errors + 1; $display("  MISMATCH E3: %0d late or lost changes without an FF2 event", lat_other);
    end
`else
    $display("\n=== Chapter 6 synchronizer: RTL build (zero delay, plain flops) ===");
    $display("  E3 2FF latency in destination edges: 2 = %0d, 3 = %0d, other = %0d (of %0d changes)",
             lat2, lat3, lat_other, lvl_changes);
    $display("  (no metastability exists in this build: E1 and E2 have nothing to count)");
    check_eq("E3 latency 2", lat2, lvl_changes - pending);
    check_eq("E3 latency 3", lat3, 0);
    check_eq("E3 latency other", lat_other, 0);
`endif
    if (errors == 0) $display("  CHECK PASS: results match chapter 6\n");
    else begin $display("  CHECK FAIL: %0d mismatches\n", errors); $fatal(1); end
    $finish;
  end
endmodule
