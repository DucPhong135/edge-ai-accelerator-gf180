// SPDX-License-Identifier: Apache-2.0
`default_nettype none

module controller_a (
    // Clock and synchronous reset
    input wire clk,
    input wire reset,

    // Host command handshake
    input wire cmd_valid,
    input wire [2:0] cmd_opcode,
    input wire [7:0] cmd_data,
    output wire cmd_ready,
    output wire busy,

    // MAC pipeline and compute context
    output wire issue,
    output wire accumulate,
    output wire clear_acc,
    output reg [1:0] compute_context,

    // Activation writes, reads, and refill ownership
    output wire act_write_en,
    output wire [2:0] act_write_bank,
    output wire [3:0] act_write_offset,
    output wire [2:0] act_read_bank0,
    output wire [2:0] act_read_bank1,
    output wire [3:0] act_read_offset,
    output reg [2:0] active_base,
    output reg [5:0] act_count,
    output reg [4:0] refill_count,
    output wire rotation,

    // Weight writes and pair reads
    output wire weight_write_en,
    output wire [6:0] weight_write_addr,
    output reg [5:0] weight_pair_index,
    output reg [6:0] weight_count,

    // Accumulator selection and registered result byte
    output wire [1:0] read_context,
    input wire signed [31:0] acc00,
    input wire signed [31:0] acc01,
    input wire signed [31:0] acc10,
    input wire signed [31:0] acc11,
    output reg result_valid,
    output reg [7:0] result_data
);
    localparam [1:0] IDLE = 2'd0, COMPUTE = 2'd1, DRAIN = 2'd2;
    localparam [2:0] CLEAR = 3'd0, LOAD_ACT = 3'd1, LOAD_WEIGHT = 3'd2,
                     START = 3'd3, READ_RESULT = 3'd4, REPLACE_WEIGHT = 3'd6;
    // Counts and ownership are control state; the operand stores hold payload
    // only. The full sentinels 48, 24 and 72 fit without counter wraparound.
    reg refill_pending;

    reg [1:0] state;
    wire accept_cmd = cmd_valid && cmd_ready;
    // A pending refill retains the old full count but cannot start another
    // compute until the two new columns have actually joined the active patch.
    wire start_compute = accept_cmd && (cmd_opcode == START)
        && (cmd_data[7:4] == 4'd0) && !cmd_data[2]
        && !refill_pending && (act_count == 6'd48) && (weight_count == 7'd72);

    // Ready depends on the presented opcode during compute/drain. Idle keeps
    // the baseline handshake/no-op policy for incomplete or malformed commands.
    assign busy = !reset && (state != IDLE);
    assign cmd_ready = !reset && ((state == IDLE)
        || ((cmd_opcode == LOAD_ACT) && refill_pending && (refill_count < 5'd24)));
    assign clear_acc = reset || (accept_cmd && (cmd_opcode == CLEAR));
    // E0 only enters COMPUTE. E1..E36 issue; the prior valid product commits
    // on E2..E37, so DRAIN remains busy until the last accumulation completes.
    assign issue = !reset && (state == COMPUTE);

    // Advance the command state independently of payload bookkeeping.
    // E36 enters DRAIN, and E37 returns to IDLE as the final product commits.
    always @(posedge clk) begin
        if (clear_acc)
            state <= IDLE;
        else if (start_compute)
            state <= COMPUTE;
        else if ((state == COMPUTE) && (weight_pair_index == 6'd35))
            state <= DRAIN;
        else if (state == DRAIN)
            state <= IDLE;
    end

    reg product_valid;
    assign accumulate = !clear_acc && product_valid;

    // Delay issue by one edge to qualify accumulation of the registered product.
    always @(posedge clk) begin
        if (clear_acc)
            product_valid <= 1'b0;
        else
            product_valid <= issue;
    end

    // Capture context once at E0; command data can change throughout
    // issue/drain without redirecting any of the 36 accumulations.
    always @(posedge clk) begin
        if (clear_acc)
            compute_context <= 2'd0;
        else if (start_compute)
            compute_context <= cmd_data[1:0];
    end

    wire replace_weight = accept_cmd && (cmd_opcode == REPLACE_WEIGHT);
    assign weight_write_en = !clear_acc && accept_cmd && (cmd_opcode == LOAD_WEIGHT)
        && (weight_count < 7'd72);
    assign weight_write_addr = weight_count;

    // Explicit replacement invalidates weights immediately, preserving
    // all sums and either a full patch or an unfinished activation refill.
    always @(posedge clk) begin
        if (clear_acc || replace_weight)
            weight_count <= 7'd0;
        else if (weight_write_en)
            weight_count <= weight_count + 7'd1;
    end

    // The four active columns and two free columns share a six-bank ring.
    function [2:0] bank_plus;
        input [2:0] base;
        input [2:0] displacement;
        reg [3:0] total;
        begin
            total = {1'b0, base} + {1'b0, displacement};
            bank_plus = (total >= 4'd6) ? (total[2:0] - 3'd6) : total[2:0];
        end
    endfunction

    wire load_act = accept_cmd && (cmd_opcode == LOAD_ACT);
    assign act_write_en = !clear_acc && load_act
        && (refill_pending ? (refill_count < 5'd24) : ((state == IDLE) && (act_count < 6'd48)));
    // HWC full-load counts select column bits [3:2] and row/channel offset.
    // HWC refill counts select only base+4/base+5, protecting all active banks
    // while simultaneous reads feed the MACs. Every write uses pre-edge count.
    assign act_write_bank = refill_pending
        ? bank_plus(active_base, {2'b10, refill_count[2]}) : {1'b0, act_count[3:2]};
    assign act_write_offset = refill_pending
        ? {refill_count[4:3], refill_count[1:0]} : {act_count[5:4], act_count[1:0]};
    // Include the accepted final write, not just the old count: byte 24 may
    // land on E37 and must enable rotation on that same final-commit edge.
    wire refill_full_after_edge = (refill_count == 5'd24)
        || (act_write_en && refill_pending && (refill_count == 5'd23));
    // Early refill waits for DRAIN; late refill rotates in IDLE on its last
    // write. Clearing pending below makes this a single rotation, with the
    // overlapping columns retained in place and no extra rotation command.
    assign rotation = !clear_acc && refill_pending && refill_full_after_edge
        && ((state == DRAIN) || (state == IDLE));

    // Track the active patch and its refill together. Rotation takes priority
    // over the refill increment when the last write completes the next patch.
    always @(posedge clk) begin
        if (clear_acc) begin
            act_count <= 6'd0;
            refill_count <= 5'd0;
            refill_pending <= 1'b0;
            active_base <= 3'd0;
        end else begin
            if (act_write_en) begin
                if (refill_pending)
                    refill_count <= refill_count + 5'd1;
                else
                    act_count <= act_count + 6'd1;
            end

            if (start_compute) begin
                refill_pending <= cmd_data[3];
                refill_count <= 5'd0;
            end else if (state == DRAIN) begin
                // A clear hint requires a fresh 48-byte patch. A set hint
                // keeps pending ownership after busy falls if refill is late.
                if (!refill_pending) begin
                    act_count <= 6'd0;
                    active_base <= 3'd0;
                end
            end

            // Nonblocking writes update the final free-bank byte concurrently
            // with this mapping change; the next compute is accepted next edge.
            if (rotation) begin
                active_base <= bank_plus(active_base, 3'd2);
                refill_pending <= 1'b0;
                refill_count <= 5'd0;
                act_count <= 6'd48;
            end
        end
    end

    reg [1:0] kernel_y;
    reg [1:0] kernel_x;
    reg [1:0] input_channel;
    assign act_read_bank0 = bank_plus(active_base, {1'b0, kernel_x});
    assign act_read_bank1 = bank_plus(active_base, {1'b0, kernel_x} + 3'd1);
    assign act_read_offset = {kernel_y, input_channel};

    // Advance the convolution coordinates after the current operands are sampled.
    // The last issue holds its addresses while the FSM enters DRAIN.
    always @(posedge clk) begin
        if (clear_acc || start_compute) begin
            kernel_y <= 2'd0;
            kernel_x <= 2'd0;
            input_channel <= 2'd0;
            weight_pair_index <= 6'd0;
        end else if (state == COMPUTE) begin
            case (weight_pair_index)
                6'd35: ;
                default: begin
                    weight_pair_index <= weight_pair_index + 6'd1;
                    if (input_channel == 2'd3) begin
                        input_channel <= 2'd0;
                        if (kernel_x == 2'd2) begin
                            kernel_x <= 2'd0;
                            kernel_y <= kernel_y + 2'd1;
                        end else begin
                            kernel_x <= kernel_x + 2'd1;
                        end
                    end else begin
                        input_channel <= input_channel + 2'd1;
                    end
                end
            endcase
        end
    end

    wire read_result = accept_cmd && (cmd_opcode == READ_RESULT)
        && !cmd_data[7] && !cmd_data[2];
    wire [4:0] byte_offset = {cmd_data[4:3], 3'b000};
    reg [31:0] selected_acc;
    assign read_context = cmd_data[1:0];

    // Select the live context's lane, then byte; no completed-result snapshot.
    always @* begin
        case (cmd_data[6:5])
            2'd0: selected_acc = acc00;
            2'd1: selected_acc = acc01;
            2'd2: selected_acc = acc10;
            2'd3: selected_acc = acc11;
            default: selected_acc = 32'd0;
        endcase
    end

    always @(posedge clk) begin
        // A read accepted at E registers its response for E..E+1. Consecutive
        // addressed reads may keep valid high; invalid reads drop it immediately.
        // Reset zeros the byte. Without a read, its held value is invalid.
        result_valid <= read_result;
        if (reset)
            result_data <= 8'd0;
        else if (read_result)
            result_data <= selected_acc[byte_offset +: 8];
    end
endmodule
