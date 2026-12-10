module circuito(input a, input b, output y);
    XOR u_xor(.I0(a), .I1(b), .O(y));
endmodule
