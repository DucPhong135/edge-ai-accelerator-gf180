// SPDX-License-Identifier: Apache-2.0
`default_nettype none

module activation_buffer_a (
    input wire clk,
    input wire write_en,
    input wire [2:0] write_bank,
    input wire [3:0] write_offset,
    input wire [7:0] write_data,
    input wire [2:0] read_bank0,
    input wire [2:0] read_bank1,
    input wire [3:0] read_offset,
    output wire [7:0] act0,
    output wire [7:0] act1
);
    // Six physical 12-byte columns each provide one row/channel byte. Their
    // independent write enables permit a free-bank write alongside active reads.
    // Valid counts and bank protection belong to controller_a, so stale payload
    // needs no reset and cannot become a complete patch by itself.
    wire [47:0] column_reads;
    genvar bank;
    generate
        for (bank = 0; bank < 6; bank = bank + 1) begin: columns
            localparam [2:0] BANK_NUMBER = bank;
            reg [7:0] column_bytes [0:11];
            always @(posedge clk) begin
                if (write_en && (write_bank == BANK_NUMBER))
                    column_bytes[write_offset] <= write_data;
            end
            assign column_reads[bank*8 +: 8] = column_bytes[read_offset];
        end
    endgenerate
    // Select the two adjacent logical columns at the common row/channel offset.
    assign act0 = column_reads[{read_bank0, 3'b000} +: 8];
    assign act1 = column_reads[{read_bank1, 3'b000} +: 8];
endmodule
