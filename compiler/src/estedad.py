"""Compile Estedad Regular outlines into Dorost's stable joined-letter slots."""
from pathlib import Path
from io import BytesIO
import re
import unicodedata as ud

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.recordingPen import DecomposingRecordingPen

SOURCE = Path('Estedad-Regular.ttf')
JOINER = '\u200d'
PERSIAN = 'اآأإءئؤابتثجچحخدذرزژسشصضطظعغفقکگلمنوهیپکیةيكى'
PUNCT = '،؛؟!.,:;«»…'

def shaper(data):
    font = hb.Font(hb.Face(data))
    def run(text, arabic=True):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.direction = 'rtl' if arabic else 'ltr'
        buf.script = 'arab' if arabic else 'latn'
        buf.language = 'fa' if arabic else 'en'
        buf.flags = hb.BufferFlags.REMOVE_DEFAULT_IGNORABLES
        hb.shape(font, buf, {'calt': False})
        return [(info.codepoint, pos.x_advance, pos.x_offset, pos.y_offset)
                for info, pos in zip(buf.glyph_infos, buf.glyph_positions)]
    return run

def hairline(width, trough, em):
    """Align the boundaries of adjacent marked glyphs on one baseline."""
    pen = TTGlyphPen(None)
    thickness = round(.045*em)
    pen.moveTo((0,trough))
    pen.lineTo((width,trough))
    pen.lineTo((width,trough-thickness))
    pen.lineTo((0,trough-thickness))
    pen.closePath()
    return pen.glyph()

def specimens(base, source, run):
    """Resolve isolated and joining forms through the actual shaping engine."""
    items={}
    cmap=source.getBestCmap()
    for c,g in base.getBestCmap().items():
        if c not in cmap or not base['hmtx'][g][0]:continue
        if (0x21<=c<=0x024f or 0x2000<=c<=0x206f or 0x600<=c<=0x6ff) and not ud.category(chr(c)).startswith(('M','C','Z')):
            items[g]=(chr(c),False)
    for c in range(0x600,0x700):
        if c not in cmap or c not in base.getBestCmap() or not ud.category(chr(c)).startswith('L'):continue
        for l,r in (('',''),(JOINER,''),('',JOINER),(JOINER,JOINER)):
            s=l+chr(c)+r
            shaped=run(s)
            if len(shaped)==1:
                name=base.getGlyphName(shaped[0][0])
                if name!='.notdef':items.setdefault(name,(s,True))
    for s in ['لا','لآ','لأ','لإ','الله','ﷲ']:
        for l in ['',JOINER]:
            shaped=run(l+s)
            if len(shaped)==1 and shaped[0][0]:
                items[base.getGlyphName(shaped[0][0])]=(l+s,True)
    for name,(s,arabic) in list(items.items()):
        if ud.category(s[0]).startswith('L') and 0x600<=ord(s[0])<=0x6ff:
            items[name]=(s,True)
    for name in base.getGlyphOrder():
        root=re.sub(r'\.(long\d*|compact|locl|tnum)(\..*)?$','',name)
        if root in items and not name.endswith(('.warn','.wave')) and '.edge' not in name:
            items[name]=items[root]
    for c in PERSIAN:
        for l,r in (('',''),(JOINER,''),('',JOINER),(JOINER,JOINER)):
            for gid,*_ in run(l+c+r):
                assert base.getGlyphName(gid) in items,(c,base.getGlyphName(gid))
    return items

from colors import SUFFIXES

def apply(f):
    src=TTFont(SOURCE)
    native=shaper(SOURCE.read_bytes())
    stream=BytesIO()
    f.save(stream)
    items=specimens(f,src,shaper(stream.getvalue()))
    glyf=f['glyf']
    metrics=f['hmtx'].metrics
    em=f['head'].unitsPerEm
    scale=em/src['head'].unitsPerEm
    outlines=src.getGlyphSet()
    digit_width=max(src['hmtx'][src.getBestCmap()[cp]][0] for cp in range(0x6f0,0x6fa))
    old={}
    cache={}
    def replace(name,g,width):
        g.recalcBounds(glyf)
        glyf[name]=g
        metrics[name]=(width,getattr(g,'xMin',0))
    for name,(s,arabic) in items.items():
        seq=native(s,arabic)
        if not seq or any(not gid for gid,*_ in seq):continue
        # Longer joining strokes leave room for two- and three-dot groups.
        # Move the dots with the tooth, never insert tracking within Arabic.
        for j,(gid,adv,dx,dy) in enumerate(seq):
            stem=src.getGlyphName(gid)
            if stem not in ('uni066E.init','uni066E.medi'):continue
            if not any('dot' in src.getGlyphName(v[0]) for v in seq):continue
            variant=stem+('.Extended_3' if '.long' in name else '.Extended_1')
            extra=src['hmtx'][variant][0]-adv
            seq[j]=(src.getGlyphID(variant),adv+extra,dx,dy)
            for k,(mark,w,mx,my) in enumerate(seq):
                if not w:seq[k]=(mark,w,mx+extra,my)
        width=sum(row[1] for row in seq)
        if not width:continue
        text=s.strip(JOINER)
        pad=16 if text in PUNCT else 0
        # Keep decimal columns aligned without scaling the digit contours.
        if len(text)==1 and 0x6f0<=ord(text)<=0x6f9:
            pad=max(0,(digit_width-width)/2)
        pen=TTGlyphPen(None)
        x=0
        for gid,adv,dx,dy in seq:
            g=src.getGlyphName(gid)
            if g not in cache:
                rec=DecomposingRecordingPen(outlines)
                outlines[g].draw(rec)
                cache[g]=rec
            # Reinforce the separate dot contours at reading sizes.
            z=1.045 if 'dot' in g.lower() and adv==0 and arabic else 1
            shape=src['glyf'][g]
            cx=(shape.xMin+shape.xMax)/2 if z!=1 else 0
            cy=(shape.yMin+shape.yMax)/2 if z!=1 else 0
            transform=(scale*z,0,0,scale*z,scale*(x+dx+pad+cx*(1-z)),scale*(dy+cy*(1-z)))
            cache[g].replay(TransformPen(pen,transform))
            x+=adv
        result=pen.glyph()
        if result.numberOfContours==0:continue
        old[name]=(metrics[name][0],glyf[name].yMin,glyf[name].yMax)
        replace(name,result,round((width+2*pad)*scale))
    for c in (32,160):
        if c in f.getBestCmap():metrics[f.getBestCmap()[c]]=(round(.255*em),0)
    # Center Estedad's vowel marks on the existing GPOS attachment points.
    for c in range(0x64b,0x660):
        g=f.getBestCmap().get(c)
        mark=src.getBestCmap().get(c)
        if not g or not mark or metrics[g][0]:continue
        a,b=glyf[g],src['glyf'][mark]
        if not a.numberOfContours or not b.numberOfContours:continue
        dx=(a.xMin+a.xMax-scale*(b.xMin+b.xMax))/2
        dy=(a.yMin+a.yMax-scale*(b.yMin+b.yMax))/2
        pen=TTGlyphPen(None)
        rec=DecomposingRecordingPen(outlines)
        outlines[mark].draw(rec)
        rec.replay(TransformPen(pen,(scale,0,0,scale,dx,dy)))
        replace(g,pen.glyph(),0)
    # Adapt the baseline font's mark anchors to the new ink and advance.
    for lookup in f['GPOS'].table.LookupList.Lookup:
        if lookup.LookupType!=4:continue
        for st in lookup.SubTable:
            for name,rec in zip(st.BaseCoverage.glyphs,st.BaseArray.BaseRecord):
                if name not in old:continue
                w,lo,hi=old[name]
                for anchor in rec.BaseAnchor:
                    if anchor is None:continue
                    anchor.XCoordinate=round(anchor.XCoordinate*metrics[name][0]/w)
                    if anchor.YCoordinate>hi:anchor.YCoordinate+=glyf[name].yMax-hi
                    elif anchor.YCoordinate<lo:anchor.YCoordinate+=glyf[name].yMin-lo
    # Rebuild both color layers and monochrome composites with matching widths.
    trough=-round(.535*em)

    for name in f.getGlyphOrder():
        if not name.endswith('.warn'):continue
        if name.endswith(SUFFIXES[1:]):
            base=name.rsplit('.',2)[0]
            glyf[name]=glyf[base+'.warn']
            metrics[name]=metrics[base+'.warn']
            continue
        base=name[:-5]
        assert base in old or base=='space'
        line=base+'.wave'
        w=metrics[base][0]
        assert w>0
        replace(line,hairline(w,trough,em),w)
        pen=TTGlyphPen(f.getGlyphSet())
        for layer in (base,line):pen.addComponent(layer,(1,0,0,1,0,0))
        replace(name,pen.glyph(),w)
    f['hhea'].descent=f['OS/2'].sTypoDescender=-1244
    f['OS/2'].usWinDescent=max(f['OS/2'].usWinDescent,1244)
    for r in f['name'].names:
        label={0:f['name'].getDebugName(0).split('\n')[0]+'\n'+src['name'].getDebugName(0),
               3:'Dorost Regular 3.702',5:'Version 3.702',8:'Dorost',
               9:'Amin Abedi, Saber Rastikerdar and Dorost contributors',
               10:'Estedad Regular 8.5 adapted for Persian proofreading with Dorost OpenType rules.'}.get(r.nameID)
        if label:r.string=label.encode(r.getEncoding())
    f['head'].fontRevision=3.702
    print('Estedad slots',len(old),'mark baseline',trough,'units',em,flush=True)
    return f

def position_warnings(f):
    """Mirror the base glyph's Persian positioning on the warning alternate."""
    order=set(f.getGlyphOrder())
    def extend(cov,records=None):
        for i,g in enumerate(cov.glyphs[:]):
            for suffix in SUFFIXES:
                if g+suffix not in order:continue
                cov.glyphs.append(g+suffix)
                if records is not None:records.append(records[i])
        if records is None:
            cov.glyphs.sort(key=f.getGlyphID)
        else:
            pairs=sorted(zip(cov.glyphs,records),key=lambda x:f.getGlyphID(x[0]))
            cov.glyphs[:],records[:]=zip(*pairs)
    for lookup in f['GPOS'].table.LookupList.Lookup:
        for st in lookup.SubTable:
            if lookup.LookupType==1:
                extend(st.Coverage,st.Value if st.Format==2 else None)
                if st.Format==2:st.ValueCount=len(st.Value)
            elif lookup.LookupType==8 and st.Format==3:
                for cov in st.BacktrackCoverage+st.InputCoverage+st.LookAheadCoverage:
                    extend(cov)
            elif lookup.LookupType==4:
                extend(st.BaseCoverage,st.BaseArray.BaseRecord)
                st.BaseArray.BaseCount=len(st.BaseArray.BaseRecord)
