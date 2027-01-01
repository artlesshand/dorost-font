"""Losslessly group single-position alternatives in Dorost Spelling."""
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import json
from compact import classes,coverage,u,table,batches

# Letter IDs are shared by the original spell_build normalizer. IDs >=48
# identify the last letter. The masks are compression hints, never rules.
MASKS = [bytes(row) for row in json.loads(Path(__file__).with_name('spell_masks.json').read_text())]
BITS = [sum(1 << c for c in row) for row in MASKS]
FOLDED = 101
BUCKETS = 8

@lru_cache(None)
def partition(letters):
    remaining = sum(1 << c for c in letters)
    result = []
    for mask, bits in zip(MASKS, BITS):
        if remaining & bits == bits:
            result.append(mask)
            remaining ^= bits
            if remaining.bit_count() < 2:
                break
    return result

def reduce_words(words, emit):
    # All spellings in this batch have the same substitution. Never fold
    # the first class: it also selects the precise initial glyph artwork.
    options = defaultdict(list)
    for word in words:
        for i in range(1,len(word)):
            options[word[:i]+b'\0'+word[i+1:]].append(word[i])
    consumed = set()
    for pattern, choices in sorted(options.items(),key=lambda x:-len(x[1])):
        if len(choices)<2:
            break
        # A class definition applies to the entire sequence. Reject any
        # alias occurring in another tail position, even in a repeated word.
        members = {c:pattern.replace(b'\0',bytes([c])) for c in choices if c not in pattern[1:]}
        available = bytes(sorted(c for c,w in members.items() if w not in consumed))
        if len(available)<2:
            continue
        for mask in partition(available):
            seq = pattern.replace(b'\0',bytes([FOLDED]))
            emit(mask,seq)
            consumed.update(members[c] for c in mask)
    return consumed

def fold(pairs, phrases, codes, record):
    # Keep every participant in a multi-word context on the original
    # priority path. The remaining whole words are mutually exclusive.
    reserved = {w for phrase,_,_ in phrases for w in phrase.split()}
    by_answer = defaultdict(list)
    for pair in pairs:
        x,y=pair.split()
        seq=codes(x)
        if len(seq)<3 or x in reserved or 'ً' in x:
            record(seq,0,y)
        else:
            # Bound the work for the large warning-only vocabulary.
            by_answer[y,seq[:2] if y=='-' else None].append(seq)
    packed=defaultdict(lambda:defaultdict(list))
    saved=0
    for (y,_),words in by_answer.items():
        def emit(mask,seq):
            nonlocal saved
            saved+=len(mask)-1
            bucket=BUCKETS if seq[1]==FOLDED else seq[1]%BUCKETS
            packed[bucket][mask].append((seq,record(seq,0,y,False)))
        handled=reduce_words(words,emit)
        for seq in words:
            if seq not in handled:
                record(seq,0,y)
    print('folded away',saved,'duplicate records',flush=True)
    return packed

def subtables(rows, mapping, first, mask):
    # Assign an independent class to the first glyph, so a mask that
    # contains the head letter only changes matching inside the word.
    starts={g for values in first.values() for g in values}
    cd=classes({g:FOLDED if c in mask and g not in starts else c for g,c in mapping.items()})
    rows.sort(key=lambda row:row[0][0])
    pos=0
    while pos<len(rows):
        sets=defaultdict(list)
        size=8+len(cd)
        while pos<len(rows):
            seq,ops=rows[pos]
            head=seq[0]
            delta=4+2*(len(seq)+len(ops))
            if head not in sets:
                delta+=2+2*len(first[head])
            if size+delta+2*(head+1)+4>65535:
                break
            sets[head].append((seq,ops))
            size+=delta
            pos+=1
        assert sets
        cov=coverage(g for head in sets for g in first[head])
        count=max(sets)+1
        base=8+2*count
        ptrs=[0]*count
        body=bytearray(cov+cd)
        for head,items in sets.items():
            ptrs[head]=base+len(body)
            data=bytearray()
            offsets=[]
            for seq,ops in items:
                offsets.append(2+2*len(items)+len(data))
                data.extend(u(len(seq),len(ops)//2,*seq[1:],*ops))
            body.extend(u(len(items),*offsets))
            body.extend(data)
        data=u(2,base,base+len(cov),count,*ptrs)+body
        assert len(data)<=65535
        yield data

def install_groups(layout,packed,mapping,first,starts,mark):
    routes=defaultdict(list)
    for bucket,groups in sorted(packed.items()):
        def blocks():
            for mask,rows in groups.items():
                yield from subtables(rows,mapping,first,mask)
        if bucket==BUCKETS:
            # Alternatives at index 1 cannot dispatch on that letter.
            layout.add(5,blocks())
        else:
            lookup=layout.add(5,blocks(),False)
            for head,c in sorted({seq[:2] for rows in groups.values() for seq,_ in rows}):
                routes[head].append(((c,),(0,lookup)))
    for batch in batches(routes,58000):
        layout.add(5,[table(batch,mapping,set(starts.values()),mark)])
