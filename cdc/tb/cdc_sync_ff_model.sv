`timescale 1ns/1ps
// -----------------------------------------------------------------------------
// Simulation model of one synchronizer stage, with metastability (chapter 4).
// Same name and ports as cdc/rtl/cdc_sync_ff.sv: the Makefile picks one or the other.
//
// A capture edge makes the flop metastable when
//   - D changed less than T_W before the edge (the metastability window), or
//   - D is X, i.e. the previous stage is itself still unresolved.
// The output is then X until edge + T_CQ + t_res, where t_res is drawn from
// P(t_res > t) = exp(-t / TAU) (chapter 2), and resolves to 0 or 1 at random.
//
// n_meta counts metastable events, so a testbench can compare each stage with
// the MTBF formula. TAU and T_W are scaled up so that failures appear within
// a few seconds of simulation; the formula, not the absolute rate, is checked.
// -----------------------------------------------------------------------------
module cdc_sync_ff #(
  parameter bit RESET_VAL = 1'b0
) (
  input  wire clk,
  input  wire rst_n,
  input  wire d,
  output reg  q
);
  real    TAU  = 0.200;    // resolution time constant [ns]
  real    T_W  = 0.040;    // metastability window [ns]
  real    T_CQ = 0.040;    // clock-to-Q [ns]
  integer seed = 1;        // set per instance by the testbench

  integer n_meta = 0;
  integer token  = 0;      // newest capture; older pending resolutions are dropped
  real    t_chg  = -1.0e9;
  always @(d) t_chg = $realtime;

  // A resolution is a delayed (value, token) pair. It lands on q only if no
  // newer capture happened meanwhile.
  integer res_tok = 0;
  reg     res_val = 1'b0;
  always @(res_tok) if (res_tok == token) q = res_val;

  real u, t_res;
  always @(posedge clk or negedge rst_n) begin
    token = token + 1;
    if (!rst_n) q <= RESET_VAL;
    else if (d === 1'bx || ($realtime - t_chg) < T_W) begin
      n_meta = n_meta + 1;
      u      = ($random(seed) & 32'h7fff_ffff) / 2147483648.0 + 1.0e-12;
      t_res  = -TAU * $ln(u);
      q     <= #(T_CQ) 1'bx;
      res_val <= #(T_CQ + t_res) $random(seed) & 1;
      res_tok <= #(T_CQ + t_res) token;
    end else
      q <= #(T_CQ) d;
  end
endmodule
