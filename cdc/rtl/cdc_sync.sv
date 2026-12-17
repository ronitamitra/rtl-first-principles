// -----------------------------------------------------------------------------
// N-flop level synchronizer (chapter 4).
//
//  - One bit. Never instantiate it per bit of a binary bus: bits resolve
//    independently (chapter 3). The one exception is a Gray-coded bus, where
//    only one bit changes per step (cdc_gray_sync, chapter 6). Other buses use
//    an MCP or an async FIFO (chapters 6, 7).
//  - d must come straight from a flop in the source domain (no logic).
//  - STAGES >= 2. Choose it from the MTBF budget (chapter 2, tools/mtbf.py).
//  - Nothing may sit between the stages. The instance name prefix u_cdc_ and the
//    stage names g_stage[k].u_ff let constraint scripts and CDC tools find it.
// -----------------------------------------------------------------------------
module cdc_sync #(
  parameter int STAGES    = 2,
  parameter bit RESET_VAL = 1'b0   // must equal the source flop's reset value
) (
  input  wire clk,     // destination clock
  input  wire rst_n,   // destination reset
  input  wire d,       // from a source-domain flop
  output wire q        // destination-domain level, 1 to STAGES cycles later (+1 on metastability)
);
  wire [STAGES:0] s;
  assign s[0] = d;

  genvar k;
  generate
    if (STAGES < 2) begin : g_bad
      initial $fatal(1, "cdc_sync: STAGES must be >= 2");
    end
    for (k = 0; k < STAGES; k = k + 1) begin : g_stage
      cdc_sync_ff #(.RESET_VAL(RESET_VAL)) u_ff (.clk(clk), .rst_n(rst_n), .d(s[k]), .q(s[k+1]));
    end
  endgenerate

  assign q = s[STAGES];
endmodule
