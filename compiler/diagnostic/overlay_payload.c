/* Self-contained, PC-relative native overlay. */
unsigned overlay(unsigned x){return ((x ^ 0x7601U)+0x1234U);}
