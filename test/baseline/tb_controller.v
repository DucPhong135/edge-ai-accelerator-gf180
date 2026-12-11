// SPDX-License-Identifier: Apache-2.0

`default_nettype none
`timescale 1ns / 1ps

module tb_controller;
    reg clk;
    reg reset;
    reg cmd_valid;
    reg [2:0] cmd_opcode;
    reg [7:0] write_data;

    wire cmd_ready;
    wire busy;
    wire result_valid;
    wire [7:0] result_data;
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

    // Connect the command controller, operand memories, and MACs without pad logic.
    controller control (
        .clk(clk),
        .reset(reset),
        .cmd_valid(cmd_valid),
        .cmd_opcode(cmd_opcode),
        .cmd_ready(cmd_ready),
        .busy(busy),
        .result_valid(result_valid),
        .result_data(result_data),
        .act_write_en(act_write_en),
        .weight_write_en(weight_write_en),
        .act_write_addr(act_write_addr),
        .weight_write_addr(weight_write_addr),
        .act_addr0(act_addr0),
        .act_addr1(act_addr1),
        .weight_pair_index(weight_pair_index),
        .issue(issue),
        .accumulate(accumulate),
        .clear_acc(clear_acc),
        .acc00(acc00),
        .acc01(acc01),
        .acc10(acc10),
        .acc11(acc11)
    );

    activation_buffer activations (
        .clk(clk),
        .write_en(act_write_en),
        .write_addr(act_write_addr),
        .write_data(write_data),
        .read_addr0(act_addr0),
        .read_addr1(act_addr1),
        .act0(act0),
        .act1(act1)
    );

    weight_buffer weights (
        .clk(clk),
        .write_en(weight_write_en),
        .write_addr(weight_write_addr),
        .write_data(write_data),
        .pair_index(weight_pair_index),
        .weight0(weight0),
        .weight1(weight1)
    );

    mac_array macs (
        .clk(clk),
        .issue(issue),
        .accumulate(accumulate),
        .clear_acc(clear_acc),
        .act0(act0),
        .act1(act1),
        .weight0(weight0),
        .weight1(weight1),
        .acc00(acc00),
        .acc01(acc01),
        .acc10(acc10),
        .acc11(acc11)
    );
endmodule
