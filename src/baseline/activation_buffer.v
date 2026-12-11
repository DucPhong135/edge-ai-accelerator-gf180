// SPDX-License-Identifier: Apache-2.0

`default_nettype none

module activation_buffer (
    input  wire       clk,
    input  wire       write_en,
    input  wire [5:0] write_addr,
    input  wire [7:0] write_data,
    input  wire [5:0] read_addr0,
    input  wire [5:0] read_addr1,
    output wire [7:0] act0,
    output wire [7:0] act1
);
    reg [7:0] activation_bytes [0:47];

    // Store one byte at the controller's qualified address on the rising edge.
    always @(posedge clk) begin
        if (write_en)
            activation_bytes[write_addr] <= write_data;
    end

    // Present both activation bytes combinationally for the issue edge.
    assign act0 = activation_bytes[read_addr0];
    assign act1 = activation_bytes[read_addr1];
endmodule
