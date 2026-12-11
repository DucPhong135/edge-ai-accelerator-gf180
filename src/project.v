`default_nettype none

module tt_um_ducphong135_ternary_dot (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input  wire       ena,
    input  wire       clk,
    input  wire       rst_n
);

    wire [1:0] weight_code = uio_in[1:0];
    wire valid_term       = uio_in[2];
    wire clear_sum        = uio_in[3];
    wire select_high_byte = uio_in[4];

    // Extend before subtraction so that subtracting -128 adds +128.
    wire signed [15:0] activation = {{8{ui_in[7]}}, ui_in};
    reg  signed [15:0] accumulator;

    always @(posedge clk) begin
        if (!rst_n) begin
            accumulator <= 16'sd0;
        end else if (ena) begin
            if (clear_sum) begin
                accumulator <= 16'sd0;
            end else if (valid_term) begin
                case (weight_code)
                    2'b01: accumulator <= accumulator + activation;
                    2'b10: accumulator <= accumulator - activation;
                    default: ; // Zero and reserved codes hold the sum.
                endcase
            end
        end
    end

    assign uo_out  = select_high_byte ? accumulator[15:8] : accumulator[7:0];
    assign uio_out = 8'b0;
    assign uio_oe  = 8'b0;

    wire _unused = &{1'b0, uio_in[7:5]};
endmodule

`default_nettype wire
