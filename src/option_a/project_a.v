// SPDX-License-Identifier: Apache-2.0
`default_nettype none

module tt_um_edge_ai_accelerator_a (
    input wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input wire ena,
    input wire clk,
    input wire rst_n
);
    wire cmd_ready, busy, result_valid;
    wire issue, accumulate, clear_acc;
    wire act_write_en, weight_write_en;
    wire [2:0] act_write_bank, act_read_bank0, act_read_bank1, active_base;
    wire [3:0] act_write_offset, act_read_offset;
    wire [6:0] weight_write_addr, weight_count;
    wire [5:0] weight_pair_index, act_count;
    wire [4:0] refill_count;
    wire [1:0] compute_context, read_context;
    wire rotation;
    wire signed [7:0] act0, act1, weight0, weight1;
    wire signed [31:0] acc00, acc01, acc10, acc11;

    // Fixed pin directions match the fallback. Deselection masks acceptance,
    // while accepted MAC work continues on the single clock through drain.
    assign uio_out = {1'b0, result_valid, busy, (ena && cmd_ready), 4'b0000};
    assign uio_oe = 8'h70;

    // Control owns validity, counts and mapping; the stores below own payload.
    controller_a control (
        .clk(clk), .reset(!rst_n), .cmd_valid(ena && uio_in[3]),
        .cmd_opcode(uio_in[2:0]), .cmd_data(ui_in), .cmd_ready(cmd_ready),
        .busy(busy), .result_valid(result_valid), .result_data(uo_out),
        .act_write_en(act_write_en), .act_write_bank(act_write_bank), .act_write_offset(act_write_offset),
        .weight_write_en(weight_write_en), .weight_write_addr(weight_write_addr),
        .act_read_bank0(act_read_bank0), .act_read_bank1(act_read_bank1), .act_read_offset(act_read_offset),
        .weight_pair_index(weight_pair_index), .issue(issue), .accumulate(accumulate), .clear_acc(clear_acc),
        .compute_context(compute_context), .read_context(read_context), .active_base(active_base),
        .act_count(act_count), .refill_count(refill_count), .weight_count(weight_count), .rotation(rotation),
        .acc00(acc00), .acc01(acc01), .acc10(acc10), .acc11(acc11)
    );

    // The shared input bus writes at most one store on an accepted edge.
    activation_buffer_a activations (
        .clk(clk), .write_en(act_write_en), .write_bank(act_write_bank), .write_offset(act_write_offset),
        .write_data(ui_in), .read_bank0(act_read_bank0), .read_bank1(act_read_bank1),
        .read_offset(act_read_offset), .act0(act0), .act1(act1)
    );
    weight_buffer weights (
        .clk(clk), .write_en(weight_write_en), .write_addr(weight_write_addr), .write_data(ui_in),
        .pair_index(weight_pair_index), .weight0(weight0), .weight1(weight1)
    );
    // Signed operand wires preserve INT8 interpretation at the multiply stage.
    mac_array_a macs (
        .clk(clk), .issue(issue), .accumulate(accumulate), .clear_acc(clear_acc),
        .compute_context(compute_context), .read_context(read_context),
        .act0(act0), .act1(act1), .weight0(weight0), .weight1(weight1),
        .acc00(acc00), .acc01(acc01), .acc10(acc10), .acc11(acc11)
    );

    wire _unused = &{uio_in[7:4], active_base, act_count, refill_count,
                     weight_count, rotation, 1'b0};
endmodule
