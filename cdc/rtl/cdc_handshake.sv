// -----------------------------------------------------------------------------
// Request/acknowledge handshake for single events, chapter 5.
//
// The source raises busy_s when it sends an event and keeps it
// high until the acknowledge has come back through a synchronizer. No event is
// lost for any clock ratio, including one that changes at run time (DVFS).
//
//   FOUR_PHASE = 1   req rises, ack rises, req falls, ack falls: 4 crossings
//                    per event. Every wire returns to 0 between events.
//   FOUR_PHASE = 0   req flips, ack flips to match: 2 crossings per event,
//                    about twice the event rate.
//
// The destination acknowledges automatically one cycle after it sees req,
// which is also the flop its edge detector needs. A send_s while busy_s is
// high is ignored: the source must wait.
// -----------------------------------------------------------------------------
module cdc_handshake #(
  parameter bit FOUR_PHASE = 1'b1,
  parameter int STAGES     = 2
) (
  input  wire clk_s, rst_s_n,      // source clock and reset
  input  wire send_s,              // one source cycle per event, only when !busy_s
  output wire busy_s,              // high from send until the handshake completes
  input  wire clk_d, rst_d_n,      // destination clock and reset
  output wire pulse_d              // one destination cycle per event
);
  // ---------------- source domain
  reg  req_s;
  wire ack_s;                      // ack, synchronized into clk_s
  assign busy_s = FOUR_PHASE ? (req_s | ack_s) : (req_s ^ ack_s);

  always @(posedge clk_s or negedge rst_s_n)
    if (!rst_s_n)                       req_s <= 1'b0;
    else if (FOUR_PHASE) begin
      if (send_s && !busy_s)            req_s <= 1'b1;
      else if (req_s && ack_s)          req_s <= 1'b0;   // ack seen: return to zero
    end else if (send_s && !busy_s)     req_s <= ~req_s;

  // ---------------- destination domain
  wire req_d;                      // req, synchronized into clk_d
  reg  ack_d;                      // registered copy of req_d: the acknowledge
  always @(posedge clk_d or negedge rst_d_n)
    if (!rst_d_n) ack_d <= 1'b0;
    else          ack_d <= req_d;

  assign pulse_d = FOUR_PHASE ? (req_d & ~ack_d) : (req_d ^ ack_d);

  // ---------------- the two crossings
  cdc_sync #(.STAGES(STAGES), .RESET_VAL(1'b0)) u_cdc_req (
    .clk(clk_d), .rst_n(rst_d_n), .d(req_s), .q(req_d));
  cdc_sync #(.STAGES(STAGES), .RESET_VAL(1'b0)) u_cdc_ack (
    .clk(clk_s), .rst_n(rst_s_n), .d(ack_d), .q(ack_s));
endmodule
