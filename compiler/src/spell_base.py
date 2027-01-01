"""Recreate the drawing slots of the 3.804 base used by Spelling 1.300."""
from io import BytesIO
from fontTools.ttLib.tables._g_l_y_f import Glyph
from compact import build
from foundation import f as layer
from estedad import apply, position_warnings
from soft import prepare
from family import name_family

stream = BytesIO()
layer.save(stream)
font = build(stream)
# Preserve the legacy lam-alef and alef-madda slot numbers. spell_build
# replaces the entire writing GSUB, so no old spelling passes are needed.
order = font.getGlyphOrder()[:]
for glyph in ('uniFEFB', 'uniFEFC', 'uni0622', 'uniFE82'):
    for side in ('start', 'end'):
        slot = f'{glyph}.{side}'
        order.append(slot)
        font['glyf'].glyphs[slot] = Glyph()
        font['hmtx'].metrics[slot] = (0, 0)
font.setGlyphOrder(order)
font['maxp'].numGlyphs = len(order)
font = apply(font)
name_family(font, 'Underline', version='3.804')
for table in font['cmap'].tables:
    if table.isUnicode() and hasattr(table, 'cmap'):
        for old, cp in [(0xfed9, 0x643), (0xfeef, 0x649), (0xfef1, 0x64a)]:
            if old in table.cmap:
                table.cmap[old] = table.cmap[cp]
position_warnings(font)
prepare(font, numeric=False)
font.save('../dist/DorostUnderline.ttf')
