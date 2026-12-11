// SPDX-License-Identifier: Apache-2.0

`default_nettype none

module weight_buffer (
    input  wire       clk,
    input  wire       write_en,
    input  wire [6:0] write_addr,
    input  wire [7:0] write_data,
    input  wire [5:0] pair_index,
    output wire [7:0] weight0,
    output wire [7:0] weight1
);
    reg [15:0] weight_pairs [0:35];

    // A qualified byte write updates one half of the addressed weight pair.
    always @(posedge clk) begin
        if (write_en) begin
            if (write_addr[0])
                weight_pairs[write_addr[6:1]][15:8] <= write_data;
            else
                weight_pairs[write_addr[6:1]][7:0] <= write_data;
        end
    end

    // Read both halves together. The even byte supplies output channel zero.
    assign {weight1, weight0} = weight_pairs[pair_index];
endmodule
