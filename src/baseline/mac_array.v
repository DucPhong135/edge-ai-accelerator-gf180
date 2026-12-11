// SPDX-License-Identifier: Apache-2.0

`default_nettype none

module mac_array (
    input  wire               clk,
    input  wire               issue,
    input  wire               accumulate,
    input  wire               clear_acc,
    input  wire signed [7:0]  act0,
    input  wire signed [7:0]  act1,
    input  wire signed [7:0]  weight0,
    input  wire signed [7:0]  weight1,
    output wire signed [31:0] acc00,
    output wire signed [31:0] acc01,
    output wire signed [31:0] acc10,
    output wire signed [31:0] acc11
);
    // Each position shares an activation, and each output channel shares a weight.
    // All four lanes step together under the shared control strobes.
    mac_pe pe00 (
        .clk        (clk),
        .issue      (issue),
        .accumulate (accumulate),
        .clear_acc  (clear_acc),
        .act        (act0),
        .weight     (weight0),
        .acc        (acc00)
    );

    mac_pe pe01 (
        .clk        (clk),
        .issue      (issue),
        .accumulate (accumulate),
        .clear_acc  (clear_acc),
        .act        (act0),
        .weight     (weight1),
        .acc        (acc01)
    );

    mac_pe pe10 (
        .clk        (clk),
        .issue      (issue),
        .accumulate (accumulate),
        .clear_acc  (clear_acc),
        .act        (act1),
        .weight     (weight0),
        .acc        (acc10)
    );

    mac_pe pe11 (
        .clk        (clk),
        .issue      (issue),
        .accumulate (accumulate),
        .clear_acc  (clear_acc),
        .act        (act1),
        .weight     (weight1),
        .acc        (acc11)
    );
endmodule
