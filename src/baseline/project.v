// SPDX-License-Identifier: Apache-2.0

`default_nettype none

module tt_um_edge_ai_accelerator (
    input  wire [7:0] ui_in,    // Dedicated inputs
    output wire [7:0] uo_out,   // Dedicated outputs
    input  wire [7:0] uio_in,   // IOs: Input path
    output wire [7:0] uio_out,  // IOs: Output path
    output wire [7:0] uio_oe,   // IOs: Enable path (active high: 0=input, 1=output)
    input  wire       ena,
    input  wire       clk,      // clock
    input  wire       rst_n     // reset_n - low to reset
);

    wire cmd_ready;
    wire busy;
    wire result_valid;
    wire act_write_en;
    wire weight_write_en;
    wire [5:0] act_write_addr;
    wire [6:0] weight_write_addr;
    wire [5:0] act_addr0;
    wire [5:0] act_addr1;
    wire [5:0] weight_pair_index;
    wire issue;
    wire accumulate;
    wire clear_acc;
    wire signed [7:0] act0;
    wire signed [7:0] act1;
    wire signed [7:0] weight0;
    wire signed [7:0] weight1;
    wire signed [31:0] acc00;
    wire signed [31:0] acc01;
    wire signed [31:0] acc10;
    wire signed [31:0] acc11;

    // Only ready, busy, and result valid drive bidirectional pins.
    // Deselection blocks new commands while accepted work follows the same clock.
    assign uio_out = {1'b0, result_valid, busy, (ena && cmd_ready), 4'b0000};
    assign uio_oe = 8'h70;

    // Translate pad signals into the dense controller's synchronous interface.
    controller control (
        .clk               (clk),
        .reset             (!rst_n),
        .cmd_valid         (ena && uio_in[3]),
        .cmd_opcode        (uio_in[2:0]),
        .cmd_ready         (cmd_ready),
        .busy              (busy),
        .result_valid      (result_valid),
        .result_data       (uo_out),
        .act_write_en      (act_write_en),
        .weight_write_en   (weight_write_en),
        .act_write_addr    (act_write_addr),
        .weight_write_addr (weight_write_addr),
        .act_addr0         (act_addr0),
        .act_addr1         (act_addr1),
        .weight_pair_index (weight_pair_index),
        .issue             (issue),
        .accumulate        (accumulate),
        .clear_acc         (clear_acc),
        .acc00             (acc00),
        .acc01             (acc01),
        .acc10             (acc10),
        .acc11             (acc11)
    );

    // The qualified write enables select which buffer captures the shared byte.
    activation_buffer activations (
        .clk        (clk),
        .write_en   (act_write_en),
        .write_addr (act_write_addr),
        .write_data (ui_in),
        .read_addr0 (act_addr0),
        .read_addr1 (act_addr1),
        .act0       (act0),
        .act1       (act1)
    );

    weight_buffer weights (
        .clk        (clk),
        .write_en   (weight_write_en),
        .write_addr (weight_write_addr),
        .write_data (ui_in),
        .pair_index (weight_pair_index),
        .weight0    (weight0),
        .weight1    (weight1)
    );

    // Preserve signed operand values and the accumulator lane order for readout.
    mac_array macs (
        .clk        (clk),
        .issue      (issue),
        .accumulate (accumulate),
        .clear_acc  (clear_acc),
        .act0       (act0),
        .act1       (act1),
        .weight0    (weight0),
        .weight1    (weight1),
        .acc00      (acc00),
        .acc01      (acc01),
        .acc10      (acc10),
        .acc11      (acc11)
    );

    // List all unused inputs to prevent warnings.
    wire _unused = &{uio_in[7:4], 1'b0};

endmodule
