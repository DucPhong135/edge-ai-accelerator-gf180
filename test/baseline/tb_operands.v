// SPDX-License-Identifier: Apache-2.0

`default_nettype none
`timescale 1ns / 1ps

module tb_operands;
    reg clk;
    reg clear_operands;
    reg load_act;
    reg load_weight;
    reg advance_issue;
    reg [7:0] write_data;

    wire act_write_en;
    wire weight_write_en;
    wire [5:0] act_write_addr;
    wire [6:0] weight_write_addr;
    wire [5:0] act_count;
    wire [6:0] weight_count;
    wire [5:0] act_addr0;
    wire [5:0] act_addr1;
    wire [5:0] weight_pair_index;
    wire last_iteration;
    wire [7:0] act0;
    wire [7:0] act1;
    wire [7:0] weight0;
    wire [7:0] weight1;

    // Connect the controller and buffers as in the operand path and expose
    // their control and data signals to the Cocotb driver.
    operand_control operand_controller (
        .clk               (clk),
        .clear_operands    (clear_operands),
        .load_act          (load_act),
        .load_weight       (load_weight),
        .advance_issue     (advance_issue),
        .act_write_en      (act_write_en),
        .weight_write_en   (weight_write_en),
        .act_write_addr    (act_write_addr),
        .weight_write_addr (weight_write_addr),
        .act_count         (act_count),
        .weight_count      (weight_count),
        .act_addr0         (act_addr0),
        .act_addr1         (act_addr1),
        .weight_pair_index (weight_pair_index),
        .last_iteration    (last_iteration)
    );

    activation_buffer activations (
        .clk        (clk),
        .write_en   (act_write_en),
        .write_addr (act_write_addr),
        .write_data (write_data),
        .read_addr0 (act_addr0),
        .read_addr1 (act_addr1),
        .act0       (act0),
        .act1       (act1)
    );

    weight_buffer weights (
        .clk        (clk),
        .write_en   (weight_write_en),
        .write_addr (weight_write_addr),
        .write_data (write_data),
        .pair_index (weight_pair_index),
        .weight0    (weight0),
        .weight1    (weight1)
    );
endmodule
