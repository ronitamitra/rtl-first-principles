// -----------------------------------------------------------------------------
// Toggle (pulse) synchronizer, chapter 5.
//
// One source-cycle pulse in, one destination-cycle pulse out, for any clock
// ratio. The source turns each event into a level change (tog_s flips), the
// level crosses through cdc_sync, and an XOR edge detector turns each change
// back into a pulse.
//
// Limit: each tog_s level must be held for at least 1.5 destination periods,
// so events must be at least that far apart. Two events closer than that can
// flip tog_s back before the destination samples it, and both are lost.
// No back-pressure: use cdc_handshake when the source cannot guarantee spacing.
//
// Both resets must assert together (chapter 8): if only one side resets, tog_s
// and the synchronized copy disagree and the destination sees a false event.
// -----------------------------------------------------------------------------
module cdc_pulse_sync #(
  parameter int STAGES = 2
) (
  input  wire clk_s, rst_s_n,      // source clock and reset
  input  wire pulse_s,             // one source cycle per event
  input  wire clk_d, rst_d_n,      // destination clock and reset
  output wire pulse_d              // one destination cycle per event
);
  // Source: the level that crosses flips once per event
  reg tog_s;
  always @(posedge clk_s or negedge rst_s_n)
    if (!rst_s_n) tog_s <= 1'b0;
    else          tog_s <= tog_s ^ pulse_s;

  // Destination: synchronize, then detect either edge
  wire tog_d;
  reg  tog_d_q;
  cdc_sync #(.STAGES(STAGES), .RESET_VAL(1'b0)) u_cdc_tog (
    .clk(clk_d), .rst_n(rst_d_n), .d(tog_s), .q(tog_d));

  always @(posedge clk_d or negedge rst_d_n)
    if (!rst_d_n) tog_d_q <= 1'b0;
    else          tog_d_q <= tog_d;

  assign pulse_d = tog_d ^ tog_d_q;
endmodule
