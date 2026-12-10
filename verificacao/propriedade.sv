module propriedade(input a, input b);
    wire y;
    circuito dut(.a(a), .b(b), .y(y));

    always @* assert (y == (a != b));
endmodule
