// -----------------------------------------------------------------------------
// One synchronizer stage. Every cdc_sync stage is this module and nothing else,
// so it can be swapped for the library synchronizer cell (synthesis) or for the
// metastability model in cdc/tb/cdc_sync_ff_model.sv (simulation) by file list.
// -----------------------------------------------------------------------------
module cdc_sync_ff #(
  parameter bit RESET_VAL = 1'b0
) (
  input  wire clk,
  input  wire rst_n,   // asynchronous assert, from the destination reset synchronizer
  input  wire d,
  output reg  q
);
  always @(posedge clk or negedge rst_n)
    if (!rst_n) q <= RESET_VAL;
    else        q <= d;
endmodule
