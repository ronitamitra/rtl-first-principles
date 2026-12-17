// -----------------------------------------------------------------------------
// Gray-coded value crossing, chapter 6.
//
// For a binary value that changes by at most +1 or -1 per source cycle (a
// counter or a FIFO pointer). The source registers the Gray code of bin_s, so
// exactly one crossing bit changes per step. Each bit then has its own
// cdc_sync: a sample taken mid-change resolves to the old or the new value,
// both of which the source really held. The destination converts back.
//
//  - bin_s must step by at most 1 per clk_s cycle. A step of 2 changes two
//    Gray bits, and the destination can read a value that was never held.
//  - The Gray register is the launching flop: no logic between it and the
//    synchronizers (chapter 4).
//  - Bit-to-bit skew on the Gray bus must stay below one source period
//    (max-delay and skew constraint, chapter 9).
// -----------------------------------------------------------------------------
module cdc_gray_sync #(
  parameter int W      = 8,
  parameter int STAGES = 2
) (
  input  wire         clk_s, rst_s_n,
  input  wire [W-1:0] bin_s,          // binary, +-1 per cycle at most
  input  wire         clk_d, rst_d_n,
  output wire [W-1:0] bin_d           // binary, STAGES + 1 to STAGES + 2 cycles late
);
  // ---------------- source: register the Gray code
  reg [W-1:0] gray_s;
  always @(posedge clk_s or negedge rst_s_n)
    if (!rst_s_n) gray_s <= '0;
    else          gray_s <= bin_s ^ (bin_s >> 1);

  // ---------------- crossing: one synchronizer per bit is safe only for Gray
  wire [W-1:0] gray_d;
  genvar i;
  generate
    for (i = 0; i < W; i = i + 1) begin : g_bit
      cdc_sync #(.STAGES(STAGES), .RESET_VAL(1'b0)) u_cdc_gray (
        .clk(clk_d), .rst_n(rst_d_n), .d(gray_s[i]), .q(gray_d[i]));
    end
  endgenerate

  // ---------------- destination: Gray to binary, bin[i] = XOR of gray[W-1:i]
  generate
    for (i = 0; i < W; i = i + 1) begin : g_g2b
      assign bin_d[i] = ^(gray_d >> i);
    end
  endgenerate
endmodule
