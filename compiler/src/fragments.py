"""Compile spelling signals into class-based OpenType chaining contexts (GSUB 6.2)."""
from collections import defaultdict
from fontTools.otlLib.builder import buildCoverage, buildLookup
from fontTools.ttLib.tables import otTables as ot

ALPHABET = 'ابتثجحخدذرزسشصضطظعغفقکگلمنوهیپچژ'


def letter_classes(font, shape):
    # Preserve joining: initial, medial, final and isolated forms share an ID.
    roots = {}
    for i, char in enumerate(ALPHABET, 1):
        for prefix in ('', 'ب'):
            for suffix in ('', 'ب'):
                g = shape(prefix + char + suffix)[len(prefix)].split('.')[0]
                assert roots.setdefault(g, i) == i
    return {g: roots[g.split('.')[0]] for g in font.getGlyphOrder()
            if g.split('.')[0] in roots and ('.' not in g or '.long' in g)}


def classes(mapping):
    result = ot.ClassDef()
    result.classDefs = mapping
    return result


def sequence(tail, warn=None, before=False, after=False, position=None):
    r = ot.ChainSubClassRule()
    r.Backtrack = [1] if before else []
    r.BacktrackGlyphCount = len(r.Backtrack)
    r.LookAhead = [1] if after else []
    r.LookAheadGlyphCount = len(r.LookAhead)
    r.Input = tail
    r.InputGlyphCount = 1 + len(tail)
    r.SubstLookupRecord = []
    if warn is not None:
        for index in (range(r.InputGlyphCount) if position is None else [position]):
            record = ot.SubstLookupRecord()
            record.SequenceIndex = index
            record.LookupListIndex = warn
            r.SubstLookupRecord.append(record)
    r.SubstCount = len(r.SubstLookupRecord)
    return r


def install(font, feature, inventory, forms, boundaries, warn, whole=False):
    table = font['GSUB'].table.LookupList
    ids = {c:i for i,c in enumerate(ALPHABET, 1)}
    if whole and any(' ' in token for token in inventory):
        ids[' '] = len(ids)+1
        forms = dict(forms, space=ids[' '])
    assert set(forms) <= set(table.Lookup[warn].SubTable[0].mapping)
    boundary = classes(dict.fromkeys(boundaries, 1))
    inputs = classes(forms)
    for mode in (('whole',) if whole else ('start', 'end', 'inside')):
        groups = defaultdict(list)
        for fragment in sorted(inventory, key=lambda x: (-len(x), x)):
            kind = mode if whole else 'start' if fragment.startswith('^') else 'end' if fragment.endswith('$') else 'inside'
            if mode == kind:
                head, *tail = [ids[c] for c in fragment.strip('^$')]
                groups[head].append((tail, inventory[fragment] if whole else None))
        # Chunking by first letter keeps 16-bit relative offsets small.
        subtables = []
        chunks = ((head, tails[j:j+600]) for head,tails in sorted(groups.items())
                  for j in range(0, len(tails), 600))
        for head, tails in chunks:
            st = ot.ChainContextSubst()
            st.Format = 2
            st.Coverage = buildCoverage([g for g,i in forms.items() if i == head],
                                        font.getReverseGlyphMap())
            st.BacktrackClassDef = st.LookAheadClassDef = boundary
            st.InputClassDef = inputs
            st.ChainSubClassSet = [None] * (len(ids) + 1)
            st.ChainSubClassSetCount = len(st.ChainSubClassSet)
            entry = ot.ChainSubClassSet()
            rules = []
            if whole or mode == 'start':
                rules.append(sequence([], before=True))
            for tail, position in tails:
                if whole or mode == 'end':
                    rules.append(sequence(tail, after=True))
                rules.append(sequence(tail, warn, position=position))
            entry.ChainSubClassRule = rules
            entry.ChainSubClassRuleCount = len(rules)
            st.ChainSubClassSet[head] = entry
            subtables.append(st)
        lookup = buildLookup(subtables, table='GSUB', extension=True)
        feature.LookupListIndex.append(len(table.Lookup))
        table.Lookup.append(lookup)
    table.LookupCount = len(table.Lookup)
    feature.LookupCount = len(feature.LookupListIndex)
