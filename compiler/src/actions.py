"""Share repeated sequences of one-for-one warning substitutions."""
from fontTools.otlLib.builder import buildCoverage, buildLookup
from fontTools.ttLib.tables import otTables as ot


def record(index, lookup):
    r = ot.SubstLookupRecord()
    r.SequenceIndex = index
    r.LookupListIndex = lookup
    return r


def share_actions(font, first, actions):
    """Factor identical action lists after matching. Never widen a match.

    The caller has already matched every input glyph. Substitutions are
    single-glyph maps, so they preserve all subsequent sequence indices.
    Keep guards and sparse actions (including word separators) as-is.
    """
    lookups = font['GSUB'].table.LookupList
    groups = {}
    for lookup in lookups.Lookup[first:]:
        for raw in lookup.SubTable:
            sub = getattr(raw, 'ExtSubTable', raw)
            if sub.LookupType != 6 or sub.Format != 2:
                continue
            # A shared handler checks coverage for all N letters up front.
            # A partial map would lose the other substitutions on a miss.
            inputs = {}
            for glyph, kind in sub.InputClassDef.classDefs.items():
                inputs.setdefault(kind, set()).add(glyph)
            for head, group in enumerate(sub.ChainSubClassSet):
                if group is None:
                    continue
                for rule in group.ChainSubClassRule:
                    n = rule.InputGlyphCount
                    if n < 3 or rule.SubstCount != n:
                        continue
                    action = rule.SubstLookupRecord[0].LookupListIndex
                    if action in actions and all(
                            r.SequenceIndex == i and r.LookupListIndex == action
                            for i, r in enumerate(rule.SubstLookupRecord)):
                        target = lookups.Lookup[action].SubTable[0]
                        mapping = getattr(target, 'ExtSubTable', target).mapping
                        if all(kind and kind in inputs and inputs[kind] <= mapping.keys()
                               for kind in (head, *rule.Input)):
                            groups.setdefault((action, n), []).append(rule)
    for (action, n), rules in sorted(groups.items()):
        if len(rules) < 80:
            continue
        target = lookups.Lookup[action]
        assert len(target.SubTable) == 1
        mapping = getattr(target.SubTable[0], 'ExtSubTable', target.SubTable[0]).mapping
        coverage = buildCoverage(list(mapping), font.getReverseGlyphMap())
        sub = ot.ContextSubst()
        sub.Format = 3
        sub.GlyphCount = sub.SubstCount = n
        sub.Coverage = [coverage] * n
        sub.SubstLookupRecord = [record(i, action) for i in range(n)]
        index = len(lookups.Lookup)
        lookups.Lookup.append(buildLookup([sub], table='GSUB'))
        for rule in rules:
            rule.SubstLookupRecord = [record(0, index)]
            rule.SubstCount = 1
    lookups.LookupCount = len(lookups.Lookup)
