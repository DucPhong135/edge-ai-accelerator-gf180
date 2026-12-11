// SPDX-License-Identifier: Apache-2.0

`default_nettype none

module controller (
    input  wire               clk,
    input  wire               reset,
    input  wire               cmd_valid,
    input  wire        [2:0]  cmd_opcode,
    output wire               cmd_ready,
    output wire               busy,
    output reg                result_valid,
    output reg         [7:0]  result_data,
    output wire               act_write_en,
    output wire               weight_write_en,
    output wire        [5:0]  act_write_addr,
    output wire        [6:0]  weight_write_addr,
    output wire        [5:0]  act_addr0,
    output wire        [5:0]  act_addr1,
    output wire        [5:0]  weight_pair_index,
    output wire               issue,
    output wire               accumulate,
    output wire               clear_acc,
    input  wire signed [31:0] acc00,
    input  wire signed [31:0] acc01,
    input  wire signed [31:0] acc10,
    input  wire signed [31:0] acc11
);
    localparam [2:0] CMD_CLEAR       = 3'b000;
    localparam [2:0] CMD_LOAD_ACT    = 3'b001;
    localparam [2:0] CMD_LOAD_WEIGHT = 3'b010;
    localparam [2:0] CMD_COMPUTE     = 3'b011;
    localparam [2:0] CMD_READ_RESULT = 3'b100;

    localparam [1:0] IDLE    = 2'd0;
    localparam [1:0] COMPUTE = 2'd1;
    localparam [1:0] DRAIN   = 2'd2;

    reg [1:0] state;
    reg product_valid;
    reg [4:0] read_count;
    reg [31:0] selected_acc;

    wire [5:0] act_count;
    wire [6:0] weight_count;
    wire last_iteration;
    wire accept_cmd;
    wire load_act;
    wire load_weight;
    wire start_compute;
    wire read_result;
    wire clear_operands;
    wire [4:0] byte_offset;

    // Decode commands from the pre-edge state. DRAIN still blocks the command
    // at E37. Returning to IDLE makes E38 the next possible acceptance edge.
    assign cmd_ready = !reset && (state == IDLE);
    assign busy = !reset && ((state == COMPUTE) || (state == DRAIN));
    assign accept_cmd = cmd_valid && cmd_ready;
    // DRAIN releases the operands and read cursor while preserving the MAC sums.
    assign clear_acc = reset || (accept_cmd && (cmd_opcode == CMD_CLEAR));
    assign clear_operands = clear_acc || (state == DRAIN);
    assign load_act = accept_cmd && (cmd_opcode == CMD_LOAD_ACT);
    assign load_weight = accept_cmd && (cmd_opcode == CMD_LOAD_WEIGHT);
    assign start_compute = accept_cmd && (cmd_opcode == CMD_COMPUTE)
                         && (act_count == 6'd48) && (weight_count == 7'd72);
    assign read_result = accept_cmd && (cmd_opcode == CMD_READ_RESULT)
                        && (read_count < 5'd16);
    // An issue captures a new product. The registered valid bit enables the
    // previous edge's product to commit, including the last product in DRAIN.
    assign issue = !reset && (state == COMPUTE);
    assign accumulate = !clear_acc && product_valid;
    assign byte_offset = {read_count[1:0], 3'b000};

    operand_control operands (
        .clk               (clk),
        .clear_operands    (clear_operands),
        .load_act          (load_act),
        .load_weight       (load_weight),
        .advance_issue     (issue),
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

    // Step the chunk state and track whether the product register can be consumed.
    always @(posedge clk) begin
        if (reset) begin
            state <= IDLE;
        end else begin
            case (state)
                IDLE: if (start_compute) state <= COMPUTE;
                COMPUTE: if (last_iteration) state <= DRAIN;
                DRAIN: state <= IDLE;
                default: state <= IDLE;
            endcase
        end

        if (clear_acc)
            product_valid <= 1'b0;
        else
            product_valid <= issue;
    end

    // Select a live accumulator in lane order using the current read cursor.
    always @* begin
        case (read_count[3:2])
            2'd0: selected_acc = acc00;
            2'd1: selected_acc = acc01;
            2'd2: selected_acc = acc10;
            2'd3: selected_acc = acc11;
            default: selected_acc = 32'd0;
        endcase
    end

    // Capture the selected byte before advancing the cursor. Count 16 disables
    // further reads. The byte holds between reads while result_valid drops low.
    always @(posedge clk) begin
        if (clear_operands)
            read_count <= 5'd0;
        else if (read_result)
            read_count <= read_count + 5'd1;

        result_valid <= read_result;
        if (reset)
            result_data <= 8'd0;
        else if (read_result)
            result_data <= selected_acc[byte_offset +: 8];
    end
endmodule

module operand_control (
    input  wire       clk,
    input  wire       clear_operands,
    input  wire       load_act,
    input  wire       load_weight,
    input  wire       advance_issue,
    output wire       act_write_en,
    output wire       weight_write_en,
    output wire [5:0] act_write_addr,
    output wire [6:0] weight_write_addr,
    output reg  [5:0] act_count,
    output reg  [6:0] weight_count,
    output reg  [5:0] act_addr0,
    output wire [5:0] act_addr1,
    output reg  [5:0] weight_pair_index,
    output wire       last_iteration
);
    // This controller owns both counts. Each qualified write uses the pre-edge
    // count as its byte address. Clear and the full sentinels block the write.
    assign act_write_en = !clear_operands && load_act && (act_count < 6'd48);
    assign weight_write_en = !clear_operands && load_weight && (weight_count < 7'd72);
    assign act_write_addr = act_count;
    assign weight_write_addr = weight_count;

    // Use the adjacent pixel at the current channel for the right-hand operand.
    assign act_addr1 = act_addr0 + 6'd4;
    assign last_iteration = (weight_pair_index == 6'd35);

    // Clear takes priority over count increments and read sequence advance.
    always @(posedge clk) begin
        if (clear_operands) begin
            act_count <= 6'd0;
            weight_count <= 7'd0;
            act_addr0 <= 6'd0;
            weight_pair_index <= 6'd0;
        end else begin
            if (act_write_en)
                act_count <= act_count + 6'd1;
            if (weight_write_en)
                weight_count <= weight_count + 7'd1;

            // The MAC samples the four pre-edge bytes on issue. Advance the
            // addresses after the edge, and hold iteration 35 until clear.
            if (advance_issue && !last_iteration) begin
                weight_pair_index <= weight_pair_index + 6'd1;
                // After indices 11 and 23 the left address jumps 11->16 and
                // 27->32, skipping the fourth pixel as a left window position.
                if ((weight_pair_index == 6'd11) || (weight_pair_index == 6'd23))
                    act_addr0 <= act_addr0 + 6'd5;
                else
                    act_addr0 <= act_addr0 + 6'd1;
            end
        end
    end
endmodule
