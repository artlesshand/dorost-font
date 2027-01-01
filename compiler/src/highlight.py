"""Build Dorost Highlight with rounded outer edges and feathered inner joins."""
from pathlib import Path
from tempfile import TemporaryDirectory
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables.C_O_L_R_ import LayerRecord
from fontTools.ttLib.tables.DefaultTable import DefaultTable
from family import name_family
from webfont import optimize
from budget import check

dist = Path(__file__).resolve().parents[1] / 'dist'
font = TTFont(dist/'DorostUnderline.ttf', recalcTimestamp=False)
name_family(font,'Highlight')
em = font['head'].unitsPerEm
top, bottom = round(.83*em), -round(.43*em)
radius = round(.112*em)
# Each adjacent glyph contributes complementary slices of the same tint.
# Eight coats at 10/255 have a combined opacity of 27.4 percent.
offsets = range(-175,176,50)
palette = font['CPAL'].palettes[0]
for i,color in enumerate(palette):
    palette[i] = color._replace(alpha=10)

def block(width, left, right, offset):
    x = offset if left else 0
    end = width + (offset if right else 0)
    a,b = (0 if left else radius),(0 if right else radius)
    key = f'bg{width}_{x}_{end}_{a}_{b}'
    if key not in font['hmtx'].metrics:
        pen = TTGlyphPen(None)
        pen.moveTo((x,bottom+a))
        pen.lineTo((x,top-a))
        if a: pen.qCurveTo((x,top),(x+a,top))
        pen.lineTo((end-b,top))
        if b: pen.qCurveTo((end,top),(end,top-b))
        pen.lineTo((end,bottom+b))
        if b: pen.qCurveTo((end,bottom),(end-b,bottom))
        pen.lineTo((x+a,bottom))
        if a: pen.qCurveTo((x,bottom),(x,bottom+a))
        pen.closePath()
        font['glyf'][key] = pen.glyph()
        font['hmtx'][key] = (width,x)
    return key

layers = font['COLR'].ColorLayers
for name,(ink,mark) in list(layers.items()):
    width = font['hmtx'][name][0]
    left = name.endswith(('.left','.both'))
    right = name.endswith(('.right','.both'))
    layers[name] = [LayerRecord(block(width,left,right,d),mark.colorID)
                    for d in offsets] + [ink]
font.setGlyphOrder(list(font["glyf"].glyphOrder))

# Keep incomplete, uncompressed or over-budget files out of downloads.
with TemporaryDirectory(dir=dist) as stage:
    import os
    for ext in (('ttf',) if os.getenv('DOROST_BASE') == 'spelling' else ('ttf','woff2')):
        source=TTFont(dist/f'DorostUnderline.{ext}')
        assert font.getGlyphOrder()[:len(source.getGlyphOrder())]==source.getGlyphOrder()
        font['GSUB']=DefaultTable('GSUB')
        font['GSUB'].data=source.getTableData('GSUB')
        out = Path(stage)/f'DorostHighlight.{ext}'
        font.flavor = None if ext=='ttf' else ext
        font.save(out)
        if ext=='woff2': optimize(out)
        check(out)

    for path in Path(stage).glob('DorostHighlight.*'):
        path.replace(dist/path.name)
