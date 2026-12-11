// SPDX-License-Identifier: Apache-2.0
`default_nettype none

module mac_array_a (
    input wire clk,
    input wire issue,
    input wire accumulate,
    input wire clear_acc,
    input wire [1:0] compute_context,
    input wire [1:0] read_context,
    input wire signed [7:0] act0,
    input wire signed [7:0] act1,
    input wire signed [7:0] weight0,
    input wire signed [7:0] weight1,
    output wire signed [31:0] acc00,
    output wire signed [31:0] acc01,
    output wire signed [31:0] acc10,
    output wire signed [31:0] acc11
);
    // Broadcast activations across output channels and weights across positions.
    // These four PEs retain spatial-first, channel-second readout lane order.
    mac_pe_a pe00 (.clk(clk), .issue(issue), .accumulate(accumulate), .clear_acc(clear_acc),
        .compute_context(compute_context), .read_context(read_context),
        .act(act0), .weight(weight0), .read_acc(acc00));
    mac_pe_a pe01 (.clk(clk), .issue(issue), .accumulate(accumulate), .clear_acc(clear_acc),
        .compute_context(compute_context), .read_context(read_context),
        .act(act0), .weight(weight1), .read_acc(acc01));
    mac_pe_a pe10 (.clk(clk), .issue(issue), .accumulate(accumulate), .clear_acc(clear_acc),
        .compute_context(compute_context), .read_context(read_context),
        .act(act1), .weight(weight0), .read_acc(acc10));
    mac_pe_a pe11 (.clk(clk), .issue(issue), .accumulate(accumulate), .clear_acc(clear_acc),
        .compute_context(compute_context), .read_context(read_context),
        .act(act1), .weight(weight1), .read_acc(acc11));
endmodule
