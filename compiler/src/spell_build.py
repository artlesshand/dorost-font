"""Build the standalone Dorost Spelling TTFs. Run from src with a pair cache directory."""
import sys,math,json,unicodedata
from collections import defaultdict
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
import uharfbuzz as hb
from compact import Layout,classes,coverage,u,single,edge,table,batches
from fragments import ALPHABET
from family import name_family
from spell_fold import subtables
from fontTools.ttLib.tables import otTables
root=Path(sys.argv[1])
style='Highlight' if '--highlight' in sys.argv else 'Underline'
chars=ALPHABET+'آأؤئإ'+'ﻻ'
C={c:i+1 for i,c in enumerate(chars)}
C['ً']=45
end=48
space=100
def codes(s):
    ids=[]
    for word in s.split():
        if ids:ids.append(space)
        ids.extend(C[c] for c in word.replace('لا','ﻻ'))
        ids[-1]+=end
    return bytes(ids)

def split_table(data):
    # MultipleSubst for one low byte of the suggestion number.
    items=sorted(data.items())
    for start in range(0,len(items),4200):
        chunk=items[start:start+4200]
        n=len(chunk)
        yield (u(1,6+8*n,n,*range(6+2*n,6+8*n,6))+
               b''.join(u(2,*seq) for gid,seq in chunk)+coverage(gid for gid,seq in chunk))

def shape(text):
    buf=hb.Buffer();buf.add_str(text)
    buf.direction='rtl';buf.script='arab';buf.language='fa'
    hb.shape(hfont,buf,{'calt':False})
    return [(g.codepoint,p.x_advance,p.x_offset,p.y_offset) for g,p in zip(buf.glyph_infos,buf.glyph_positions)]

def install(font):
    # Only the original shaping program survives. No Dorost mixed-purpose
    # rules for spacing, punctuation, Arabic letter variants or ezafe.
    base=instantiateVariableFont(TTFont('base.ttf'),{'wght':400})
    assert font.getGlyphOrder()[:len(base.getGlyphOrder())]==base.getGlyphOrder()
    font['GSUB']=base['GSUB']
    # Reserve ss02 without changing Estedad's own ss01 or language mappings.
    gsub=font['GSUB'].table
    features=gsub.FeatureList.FeatureRecord
    index=next(i for i,f in enumerate(features) if f.FeatureTag>'ss02')
    rec=otTables.FeatureRecord()
    rec.FeatureTag='ss02'
    rec.Feature=otTables.Feature()
    rec.Feature.LookupListIndex=[0]  # filled once the lookup index is known
    params=otTables.FeatureParamsStylisticSet()
    params.Version=0
    params.UINameID=font['name'].addName('Warnings only')
    rec.Feature.FeatureParams=params
    features.insert(index,rec)
    for script in gsub.ScriptList.ScriptRecord:
        systems=[script.Script.DefaultLangSys]+[l.LangSys for l in script.Script.LangSysRecord]
        for lang in systems:
            if lang is None:continue
            lang.FeatureIndex=[i+(i>=index) for i in lang.FeatureIndex]
            if index<=lang.ReqFeatureIndex<65535:lang.ReqFeatureIndex+=1
            if script.ScriptTag in ('arab','DFLT'):
                lang.FeatureIndex=sorted(lang.FeatureIndex+[index])
    layout=Layout(font);layout.flags=0x100
    # Layout.save needs the three offset arrays before their payloads.
    # Re-home these arrays without assuming a particular fontTools repacker.
    data=bytearray(layout.raw[:10])
    locations=[]
    for off,stride in [(layout.script,6),(layout.feature,6),(layout.lookups,2)]:
        count=layout.read(off)
        locations.append((len(data),off,stride,count))
        data.extend(layout.raw[off:off+2+stride*count])
    for new,old,stride,count in locations:
        for j in range(1,count+1):
            i=new+j*stride
            data[i:i+2]=u(layout.read(old+j*stride)+len(data)+old-new)
    layout.script,layout.feature,layout.lookups=(r[0] for r in locations)
    data[4:10]=u(layout.script,layout.feature,layout.lookups)
    layout.raw=bytes(data)+layout.raw
    gid=font.getGlyphID
    order=font.getGlyphOrder()
    glyphs=font['glyf']
    metrics=font['hmtx'].metrics
    def add(name,glyph,width=0):
        glyphs[name]=glyph
        metrics[name]=(width,0)
        return len(glyphs.glyphOrder)-1
    # Normalize initial, medial, final, isolated and elongated joining forms.
    forms={}
    letters=set()
    for i,g in enumerate(order[:len(base.getGlyphOrder())]):
        name=g.split('.')[0]
        if not name.startswith('uni') or len(name)!=7:continue
        cp=int(name[3:],16)
        c=unicodedata.normalize('NFKC',chr(cp))
        if 0x600<=cp<=0x6ff and unicodedata.category(chr(cp)).startswith('L') or 0xfb50<=cp<=0xfeff:
            letters.add(i)
        if c=='لا':c='ﻻ'
        if c in C and g+'.warn' in metrics:forms[i]=C[c]
    for char in chars:
        for pre,post in [('',''),('ب',''),('','ب'),('ب','ب')]:
            shaped=shape(pre+char.replace('ﻻ','لا')+post)
            if len(shaped)==len(pre)+len(post)+1:
                idx=shaped[len(post)][0]
                if order[idx]+'.warn' in metrics:forms[idx]=C[char]
    print('forms',len(forms),'missing classes',(set(C.values())-{C['ً']})-set(forms.values()),flush=True)
    letters.update(i for i,g in enumerate(base.getGlyphOrder())
                   if font['GDEF'].table.GlyphClassDef.classDefs.get(g)==3)
    letters.update(forms);letters.add(gid(font.getBestCmap()[0x200c]))
    starts={};ends={};undo={};mapping=forms.copy()
    first=defaultdict(list)
    empty=TTGlyphPen(None).glyph()
    for i,c in forms.items():
        for label,edges,cls in [('s',starts,c),('e',ends,c+end)]:
            t=add('spell.'+label+str(i),empty)
            edges[i]=t;mapping[t]=cls;undo[t]=i
        first[c].append(starts[i])
    # Give final fathatan its own end class. It is part of the
    # spelling key, never an extra letter to paint over.
    tanwin=gid(font.getBestCmap()[0x64B])
    marker=add('spell.tanwin',empty)
    mapping[marker]=C['ً']+end
    undo[marker]=tanwin
    letters.update(undo)
    mapping[gid('space')]=space
    for edges,left in [(starts,True),(ends,False)]:
        layout.add(6,edge(edges,letters,layout.add(1,[single(edges)],False),left))
    final_mark={tanwin:marker}
    layout.add(6,edge(final_mark,letters,layout.add(1,[single(final_mark)],False),False))
    def red(i):
        suffix='.left' if i in starts.values() else '.right' if i in ends.values() else '.both'
        return gid(order[undo.get(i,i)]+'.warn'+suffix)
    warn={v:red(v) for v in forms.keys()|set(starts.values())|set(ends.values())}
    mark=layout.add(1,[single(warn)],False)
    pairs=(root/'pairs').read_text().splitlines()
    phrases=json.loads((root/'phrases').read_text())
    targets=sorted(({s.split()[1] for s in pairs}|{y for _,_,y in phrases})-{'-'})
    # Zero-advance composite, visually to the left of its RTL insertion point.
    # Use the source font's actual shaped advances and mark offsets.
    answer={}
    for y in targets:
        sequence=shape(y)
        assert all(g for g,*_ in sequence),y
        scale=.53;pen=TTGlyphPen(glyphs)
        pos=-sum(adv for _,adv,*_ in sequence)
        for g,adv,dx,dy in sequence:
            pen.addComponent(order[g],(scale,0,0,scale,round((pos+dx)*scale),round(-2230+dy*scale)))
            pos+=adv
        name='answer'+str(len(answer))
        glyph=pen.glyph();idx=add(name,glyph)
        glyph.recalcBounds(glyphs)
        metrics[name]=(0,glyph.xMin)
        answer[y]=idx
    # Two substitution records encode a suggestion. First preserve the exact
    # incoming form and a page number, then expand to a note and the red form.
    radix=256
    actions={}
    low=[{} for _ in range(radix)]
    highs={}
    for k in range(math.ceil(len(targets)/radix)):
        temp={}
        for i in starts.values():
            temp[i]=add(f'spell.p{k}.{i}',empty)
        highs[k]=temp,layout.add(1,[single(temp)],False)
    assert len(glyphs.glyphOrder)<65536
    lowbase=layout.count+len(layout.blocks)
    for _ in low:layout.add(2,[],False)
    nums={y:divmod(k,radix) for k,y in enumerate(targets)}
    groups=defaultdict(list)
    def record(seq,offset,y):
        if len(seq)<3:return
        h=seq[offset]
        if h>end:return
        key=h,y,offset
        if key not in actions:
            if y=='-':actions[key]=(offset,mark)
            else:
                hi,lo=nums[y]
                temp,action=highs[hi]
                for i in first[h]:low[lo][temp[i]]=(answer[y],warn[i])
                actions[key]=(offset,action,offset,lowbase+lo)
        groups[seq[1:3]].append((seq,actions[key]))
        return actions[key]
    for x,pos,y in phrases:
        offset=len(codes(' '.join(x.split()[:pos])))+1 if pos else 0
        record(codes(x),offset,y)
    for pair in pairs:
        x,y=pair.split()
        record(codes(x),0,y)
    del pairs
    for lo,data in enumerate(low):
        assert data
        layout.blocks[lowbase+lo-layout.count][1].extend(split_table(data))
    # Route on the first three classes. Class sets inside the child
    # separate first letters, so all heads share the same tail lookup.
    routes=defaultdict(list)
    # Keep lookup offsets within 16 bits by sharing small tail buckets.
    buckets=[]
    for rows in sorted(groups.values(),key=len,reverse=True):
        if not buckets or len(rows)+len(buckets[-1])>1400:
            buckets.append([])
        buckets[-1].extend(rows)
    for rows in buckets:
        child=layout.add(5,subtables(rows,mapping,first,()),False)
        for h,c,d in sorted({seq[:3] for seq,_ in rows}):
            routes[h].append(((c,d),(0,child)))
    # Common branches first, keeping all competing phrases in the same child.
    for paths in routes.values():
        paths.sort(key=lambda row: -len(groups[row[0]]))
    layout.add(5,[table(batch,mapping,set(starts.values()),mark)
                  for batch in batches(routes,55000)])
    # Extend a first-letter warning to the rest of that word only.
    preceding=coverage(set(warn.values()))
    continuation=coverage(forms.keys()|set(ends.values()))
    layout.add(6,[u(3,1,18,1,18+len(preceding),0,1,0,mark)+preceding+continuation])
    layout.add(1,[single(undo)])
    # ss02 removes only the inserted zero-advance note, after calt.
    blank=add('note.hidden',empty)
    ids=list(answer.values())
    hide=layout.add(1,[single(dict.fromkeys(ids[i:i+16000],blank))
                       for i in range(0,len(ids),16000)],False)
    pos=layout.feature+layout.read(layout.feature+6*(index+1))
    assert layout.read(pos+2)==1 and layout.read(pos+4)==0
    layout.raw=layout.raw[:pos+4]+u(hide)+layout.raw[pos+6:]
    font.setGlyphOrder(list(glyphs.glyphOrder))
    font['maxp'].numGlyphs=len(font.getGlyphOrder())
    print('answers',len(answer),'phrases',len(phrases),'glyph count',len(font.getGlyphOrder()),'lookups',len(layout.blocks),'tables',sum(len(b) for _,b,_ in layout.blocks),flush=True)
    layout.save()
    return answer

def save(f,style):
    name_family(f,'Spelling '+style, version='1.300')
    for r in f['name'].names:
        if r.nameID in (3,5,6):
            value=r.toUnicode()
            if r.nameID==6:value=value.replace(' ','')
            r.string=value.encode(r.getEncoding())
    f['head'].fontRevision=1.300
    f['hhea'].descent=f['OS/2'].sTypoDescender=-2950
    f['OS/2'].usWinDescent=2950
    path=root/('DorostSpelling'+style+'.ttf')
    f.save(path);print(path,path.stat().st_size,flush=True)

source=Path(f'../dist/Dorost{style}.ttf')
hfont=hb.Font(hb.Face(source.read_bytes()))
font=TTFont(source,recalcTimestamp=False)
answers=install(font)
save(font,style)
(root/'answers').write_text(json.dumps(list(answers),ensure_ascii=False))
