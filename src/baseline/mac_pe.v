// SPDX-License-Identifier: Apache-2.0

`default_nettype none

module mac_pe (
    input  wire               clk,
    input  wire               issue,
    input  wire               accumulate,
    input  wire               clear_acc,
    input  wire signed [7:0]  act,
    input  wire signed [7:0]  weight,
    output reg  signed [31:0] acc
);
    reg signed [15:0] registered_product;
    wire signed [31:0] extended_product = {{16{registered_product[15]}}, registered_product};

    // Advance the two MAC stages unless synchronous clear takes priority.
    // Clear holds the product bits, and the controller discards pending validity.
    // On a shared issue/accumulate edge, the nonblocking assignments capture
    // the new product and add the sign-extended product from before the edge.
    always @(posedge clk) begin
        if (clear_acc) begin
            acc <= 32'sd0;
        end else begin
            if (issue)
                registered_product <= act * weight;
            if (accumulate)
                acc <= acc + extended_product;
        end
    end
endmodule
