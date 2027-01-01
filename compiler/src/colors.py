"""COLR v0 keeps the text in the foreground color and tints only the warning mark."""
from fontTools.colorLib.builder import buildCPAL

PALETTE = ('D51D61','EC5435','2556EE','873DCE')
SUFFIXES = ('.warn','.spacing.warn','.ezafe.warn')

def palette():
    return buildCPAL([[tuple(bytes.fromhex(code)[i]/255 for i in range(3))+(1.,)
                       for code in PALETTE]])

def spacing_error(source, correction):
    # Space, ZWNJ and fused word forms all use coral when letters agree.
    def letters(s):
        return s.replace(' ','').replace('\u200c','')
    # In contracted به phrases the omitted ه belongs to the boundary.
    if correction.startswith(('به ','به‌')) and source=='ب'+letters(correction[3:]):
        return True
    return letters(source)==letters(correction)
