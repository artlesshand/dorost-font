"""Rounded underlines, with square overlapping joins inside each color run."""
from collections import defaultdict
from copy import copy
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables.C_O_L_R_ import LayerRecord
from compact import Layout, coverage, single, u


def stroke(width,state,em):
    # Preserve the old optical center. A small overlap prevents raster seams.
    r=round(.038*em)
    y=-round(.55*em)
    overlap=round(.012*em)
    left=-overlap if state&1 else 0
    right=width+overlap if state&2 else width
    a=0 if state&1 else r
    b=0 if state&2 else r
    k=round(.4142*r)
    pen=TTGlyphPen(None)
    pen.moveTo((left+a,y+r))
    pen.lineTo((right-b,y+r))
    if b:
        pen.qCurveTo((right-r+k,y+r),(right,y+k),(right,y))
        pen.qCurveTo((right,y-k),(right-r+k,y-r),(right-r,y-r))
    else:pen.lineTo((right,y-r))
    pen.lineTo((left+a,y-r))
    if a:
        pen.qCurveTo((left+r-k,y-r),(left,y-k),(left,y))
        pen.qCurveTo((left,y+k),(left+r-k,y+r),(left+r,y+r))
    pen.closePath()
    return pen.glyph(),left


def prepare(font, numeric=True):
    em=font['head'].unitsPerEm
    layers = font['COLR'].ColorLayers
    groups = defaultdict(list)
    variants = {}
    classes = font['GDEF'].table.GlyphClassDef.classDefs
    # Add numeric warnings after the ordinary variants to preserve existing
    # glyph IDs. The composite below reuses the exact original numeral ink.
    digits={font.getBestCmap()[cp] for cp in range(0x664,0x667)}
    assert len(digits)==3 and not digits.intersection(
        font.getBestCmap()[cp] for cp in (*range(0x6f0,0x6fa), *range(48,58)))
    if not numeric: digits=set()
    for base in sorted(digits):
        font['hmtx'][base+'.warn']=font['hmtx'][base]
        layers[base+'.warn']=[LayerRecord(base,65535),LayerRecord(base,0)]
    for name,(ink,mark) in list(layers.items()):
        width = font['hmtx'][name][0]
        names = [name, name+'.left', name+'.right', name+'.both']
        variants[name] = names[1:]
        for state,target in enumerate(names):
            if state:
                font['glyf'][target] = copy(font['glyf'][name])
                font['hmtx'][target] = font['hmtx'][name]
                if name in classes: classes[target] = classes[name]
            line=f'line{width}.{state}'
            if line not in font['hmtx'].metrics:
                glyph,x=stroke(width,state,em)
                font['glyf'][line]=glyph
                font['hmtx'][line]=(width,x)
            layers[target]=[ink,LayerRecord(line,mark.colorID)]
            pen=TTGlyphPen(font['glyf'].glyphs)
            for component in (ink.name,line):
                pen.addComponent(component,(1,0,0,1,0,0))
            font['glyf'][target]=pen.glyph()
            font['glyf'][target].recalcBounds(font['glyf'])
            font['hmtx'][target]=(width,font['glyf'][target].xMin)
        groups['digits' if ink.name in digits else mark.colorID].append(names)

    font.setGlyphOrder(list(font["glyf"].glyphOrder))
    gid=font.getGlyphID
    def expand(cov, records=None):
        entries=[]
        for i,name in enumerate(cov.glyphs):
            for n in [name,*variants.get(name,[])]:
                entries.append((gid(n),n,i))
        entries.sort()
        cov.glyphs[:] = [n for _,n,_ in entries]
        if records is not None:
            records[:] = [records[i] for _,_,i in entries]

    # Mirror the positioning of warning glyphs for their new edge forms.
    for lookup in font['GPOS'].table.LookupList.Lookup:
        for st in lookup.SubTable:
            if lookup.LookupType==1:
                expand(st.Coverage,st.Value if st.Format==2 else None)
                if st.Format==2: st.ValueCount=len(st.Value)
            elif lookup.LookupType==8 and st.Format==3:
                for cov in st.BacktrackCoverage+st.InputCoverage+st.LookAheadCoverage:
                    expand(cov)
            elif lookup.LookupType==4:
                expand(st.BaseCoverage,st.BaseArray.BaseRecord)
                st.BaseArray.BaseCount=len(st.BaseArray.BaseRecord)

    return groups


def add_joins(font,groups):
    gid=font.getGlyphID
    layout = Layout(font)
    # Keep numbers outside the lexical passes. In particular, numeric
    # punctuation and word boundaries must see the original digit glyphs.
    digits=groups['digits']
    layout.add(1,[single({gid(names[0].removesuffix('.warn')):gid(names[0])
                          for names in digits})])
    layout.flags = 8  # Marks have zero advance and must not split a color run.
    for backward in (False,True):
        mapping = {}
        contexts = []
        for key,group in groups.items():
            # Numeric runs read left to right even within a Persian sentence.
            near,far=(2,1) if key=='digits' else (1,2)
            for names in group:
                if backward:
                    mapping[gid(names[0])] = gid(names[far])
                    mapping[gid(names[near])] = gid(names[3])
                else:
                    mapping[gid(names[0])] = gid(names[near])
            contexts.append(coverage(gid(n) for names in group for n in names))
        sub = layout.add(1,[single(mapping)],active=False)
        tables = []
        for cov in contexts:
            # ChainContextSubst format 3. Both coverage offsets share one class.
            before,after = ([18],[]) if backward else ([],[18])
            tables.append(u(3,len(before),*before,1,18,len(after),*after,1,0,sub)+cov)
        layout.add(6,tables)
    layout.save()
