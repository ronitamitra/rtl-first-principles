// -----------------------------------------------------------------------------
// Asynchronous (dual-clock) FIFO, chapter 7.
//
// Data is written into a RAM in clk_w and read from it in clk_r. The data bus
// never passes through a synchronizer: only the two Gray-coded pointers cross,
// each through one cdc_sync per bit (one bit changes per step, chapter 6).
//
//  - DEPTH = 2**AW. Pointers are AW+1 bits: AW address bits plus a wrap bit
//    that tells a full FIFO (wrap bits differ) from an empty one (equal).
//  - Each Gray pointer is a register, so it is the launching flop of its
//    crossing (chapter 4). It is computed from the next binary value, so it
//    changes on the same edge as the binary pointer.
//  - Each side compares its own pointer with a synchronized, late copy of the
//    other. Flags are therefore late to clear but never wrong: full_w stays
//    up a few cycles after a read, empty_r a few cycles after a write.
//  - Full in Gray: the pointers differ in their top two bits, rest equal.
//  - rd_data is valid while empty_r is low (first-word fall-through).
//  - wr_level and rd_level count stored words from each side's late view:
//    wr_level is never below the truth, rd_level never above it, so a burst
//    of rd_level reads or DEPTH - wr_level writes is always safe.
//  - Constraints (chapter 9): max delay and bit-to-bit skew on both Gray
//    buses, and a max delay on the RAM-to-read-logic path, all below the
//    pointer synchronizer latency.
// -----------------------------------------------------------------------------
module cdc_async_fifo #(
  parameter int W      = 32,
  parameter int AW     = 4,          // address bits: DEPTH = 2**AW, AW >= 1
  parameter int STAGES = 2
) (
  // write domain
  input  wire         clk_w, rst_w_n,
  input  wire         wr_en,         // ignored while full_w
  input  wire [W-1:0] wr_data,
  output reg          full_w,
  output wire [AW:0]  wr_level,      // stored words, write-side view (>= true)
  // read domain
  input  wire         clk_r, rst_r_n,
  input  wire         rd_en,         // ignored while empty_r
  output wire [W-1:0] rd_data,
  output reg          empty_r,
  output wire [AW:0]  rd_level       // stored words, read-side view (<= true)
);
  localparam int        DEPTH    = 1 << AW;
  localparam logic [AW:0] FULL_XOR = 3 << (AW - 1);   // top two Gray bits differ

  reg  [W-1:0] mem [0:DEPTH-1];
  reg  [AW:0]  wbin, wgray, rbin, rgray;
  wire [AW:0]  rgray_w;              // read pointer, synchronized into clk_w
  wire [AW:0]  wgray_r;              // write pointer, synchronized into clk_r

  function automatic [AW:0] gray2bin(input [AW:0] g);
    for (int j = 0; j <= AW; j++) gray2bin[j] = ^(g >> j);
  endfunction

  // ---------------- write domain
  wire        wr_ok    = wr_en && !full_w;
  wire [AW:0] wbin_nx  = wbin + {{AW{1'b0}}, wr_ok};
  wire [AW:0] wgray_nx = wbin_nx ^ (wbin_nx >> 1);

  always @(posedge clk_w)
    if (wr_ok) mem[wbin[AW-1:0]] <= wr_data;

  always @(posedge clk_w or negedge rst_w_n)
    if (!rst_w_n) begin
      wbin <= '0; wgray <= '0; full_w <= 1'b0;
    end else begin
      wbin   <= wbin_nx;
      wgray  <= wgray_nx;                               // launches the crossing
      full_w <= (wgray_nx ^ rgray_w) == FULL_XOR;
    end

  assign wr_level = wbin - gray2bin(rgray_w);

  // ---------------- read domain
  wire        rd_ok    = rd_en && !empty_r;
  wire [AW:0] rbin_nx  = rbin + {{AW{1'b0}}, rd_ok};
  wire [AW:0] rgray_nx = rbin_nx ^ (rbin_nx >> 1);

  assign rd_data  = mem[rbin[AW-1:0]];
  assign rd_level = gray2bin(wgray_r) - rbin;

  always @(posedge clk_r or negedge rst_r_n)
    if (!rst_r_n) begin
      rbin <= '0; rgray <= '0; empty_r <= 1'b1;
    end else begin
      rbin    <= rbin_nx;
      rgray   <= rgray_nx;                              // launches the crossing
      empty_r <= rgray_nx == wgray_r;
    end

  // ---------------- crossings: each synchronizer belongs to its destination
  genvar i;
  generate
    if (AW < 1) begin : g_bad
      initial $fatal(1, "cdc_async_fifo: AW must be >= 1");
    end
    for (i = 0; i <= AW; i = i + 1) begin : g_ptr
      cdc_sync #(.STAGES(STAGES), .RESET_VAL(1'b0)) u_cdc_wgray (
        .clk(clk_r), .rst_n(rst_r_n), .d(wgray[i]), .q(wgray_r[i]));
      cdc_sync #(.STAGES(STAGES), .RESET_VAL(1'b0)) u_cdc_rgray (
        .clk(clk_w), .rst_n(rst_w_n), .d(rgray[i]), .q(rgray_w[i]));
    end
  endgenerate
endmodule
