"""Pack whole-word matches as OpenType ContextSubst format 2.
Keep the 2.4 layout intact, append a temporary start/end classification,
the ordered dictionaries, a cleanup pass, and the 2.9 prefix lookup.
"""
from collections import defaultdict
from struct import pack,unpack_from
from pathlib import Path
import json
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables.otBase import OTTableReader
from fontTools.ttLib.tables.DefaultTable import DefaultTable
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fragments import ALPHABET

def u(*args):return pack('>'+str(len(args))+'H',*args)
def coverage(ids):
    ids=sorted(ids)
    # Coverage format 2 saves space on contiguous glyph runs. Preserve
    # the exact index used by parallel arrays in SingleSubst.
    ranges=[]
    for g in ids:
        if ranges and ranges[-1][1]+1==g:
            ranges[-1][1]=g
        else:
            ranges.append([g,g,0])
    if len(ranges)*3>=len(ids):
        return u(1,len(ids),*ids)
    index=0
    for r in ranges:
        r[2]=index
        index+=r[1]-r[0]+1
    return u(2,len(ranges),*(x for r in ranges for x in r))
def classes(mapping):
    spans=[]
    for gid,c in sorted(mapping.items()):
        if spans and spans[-1][1]+1==gid and spans[-1][2]==c:
            spans[-1][1]=gid
        else:spans.append([gid,gid,c])
    if spans:
        lo,hi=spans[0][0],spans[-1][1]
        if (hi-lo+1)+1 < 3*len(spans):
            return u(1,lo,hi-lo+1,*(mapping.get(i,0) for i in range(lo,hi+1)))
    return u(2,len(spans))+b''.join(u(*v) for v in spans)
def single(mapping):
    ids=sorted(mapping)
    return u(2,6+2*len(ids),len(ids),*(mapping[i] for i in ids))+coverage(ids)

def edge(inputs,letters,lookup,left):
    # First subtable consumes a non-edge unchanged. The fallback marks an edge.
    limit=coverage(letters)
    skip=u(3,int(left),*([14] if left else []),1,14+len(limit),int(not left),*([] if left else [14]),0)
    return [skip+limit+coverage(inputs),u(3,0,1,16,0,1,0,lookup)+coverage(inputs)]

class Layout:
    """Extend the pinned 2.4 ScriptList, FeatureList and LookupList in place."""
    def __init__(self,font):
        self.font=font
        self.raw=font.getTableData('GSUB')
        self.script,self.feature,self.lookups=unpack_from('>3H',self.raw,4)
        self.count=self.read(self.lookups)
        assert self.count>=3
        self.blocks=[]
        self.active=[]
        self.flags=0
    def read(self,p):return unpack_from('>H',self.raw,p)[0]
    def add(self,kind,subtables,active=True):
        # Materializing a context can register its nested lookups.
        batch=list(subtables)
        index=self.count+len(self.blocks)
        self.blocks.append((kind,batch,self.flags if kind in (5,6) else 0))
        if active:self.active.append(index)
        return index
    def save(self):
        base=self.lookups
        cut=base+2+2*self.count
        prefix=bytearray(self.raw[:cut])
        def write(p,v):prefix[p:p+2]=u(v)
        calt=self.feature+12
        assert self.raw[calt-4:calt]==b'calt'
        p=self.feature+self.read(calt)
        assert self.read(p)==0
        n=self.read(p+2)
        extra=u(0,n+len(self.active))+self.raw[p+4:p+4+2*n]+u(*self.active)
        added=len(self.blocks)
        size=2*added+len(extra)+sum(6+10*len(batch) for _,batch,_ in self.blocks)
        for start,stride in [(self.script,6),(self.feature,6),(base,2)]:
            for i in range(self.read(start)):
                off=start+stride*(i+1)
                assert start+self.read(off)>=cut
                write(off,self.read(off)+size)
        write(calt,cut+2*added-self.feature)
        write(base,self.count+added)
        headers=bytearray()
        offsets=[]
        payload=bytearray()
        locations={}
        for kind,batch,flags in self.blocks:
            pos=cut+2*added+len(extra)+len(headers)
            offsets.append(pos-base)
            first=6+2*len(batch)
            headers.extend(u(7,flags,len(batch),*(first+8*i for i in range(len(batch)))))
            for i,data in enumerate(batch):
                # Several extension lookups can point into a common page.
                page,offset=data if isinstance(data,tuple) else (data,0)
                if page not in locations:
                    locations[page]=len(self.raw)+size+len(payload)
                    payload.extend(page)
                target=locations[page]+offset
                headers.extend(pack('>HHI',1,kind,target-(pos+first+8*i)))
        packed=prefix+u(*offsets)+extra+headers
        assert len(packed)==cut+size
        t=DefaultTable('GSUB')
        t.data=bytes(packed+self.raw[cut:]+payload)
        self.font['GSUB']=t

def encode(x):
    # Coverage selects only word starts. Input classes distinguish word ends.
    ids=[]
    for i,c in enumerate(x):
        if c==' ':ids.append(65)
        else:ids.append(ALPHABET.index(c)+1+32*(i==len(x)-1 or x[i+1]==' '))
    return ids

def covered(x,patterns):
    # Earlier fragment lookups mark at least one letter in these tokens.
    # Marked glyphs have no ordinary input class, so a full match is impossible.
    for w in x.split():
        if any('^'+w[:i] in patterns for i in range(3,8)):return True
        # An earlier suffix guard can consume part of the true suffix.
        if any(w[-i:]+'$' in patterns for i in (3,4)) and not any(
            w[j:j+n]+'$' in patterns for n in (3,4) for j in range(len(w)-n)
        ):return True
        if any(w[i:i+n] in patterns for n in (4,5) for i in range(len(w)-n+1)):return True
    return False

def batches(groups,limit):
    buf=[]
    size=0
    for h,rows in sorted(groups.items()):
        for tail,i in rows:
            cost=12+2*len(tail)
            if size+cost>limit:
                yield buf
                buf=[]
                size=0
            size+=cost
            buf.append((h,tail,i))
    if buf:yield buf

def table(batch,mapping,first,warn,alias=()):
    def cls(c):return alias[0] if c in alias else c
    source={h for h,_,_ in batch}
    cd=classes({g:cls(c) for g,c in mapping.items()})
    cov=coverage(g for g in first if cls(mapping[g]) in source)
    groups=defaultdict(list)
    for h,tail,i in batch:
        groups[cls(h)].append((tuple(map(cls,tail)),i))
    count=max(groups)+1
    base=8+2*count
    sets=bytearray()
    data=bytearray()
    pointers=[0]*count
    start=base+len(cov)+len(cd)
    body=start+sum(2+2*len(v) for v in groups.values())
    shared={}
    for h,rows in sorted(groups.items()):
        ptr=start+len(sets)
        pointers[h]=ptr
        offsets=[]
        for tail,i in rows:
            key=tail,i
            if key not in shared:
                shared[key]=body+len(data)
                action=() if i is None else i if isinstance(i,tuple) else (i,warn)
                data.extend(u(len(tail)+1,bool(action),*tail,*action))
            offsets.append(shared[key]-ptr)
        sets.extend(u(len(rows),*offsets))
    result=u(2,base,base+len(cov),count,*pointers)+cov+cd+sets+data
    assert len(result)<65536
    return result

def indexed(words,web):
    # Route complete single words by the first two letters. Only strip
    # letters before the warning. Shorter buckets use a one-letter index.
    # A failed nested lookup can consume the prefix safely here because
    # only word starts are eligible and phrases have already been tried.
    buckets=defaultdict(list)
    for seq,(pos,action) in words:
        buckets[seq[:2]].append((seq,pos,action))
    routes=defaultdict(list)
    for prefix,items in sorted(buckets.items()):
        n=2 if not web and sum(pos>=2 for _,pos,_ in items)>=50 else 1
        for seq,pos,action in items:
            # A first-position warning never enters this index.
            if pos<n:
                routes[()].append((seq,(pos,action)))
            else:
                routes[prefix[:n]].append((seq[n],seq[n+1:],(pos-n,action)))
    return routes

def pages(routes,mapping,web):
    # Brotli benefits from short, predictable relative offsets. For web
    # builds keep each class set next to its records and use one level.
    write=pack_web_page if web else pack_page
    # Share the input class definition, coverage and identical suffix
    # records across a page of independent ContextSubst subtables.
    cd=classes(mapping)
    cov=coverage(g for g,v in mapping.items() if v<=64)
    limit=65000-len(cd)-len(cov)
    page=[]
    size=0
    # Only desktop pages physically share records. Charge the two-byte
    # pointer again, but charge the record body once per page.
    shared=set()
    for key,rows in sorted(routes.items()):
        rows.sort(key=lambda r:(r[0],len(r[1]),r[2],r[1]))
        chunk=[]
        cost=270
        for row in rows:
            record=row[1:]
            delta=2 if record in shared else 10+2*len(row[1])
            if size+cost+delta>limit:
                if chunk:page.append((key,chunk))
                yield from write(page,cd,cov)
                page=[]
                chunk=[]
                size=0
                cost=270
                shared.clear()
                delta=10+2*len(row[1])
            if not web:
                shared.add(record)
            chunk.append(row)
            cost+=delta
        page.append((key,chunk))
        size+=cost
    if page:yield from write(page,cd,cov)

def pack_page(page,cd,cov):
    headers=bytearray()
    sets=bytearray()
    records=bytearray()
    shared={}
    starts=[]
    end=sum(8+2*(1+rows[-1][0]) for _,rows in page)
    base=end+len(cov)+len(cd)
    body=base+sum(2*(len(rows)+len({r[0] for r in rows})) for _,rows in page)
    for key,rows in page:
        start=len(headers)
        starts.append((key,start))
        groups=defaultdict(list)
        for head,tail,action in rows:
            rule=tail,action
            if rule not in shared:
                shared[rule]=body+len(records)
                records.extend(u(1+len(tail),1,*tail,*action))
            groups[head].append(shared[rule])
        offsets=[0]*(max(groups)+1)
        for head,targets in groups.items():
            ptr=base+len(sets)
            offsets[head]=ptr-start
            sets.extend(u(len(targets),*(t-ptr for t in targets)))
        headers.extend(u(2,end-start,end+len(cov)-start,len(offsets),*offsets))
    data=bytes(headers+cov+cd+sets+records)
    assert len(data)<65536
    for key,start in starts:yield key,(data,start)

def pack_web_page(page,cd,cov):
    headers=bytearray()
    sets=bytearray()
    starts=[]
    end=sum(8+2*(1+rows[-1][0]) for _,rows in page)
    base=end+len(cov)+len(cd)
    for key,rows in page:
        start=len(headers)
        starts.append((key,start))
        groups=defaultdict(list)
        for head,tail,action in rows:
            groups[head].append(u(1+len(tail),1,*tail,*action))
        offsets=[0]*(max(groups)+1)
        for head,targets in groups.items():
            offsets[head]=base+len(sets)-start
            ptr=2+2*len(targets)
            addresses=[]
            for t in targets:
                addresses.append(ptr)
                ptr+=len(t)
            sets.extend(u(len(targets),*addresses))
            sets.extend(b''.join(targets))
        headers.extend(u(2,end-start,end+len(cov)-start,len(offsets),*offsets))
    data=bytes(headers+cov+cd+sets)
    assert len(data)<65536
    for key,start in starts:yield key,(data,start)

def dispatch(layout,routes,mapping,first,warn):
    parts=defaultdict(list)
    for key,part in pages(routes,mapping,layout.web):parts[key].append(part)
    for n in (2,1):
        entries=[]
        for key,subtables in parts.items():
            if len(key)!=n:continue
            target=layout.add(5,subtables,False)
            entries.append((key[0],key[1:]+(66,),(n,target)))
        if not entries:continue
        # At depth two the second letter needs its actual class. Use
        # explicit third letters, so no class wildcard can cross a space.
        if n==2:
            expanded=defaultdict(list)
            for h,tail,action in entries:
                for c in sorted({r[0] for r in routes[h,tail[0]]}):
                    expanded[h].append(((tail[0],c),action))
            for batch in batches(expanded,62000):
                yield table(batch,mapping,first,warn)
        else:
            wildcard={g:c if g in first or c==65 else 66 for g,c in mapping.items()}
            yield table(entries,wildcard,first,warn)

def contexts(layout,d,mapping,first,warn,patterns):
    # A 2.9 guard can also consume part of the next word. Preserve its
    # precedence if it could block a match starting on either word.
    begins={x[:i] for x in d for i in range(1,len(x)+1)}
    groups=defaultdict(list)
    for x,i in d.items():
        # '*' requires a non-final class on the last stem letter.
        # This accepts any continuation while keeping the left boundary.
        stem=x.removesuffix('*')
        h,*tail=encode(stem)
        if stem!=x:
            x=stem
            tail[-1]-=32
        if not covered(x,patterns):
            groups[h].append((tail,i))
        if ' ' in x:
            a,b=x.split()
            if a in d or b in begins:
                groups[h].append((tail[:-1]+[tail[-1]-32],None))
    # Fold rows differing only at a single letter. A merged
    # class must occur exactly once, otherwise it would admit extra words.
    # Only factor complete, space-free forms. Try the phrases first.
    # Try the warning position first, then initial and final letters.
    # The latter two often differ between inflections.
    # A class fold adds a subtable to scan even on clean prose. Limit
    # folds to groups with enough savings to justify the extra scan.
    fold_threshold=150 if layout.web else 220
    merged=[]
    for mode in ('mark','last','first','second'):
        masks=defaultdict(list)
        for h,rows in groups.items():
            for tail,i in rows:
                if i is None or 65 in tail:continue
                pos={'mark':i[0],'last':len(tail),'first':0,'second':1}[mode]
                seq=(h,*tail)
                masks[seq[:pos],seq[pos+1:],i].append((seq[pos],tail))
        choices=defaultdict(list)
        for (l,r,i),options in masks.items():
            if len(options)<2:continue
            alias=tuple(sorted(c for c,_ in options))
            if set(alias).intersection((*l,*r)):continue
            choices[alias].append((l,r,options,i))
        removed=set()
        for alias,entries in sorted(choices.items()):
            if len(entries)*(len(alias)-1)<fold_threshold:continue
            fold=defaultdict(list)
            for l,r,options,i in entries:
                head,*tail=(*l,alias[0],*r)
                fold[head].append((tail,i))
                removed.update(id(t) for _,t in options)
            for rows in fold.values():rows.sort(key=lambda t:(len(t[0]),t[1],t[0]))
            for batch in batches(fold,62000):
                merged.append(table(batch,mapping,first,warn,alias))
        for h,rows in groups.items():
            groups[h]=[r for r in rows if id(r[0]) not in removed]
    # Class rules store only the tail. Put identical tails with differing
    # initial letters in the same subtable to share their rule offsets.
    twins=defaultdict(list)
    for h,rows in groups.items():
        for tail,i in rows:
            if i is not None and 65 not in tail:
                twins[tuple(tail),i].append(h)
    repeated={key for key,v in twins.items() if len(v)>1}
    words=[]
    for h,rows in groups.items():
        groups[h]=[]
        for tail,i in rows:
            if (tuple(tail),i) in repeated:continue
            if i and i[0] and 65 not in tail:words.append(((h,*tail),i))
            else:groups[h].append((tail,i))
    routes=indexed(words,layout.web)
    for seq,i in routes.pop((),[]):groups[seq[0]].append((seq[1:],i))
    for rows in groups.values():
        rows.sort(key=lambda r:(65 not in r[0],-len(r[0]),r[1] or (0,0),r[0]))
    for batch in batches(groups,62000):
        yield table(batch,mapping,first,warn)
    pairs=[]
    size=0
    for tail,i in sorted(repeated,key=lambda t:(len(t[0]),t[1],t[0])):
        heads=twins[tail,i]
        cost=8+2*(len(tail)+len(heads))
        if size+cost>62000:
            yield table(pairs,mapping,first,warn)
            pairs=[]
            size=0
        pairs.extend((h,tail,i) for h in heads)
        size+=cost
    if pairs:yield table(pairs,mapping,first,warn)
    yield from merged
    yield from dispatch(layout,routes,mapping,first,warn)

def build(source,web=False,pack_targets=None,word=False):
    f=TTFont(source)
    layout=Layout(f)
    layout.word=word
    layout.web=web
    layout.flags=0x100
    from foundation import forms,boundaries as bounds
    order=f.getGlyphOrder()[:]
    gid=f.getGlyphID
    letters={gid(g) for g in bounds}|{gid(f.getBestCmap()[0x200c])}
    mapping={gid(g):c for g,c in forms.items()}
    ordinary=dict(mapping)
    glyphs=f['glyf']
    metrics=f['hmtx'].metrics
    restore={}
    for flag in (32,64,96):
        for g,c in sorted(forms.items(),key=lambda t:t[1]):
            name=g+'.edge'+str(flag)
            i=len(order)
            order.append(name)
            glyphs.glyphs[name]=Glyph()
            metrics[name]=(0,0)
            mapping[i]=c+flag
            restore[i]=gid(g)
    f.setGlyphOrder(order)
    f['maxp'].numGlyphs=len(order)
    width=len(forms)
    initial={i:len(order)-3*width+k for k,i in enumerate(sorted(ordinary,key=ordinary.get))}
    final={i:g+width for i,g in initial.items()}|{g:g+2*width for g in initial.values()}
    letters.update(restore)
    layout.add(6,edge(initial,letters,layout.add(1,[single(initial)],False),True))
    layout.add(6,edge(final,letters,layout.add(1,[single(final)],False),False))
    first=set(initial.values())|{g+2*width for g in initial.values()}
    mapping={g:ordinary[restore.get(g,g)]+32*(c>64) for g,c in mapping.items()}
    mapping[gid('space')]=65
    def variant(suffix):
        targets={i:gid(order[restore.get(i,i)]+suffix) for i in mapping if i!=gid('space')}
        targets[gid('space')]=gid('space.warn')
        return layout.add(1,[single(targets)],False)
    blue=variant('.spacing.warn')
    purple=variant('.ezafe.warn')
    # Keep the spelling inventory available to the independent desktop build.
    # Only boundary rules belong in the writing font.
    for name in ('edges','morphology','extend'):
        d=json.loads(Path(name+'.json').read_text())
        words=d['join'] | d['split' if name=='edges' else 'half']
        rows={w:(i,blue) for w,i in words.items()}
        index=layout.add(5,contexts(layout,rows,mapping,first,blue,{}))
        if pack_targets is not None:pack_targets.append(index)
    frames=d['frames']
    from lexical380 import spacing
    latest={}
    spacing(latest,blue)
    layout.add(5,contexts(layout,latest,mapping,first,blue,{}))
    layout.add(1,[single(restore)])
    # Prefix rules run after cleanup and mark only the last letter.
    prefixes=defaultdict(list)
    for x in sorted(frames,key=lambda x:(-len(x),x)):
        h,*tail=[ALPHABET.index(c)+1 for c in x[1:]]
        prefixes[h].append(tail)
    def prefix_tables():
        bd=classes(dict.fromkeys(letters-set(restore),1))
        cd=classes(ordinary)
        for h,tails in sorted(prefixes.items()):
            cov=coverage(i for i,c in ordinary.items() if c==h)
            for j in range(0,len(tails),1000):
                batch=tails[j:j+1000]
                rows=[u(1,1,1,0,0)]+[u(0,len(t)+1,*t,0,1,len(t),blue) for t in batch]
                off=2+2*len(rows)
                ls=[]
                for r in rows:ls.append(off);off+=len(r)
                a=12+2*(h+1)
                b=a+len(cov)
                c=b+len(bd)
                yield u(2,a,b,c,b,h+1,*([0]*h),c+len(cd))+cov+bd+cd+u(len(rows),*ls)+b''.join(rows)
    layout.add(6,prefix_tables())
    layout.flags=0  # Kasra itself is an input in the following passes.
    layout.add(1,[single({gid("kasra.terminal"):gid("uni0650")})])
    import hekasre
    hekasre.install(layout,initial,final,letters,restore,mapping,first,purple)
    layout.save()
    for r in f['name'].names:
        if r.nameID in (3,5):r.string=r.toUnicode().replace('2.4','3.0').encode(r.getEncoding())
    f['head'].fontRevision=3.0
    return f
