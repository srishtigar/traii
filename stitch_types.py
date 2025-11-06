# stitch_types.py
"""
Defines Wilcom stitch color mappings.
"""

WILCOM_STITCH_COLORS = {
    "Run Stitch": ("green", (0, 255, 0)),
    "Triple Run": ("orange", (255, 165, 0)),
    "Backstitch": ("red", (255, 0, 0)),
    "Stem Stitch": ("yellow", (255, 255, 0)),
    "Triple Stem Stitch": ("cyan", (0, 255, 255)),
    "Input C (Satin)": ("magenta", (255, 0, 255)),
    "Star Fill": ("green-dark", (0, 200, 0)),
    "Tatami Fill": ("brown", (100, 60, 0)),
    "Satin Fill": ("darkviolet", (200, 0, 200)),
    "Shading Stitch": ("darkred", (139, 0, 0)),
    #"Shading Stitch": ("gold", (255, 215, 0)),
    "Contour Stitch": ("royalblue", (50, 50, 255)),
    "Straight Fill": ("orange", (255, 165, 0)),
    "Offset Fill": ("blue", (0, 0, 255)),
    "Cross Stitch": ("springgreen", (0, 255, 128)),
    "Sandwich Stitch": ("purple", (128, 0, 128)),
    "Coil Stitch": ("teal", (0, 200, 200)),
    "Cording Branch Stitch": ("hotpink", (255, 105, 180)),
    "Spiral Stitch": ("green2", (0, 255, 0)),
    "3 & 5 Sequence Stitch": ("gray", (128, 128, 128)),
    "Paghadi Stitch": ("sienna", (180, 100, 0)),
    "E-Stitch": ("hotpink2", (255, 105, 180)),
}

STITCH_TYPES = list(WILCOM_STITCH_COLORS.keys())
