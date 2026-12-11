// SPDX-License-Identifier: Apache-2.0
`default_nettype none

module mac_pe_a (
    input wire clk,
    input wire issue,
    input wire accumulate,
    input wire clear_acc,
    input wire [1:0] compute_context,
    input wire [1:0] read_context,
    input wire signed [7:0] act,
    input wire signed [7:0] weight,
    output wire signed [31:0] read_acc
);
    // Four directly selected sums share one adder and one signed product stage.
    // The controller holds compute_context from E0 through the E37 commit.
    reg signed [15:0] registered_product;
    reg signed [31:0] sums [0:3];
    wire signed [31:0] extended_product = {{16{registered_product[15]}}, registered_product};
    integer context_index;

    // Read selection is independent of compute ownership; reads are idle-only.
    assign read_acc = sums[read_context];

    always @(posedge clk) begin
        // Clear all contexts together. Product bits can remain stale because
        // the controller clears their validity before another commit is possible.
        if (clear_acc) begin
            for (context_index = 0; context_index < 4; context_index = context_index + 1)
                sums[context_index] <= 32'sd0;
        end else begin
            // On a shared edge, nonblocking assignments capture a new product
            // while the adder consumes the product registered on the prior edge.
            if (issue)
                registered_product <= act * weight;
            if (accumulate)
                sums[compute_context] <= sums[compute_context] + extended_product;
        end
    end
endmodule
