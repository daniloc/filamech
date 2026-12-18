"""How big the toy prints.

Shapes are drawn in design units, at the size of the first build. Every print is scaled by S on its way out.
Anything the printer has to resolve (clearances, ribs, dimples, webs) is written real(mm), so it comes out at
that many millimetres whatever S is.
"""
S = 2 / 3


def real(mm):
    return mm / S
