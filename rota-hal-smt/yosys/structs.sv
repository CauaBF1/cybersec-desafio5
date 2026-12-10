// Modelos RTL das portas usadas por desafio/synth.v (que faz `include "structs.sv").
// Pinos iguais aos da gate library frente2/lockdown.hgl: entradas A e B, saída Y.
module AND (input A, input B, output Y);  assign Y = A & B;    endmodule
module OR  (input A, input B, output Y);  assign Y = A | B;    endmodule
module XOR (input A, input B, output Y);  assign Y = A ^ B;    endmodule
module NAND(input A, input B, output Y);  assign Y = ~(A & B); endmodule
module NOR (input A, input B, output Y);  assign Y = ~(A | B); endmodule
module XNOR(input A, input B, output Y);  assign Y = ~(A ^ B); endmodule
