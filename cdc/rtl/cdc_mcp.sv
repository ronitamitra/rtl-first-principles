// -----------------------------------------------------------------------------
// Multi-cycle path (MCP) bus crossing with acknowledge feedback, chapter 6.
//
// The data word does not pass through a synchronizer. The source holds it in
// a register, and only a 2-phase req/ack (as in cdc_handshake, chapter 5)
// crosses. The destination loads the held word after its synchronized request
// arrives, so it never samples a changing bit.
//
//   source       data_hold changes only on send_s && ready_s, and ready_s
//                stays low until the acknowledge has come back.
//   destination  avail_d is high while a word waits in data_hold.
//                READY_ACK = 0: the word is loaded on arrival (take_d ignored).
//                READY_ACK = 1: the word is loaded when the receiving logic
//                raises take_d, so the destination can stall the source.
//                The acknowledge flips on the load edge in both modes.
//                valid_d is high for the one cycle data_d is new.
//
// Both resets must assert together (2-phase handshake, chapters 5 and 8).
// Timing that STA cannot infer (chapter 9): the data_hold -> data_d paths
// need a max-delay bound below the request's synchronizer latency.
// -----------------------------------------------------------------------------
module cdc_mcp #(
  parameter int W         = 32,
  parameter int STAGES    = 2,
  parameter bit READY_ACK = 1'b0
) (
  input  wire         clk_s, rst_s_n,   // source clock and reset
  input  wire         send_s,           // send data_s, only when ready_s
  input  wire [W-1:0] data_s,
  output wire         ready_s,          // low from send until the ack returns
  input  wire         clk_d, rst_d_n,   // destination clock and reset
  output wire         avail_d,          // a word is waiting to be taken
  input  wire         take_d,           // READY_ACK = 1 only: load it now
  output reg          valid_d,          // one destination cycle per word
  output reg  [W-1:0] data_d
);
  // ---------------- source: toggle the request, hold the word until the ack
  reg  req_s;
  wire ack_s;                           // ack, synchronized into clk_s
  assign ready_s = (req_s == ack_s);

  reg [W-1:0] data_hold;
  always @(posedge clk_s or negedge rst_s_n)
    if (!rst_s_n) begin
      req_s     <= 1'b0;
      data_hold <= '0;
    end else if (send_s && ready_s) begin
      req_s     <= ~req_s;
      data_hold <= data_s;
    end

  // ---------------- destination: load once per request, then acknowledge
  wire req_d;                           // req, synchronized into clk_d
  reg  ack_d;
  assign avail_d = req_d ^ ack_d;
  wire   load_d  = avail_d & (READY_ACK ? take_d : 1'b1);

  always @(posedge clk_d or negedge rst_d_n)
    if (!rst_d_n) begin
      ack_d   <= 1'b0;
      valid_d <= 1'b0;
      data_d  <= '0;
    end else begin
      valid_d <= load_d;
      if (load_d) begin
        data_d <= data_hold;            // unsynchronized bus, stable by protocol
        ack_d  <= req_d;                // the ack leaves on the load edge
      end
    end

  // ---------------- the two crossings: only these bits are synchronized
  cdc_sync #(.STAGES(STAGES), .RESET_VAL(1'b0)) u_cdc_req (
    .clk(clk_d), .rst_n(rst_d_n), .d(req_s), .q(req_d));
  cdc_sync #(.STAGES(STAGES), .RESET_VAL(1'b0)) u_cdc_ack (
    .clk(clk_s), .rst_n(rst_s_n), .d(ack_d), .q(ack_s));
endmodule
