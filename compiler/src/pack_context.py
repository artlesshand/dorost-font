"""Intern ContextSubst format 2 rules in Dorost's generated extension lookups."""
from collections import defaultdict
from itertools import groupby
from struct import unpack_from, pack_into
from fontTools.ttLib.tables.DefaultTable import DefaultTable
from compact import coverage, u


def page(rows, glyphs, cd):
    count = max(rows)+1
    cov = coverage({g for h in rows for g in glyphs[h]})
    base = 8+2*count
    sets = bytearray()
    data = bytearray()
    pointers = [0]*count
    shared = {}
    start = base+len(cov)+len(cd)
    body = start+sum(2+2*len(records) for records in rows.values())
    for h, records in sorted(rows.items()):
        ptr = pointers[h] = start+len(sets)
        offsets = []
        for record in records:
            if record not in shared:
                shared[record] = body+len(data)
                data.extend(record)
            offsets.append(shared[record]-ptr)
        sets.extend(u(len(records), *offsets))
    return u(2, base, base+len(cov), count, *pointers)+cov+cd+sets+data


def independent(records):
    # Only prefix-related inputs can both match at a single position. Keep
    # those alternatives together, in their original order, even across pages.
    tails = [r[4:2+2*int.from_bytes(r[:2],'big')] for r in records]
    keys = set(tails)
    lengths = sorted({len(t) for t in keys})
    groups = defaultdict(list)
    for t,r in zip(tails,records):
        for n in lengths:
            if t[:n] in keys:
                groups[t[:n]].append(r)
                break
    return groups.values()


def pages(rows, glyphs, cd):
    singles = defaultdict(list)
    ordered = defaultdict(list)
    for h, records in rows.items():
        for group in independent(records):
            if len(group)==1:
                singles[group[0]].append(h)
            else:
                ordered[h].extend(group)
    # Cluster common bodies, then keep private ones together by starting
    # class so that shaping skips unrelated pages via Coverage.
    def stream():
        for r,heads in sorted(singles.items()):
            if len(heads)>1:
                yield r,heads
            else:
                ordered[heads[0]].append(r)
        for h,records in sorted(ordered.items()):
            for r in records:
                yield r,(h,)
    limit = 65535-8-2*(max(rows)+1)-len(cd)-sum(6*len(gs)+2 for gs in glyphs.values())-4
    batch = defaultdict(list)
    size = 0
    for r,heads in stream():
        cost = len(r)+2*len(heads)
        if size+cost>limit:
            yield page(batch,glyphs,cd)
            batch = defaultdict(list)
            size = 0
        for h in heads:
            batch[h].append(r)
        size += cost
    if batch:
        yield page(batch,glyphs,cd)


def optimize(font, targets):
    """Repack only self-contained pages registered by the rule compiler.

    Other lookups can share data across subtable boundaries. Relocate their
    extension pointers without touching the payload or lookup indices.
    """
    if not __debug__:
        raise RuntimeError("The packing checks require Python assertions.")
    targets = tuple(targets)
    b = font.getTableData('GSUB')
    def num(p):
        return unpack_from('>H',b,p)[0]
    def array(p):
        return unpack_from(f'>{num(p)}H',b,p+2)
    def ranges(p):
        for i in range(num(p+2)):
            a,z,v = unpack_from('>HHH',b,p+4+i*6)
            for g in range(a,z+1):
                yield g,v
    ll = num(8)
    headers = [ll+x for x in array(ll)]
    refs = {}
    for i,h in enumerate(headers):
        if num(h)==7:
            for d in array(h+4):
                q = h+d
                v,k,off = unpack_from('>HHI',b,q)
                assert v==1 and q not in refs
                refs[q] = q+off
    points = sorted(set(refs.values()))
    stops = dict(zip(points,points[1:]+[len(b)]))
    assert max(refs)+8<=points[0]
    result = bytearray(b[:points[0]])
    replacements = {}
    for i in targets:
        h = headers[i]
        assert num(h)==7 and not num(h+2)&16
        qs = [h+d for d in array(h+4)]
        def definition(q):
            p = refs[q]
            assert num(q+2)==5 and num(p)==2
            c = p+num(p+4)
            assert num(c)==2
            return b[c:c+4+6*num(c+2)]
        kept = []
        for cd,items in groupby(qs,definition):
            ps = [refs[q] for q in items]
            rows = defaultdict(list)
            glyphs = {}
            for p in ps:
                c = p+num(p+4)
                mapping = dict(ranges(c))
                cov = p+num(p+2)
                ids = array(cov+2) if num(cov)==1 else [g for g,_ in ranges(cov)]
                covered = defaultdict(set)
                for g in ids:
                    covered[mapping[g]].add(g)
                end = 0
                for head,d in enumerate(array(p+6)):
                    if not d:
                        continue
                    gs = covered.pop(head,set())
                    assert glyphs.setdefault(head,gs)==gs
                    for off in array(p+d):
                        a = p+d+off
                        n,m = unpack_from('>HH',b,a)
                        z = a+2+2*n+4*m
                        rows[head].append(b[a:z])
                        end = max(end,z)
                assert not covered and end==stops[p]
            packed = list(pages(rows,glyphs,cd))
            if len(packed)>len(ps) or sum(map(len,packed))>=sum(stops[p]-p for p in ps):
                kept.extend(ps)
                continue
            for j,p in enumerate(ps):
                assert p not in replacements
                replacements[p] = packed[j] if j<len(packed) else b''
            kept.extend(ps[:len(packed)])
        pack_into('>H',result,h+4,len(kept))
        for j,q in enumerate(qs):
            refs[q] = kept[min(j,len(kept)-1)]
    positions = {}
    for p in points:
        if replacements.get(p)!=b'':
            positions[p] = len(result)
        result.extend(replacements[p] if p in replacements else b[p:stops[p]])
    for q,p in refs.items():
        pack_into('>I',result,q+4,positions[p]-q)
    table = DefaultTable('GSUB')
    table.data = bytes(result)
    font['GSUB'] = table
    del result, b, replacements
    share_classes(font, targets)


def share_classes(font, targets):
    """Share ClassDef across adjacent self-contained ContextSubst pages.

    Layout after packing is [A header, coverage, sets][B header, coverage,
    ClassDef, sets]. Only A's header changes. All offsets from each rule
    set to its records stay local. Keep the 16-bit forward offset limit.
    """
    b = font.getTableData('GSUB')
    def num(p):
        return unpack_from('>H', b, p)[0]
    def array(p):
        return unpack_from(f'>{num(p)}H', b, p+2)
    refs = {}
    candidates = set()
    ll = num(8)
    for i,off in enumerate(array(ll)):
        h = ll+off
        if num(h)!=7:
            continue
        for d in array(h+4):
            q = h+d
            p = q+unpack_from('>I', b, q+4)[0]
            refs[q] = p
            if i in targets and num(q+2)==5 and num(p)==2:
                candidates.add(p)
    points = sorted(set(refs.values()))
    assert max(refs)+8<=points[0]
    out = bytearray(b[:points[0]])
    positions = {}
    saved = 0
    for p,stop in zip(points,points[1:]+[len(b)]):
        start = positions[p] = len(out)
        if p in candidates and stop in candidates:
            cd = p+num(p+4)
            other = stop+num(stop+4)
            length = 4+6*num(cd+2)
            distance = other-length-p
            sets = array(p+6)
            if (num(cd)==2 and cd+length<stop and distance<=65535
                    and p+num(p+2)<cd and all(not x or p+x>=cd+length for x in sets)
                    and b[cd:cd+length]==b[other:other+length]):
                out.extend(b[p:cd])
                pack_into('>H',out,start+4,distance)
                for j,d in enumerate(sets):
                    if d:
                        pack_into('>H',out,start+8+2*j,d-length)
                out.extend(b[cd+length:stop])
                # The next page owns the referenced data.
                candidates.remove(stop)
                saved += length
                continue
        out.extend(b[p:stop])
    for q,p in refs.items():
        pack_into('>I',out,q+4,positions[p]-q)
    assert len(b)-len(out)==saved
    table = DefaultTable('GSUB')
    table.data = bytes(out)
    font['GSUB'] = table
