"""Add the ezafe-ye rules to the Dorost fonts.

    pip install fonttools brotli uharfbuzz
    python tools/ezafe/build.py          # dist/Dorost-3.804.zip -> dist/*.ttf, dist/*.woff2

The rules warn (purple) on the last letter of
  1. «پنجره‌ی باز» and «پنجره ی باز»: any word with final heh and a separate yeh
  2. «پنجره باز», «پارو بلند», «نما زیبا», «کتاب‌ها جدید»: a word from `heads`, or any plural with ها,
     before a word from `modifiers`. A verb after an adjective stops the warning («پنجره باز است»).
     The rarer adjectives count only before «را».
  3. «جلو بیمارستان»: جلو, پهلو, روبرو, روبه‌رو before a word from `places`

The source of the released GSUB is not public and its offsets are near the 16-bit limit. Thus we do not
recompile the table. We put new lookups after the old ones and keep the bytes of the old rules.
The .edge32/.edge64/.edge96 glyphs are already in the font as temporary marks. We use them on the first
letter of a word, and the last lookup changes them back.
"""
import copy, io, json, os, zipfile
from concurrent.futures import ProcessPoolExecutor
from struct import pack, unpack_from

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.DefaultTable import DefaultTable

HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(HERE, '..', '..', 'dist')
WORDS = json.load(open(os.path.join(HERE, 'words.json'), encoding='utf-8'))
FRONT = ['جلو', 'پهلو', 'روبرو', 'روبه‌رو']
OPEN = ['باز', 'بسته', 'پر']  # modifiers, but «باز هم» is an adverb
TITLES = ['خاله', 'عمه', 'ننه', 'عمو', 'بابا']
PRONOUNS = 'من تو او ما شما ایشان خودم خودت خودش خودمان خودتان خودشان'.split()
VERB, MOD, RA = 'edge96', 'edge64', 'edge32'
# Of the marks, skip only fatha, kasra and so on (GDEF class 1), as the other rules of the font do.
FLAG = 0x100
LAM_ALEF = ('uniFEFB', 'uniFEFC')
LETTERS = [chr(c) for c in range(0x620, 0x64B)] + list('پچژکگیۀەہۂٱ')


def coverage(gids):
    gids = sorted(set(gids))
    return pack('>HH%dH' % len(gids), 1, len(gids), *gids)


def class_def(classes):  # {gid: class}
    return pack('>HH', 2, len(classes)) + b''.join(pack('>3H', g, g, c) for g, c in sorted(classes.items()))


def single(mapping):
    keys = sorted(mapping)
    n = len(keys)
    return 1, [pack('>3H%dH' % n, 2, 6 + 2 * n, n, *(mapping[k] for k in keys)) + coverage(keys)]


def chain3(back, inp, ahead, actions):
    """One rule. Each position is a list of glyph IDs. `back` is in text order."""
    size = 10 + 2 * (len(back) + len(inp) + len(ahead)) + 4 * len(actions)
    head, tail = pack('>H', 3), b''
    for seq in (back[::-1], inp, ahead):
        head += pack('>H', len(seq))
        for gids in seq:
            head += pack('>H', size + len(tail))
            tail += coverage(gids)
    return head + pack('>H', len(actions)) + b''.join(pack('>2H', *a) for a in actions) + tail


def chain2(rules, back, ahead, limit=60000):
    """Class-based rules in order: [(input, lookahead classes, actions)]. Input items are tuples of glyph IDs.

    Class 1 of `back` is «a letter»: a word that starts after a letter is not a full word, so skip it.
    """
    ids = {}
    for inp, _, _ in rules:
        for g in inp:
            ids.setdefault(g, len(ids) + 1)
    in_classes = class_def({gid: c for g, c in ids.items() for gid in g})
    back, ahead = class_def(back), class_def(ahead)
    skip = pack('>5H', 1, 1, 1, 0, 0)

    def table(chunk):
        sets = {}
        for inp, la, act in chunk:
            r = pack('>2H', 0, len(inp)) + b''.join(pack('>H', ids[g]) for g in inp[1:])
            r += pack('>H%dH' % len(la), len(la), *la) + pack('>H', len(act)) + b''.join(pack('>2H', *a) for a in act)
            sets.setdefault(ids[inp[0]], [skip]).append(r)
        cov = coverage([gid for g, c in ids.items() if c in sets for gid in g])
        n = max(sets) + 1
        pos, head, tail = 12 + 2 * n, b'', b''
        offs = []
        for part in (cov, back, in_classes, ahead):
            offs.append(pos + len(tail))
            tail += part
        for c in range(n):
            if c not in sets:
                head += pack('>H', 0)
                continue
            rs = sets[c]
            head += pack('>H', pos + len(tail))
            p = 2 + 2 * len(rs)
            tail += pack('>H', len(rs))
            for r in rs:
                tail += pack('>H', p)
                p += len(r)
            tail += b''.join(rs)
        assert pos + len(tail) < 65536
        return pack('>H4HH', 2, *offs, n) + head + tail

    out, chunk, size = [], [], 0
    base = len(in_classes) + len(back) + len(ahead) + 2 * len(ids) + 2000
    for r in rules:
        cost = 16 + 2 * len(r[0]) + 2 * len(r[1]) + 4 * len(r[2])
        if chunk and base + size + cost > limit:
            out.append(table(chunk))
            chunk, size = [], 0
        chunk.append(r)
        size += cost
    return 6, out + [table(chunk)]


def add_purple_lam_alef(font):
    """The font has only red and teal warnings for the «لا» glyphs. Copy the red ones and change the color."""
    text, purple = 0xFFFF, 3  # palette indexes
    glyf, order = font['glyf'], list(font.getGlyphOrder())
    font['hmtx'], font['post'], font['GDEF']  # load them with the old glyph order
    for base in LAM_ALEF:
        old, new = base + '.warn', base + '.ezafe.warn'
        order.append(new)
        font.setGlyphOrder(order)
        glyf.setGlyphOrder(order)
        glyf.glyphs[new] = copy.deepcopy(glyf.glyphs[old])
        font['hmtx'].metrics[new] = font['hmtx'].metrics[old]
        layers = copy.deepcopy(font['COLR'].ColorLayers[old])
        for layer in layers:
            layer.colorID = text if layer.colorID == text else purple
        font['COLR'].ColorLayers[new] = layers


def splice(gsub, lookups, flags):
    """Append lookups to a compiled GSUB. The ones with flags[i] = True also go in calt.

    The released file has the three lists first and all other tables after them. We put one block (the new
    calt table and the new lookup headers) after the lists. Thus every offset from a list grows by `shift`,
    and all other offsets stay the same. The new rules go at the end of the table.
    """
    _, _, script, feat, look = unpack_from('>5H', gsub)
    count, = unpack_from('>H', gsub, look)
    lists_end = look + 2 + 2 * count
    records = {}
    for at in (script, feat):
        n, = unpack_from('>H', gsub, at)
        records[at] = [unpack_from('>4sH', gsub, at + 2 + 6 * i) for i in range(n)]
        assert all(at + o >= lists_end for _, o in records[at])
    assert script + 2 + 6 * len(records[script]) == feat and feat + 2 + 6 * len(records[feat]) == look

    calt, = {feat + o for t, o in records[feat] if t == b'calt'}
    params, k = unpack_from('>2H', gsub, calt)
    assert not params
    new = [count + i for i, f in enumerate(flags) if f]
    feature = pack('>2H', 0, k + len(new)) + gsub[calt + 4:calt + 4 + 2 * k] + pack('>%dH' % len(new), *new)

    new_at = lists_end + 2 * len(lookups)  # position of the block
    size = len(feature) + sum(6 + 10 * len(subs) for _, subs in lookups)
    shift = 2 * len(lookups) + size
    body = gsub[lists_end:]
    body += b'\0' * (len(body) % 2)
    rules_at = new_at + size + len(body)
    offsets, block, data = [], feature, b''
    for kind, subs in lookups:
        at, m = new_at + len(block), len(subs)
        offsets.append(at - look)
        block += pack('>3H', 7, FLAG, m) + b''.join(pack('>H', 6 + 2 * m + 8 * i) for i in range(m))
        for i, sub in enumerate(subs):
            ext = at + 6 + 2 * m + 8 * i
            block += pack('>2HI', 1, kind, rules_at + len(data) - ext)
            data += sub
    assert len(block) == size

    out = gsub[:script]
    for at in (script, feat):
        out += pack('>H', len(records[at]))
        for t, o in records[at]:
            out += pack('>4sH', t, new_at - feat if at == feat and t == b'calt' else o + shift)
    old = unpack_from('>%dH' % count, gsub, look + 2)
    out += pack('>H', count + len(lookups)) + pack('>%dH' % count, *(o + shift for o in old))
    return out + pack('>%dH' % len(offsets), *offsets) + block + body + data


def rules(font, blob):
    names = font.getGlyphOrder()
    gid = {n: i for i, n in enumerate(names)}
    hb_font = hb.Font(hb.Face(blob))
    cache = {}

    def forms(g):  # the glyph and its wide forms, which calt selects
        if g not in cache:
            cache[g] = tuple(gid[g + s] for s in ('', '.long', '.long1', '.long2', '.long3', '.long4') if g + s in gid)
        return cache[g]

    def shape(word):  # -> glyph sequence before calt
        buf = hb.Buffer()
        buf.add_str(word)
        buf.direction, buf.script, buf.language = 'rtl', 'Arab', 'fa'
        buf.flags = hb.BufferFlags.PRESERVE_DEFAULT_IGNORABLES
        hb.shape(hb_font, buf, {'calt': False})
        return [forms(names[i.codepoint].split('.long')[0]) for i in reversed(buf.glyph_infos)]

    cmap = font.getBestCmap()
    space, zwnj = gid[cmap[0x20]], gid[cmap[0x200C]]
    marks = {s: {gid[n]: gid[n + '.' + s] for n in names if n + '.' + s in gid} for s in (VERB, MOD, RA)}
    # «لا» has no .edge glyphs, but it has .start and .end for the same purpose.
    for b in LAM_ALEF:
        marks[MOD][gid[b]] = gid[b + '.start']
        marks[VERB][gid[b]] = gid[b + '.end']
    # Every form of every letter. Forms of ZWNJ do not exist; it also continues a word.
    letters = {g for g in marks[MOD]} | {gid[cmap[ord(c)]] for c in LETTERS if ord(c) in cmap}
    letters |= {gid[n] for n in names if n.endswith('.warn') or '.warn.' in n or n.endswith('.wave')}
    letters |= {gid[cmap[0x654]]}
    inside = {g: 1 for g in letters | {zwnj}}
    warn = lambda gs, s='': {g: gid[names[g] + '.ezafe.warn' + s] for g in gs}

    lookups, in_calt = [], []
    base = gsub_count(font)

    def add(lookup, calt=True):
        lookups.append(lookup)
        in_calt.append(calt)
        return base + len(lookups) - 1

    to_verb, to_mod, to_ra = (add(single(marks[s]), False) for s in (VERB, MOD, RA))
    restore = {v: k for s in marks for k, v in marks[s].items()}

    def full_words(words, act, blockers=lambda w: [], ahead=lambda w: []):
        """Rules for complete words. The longest are first."""
        out = []
        for w, seq in sorted(((w, shape(w)) for w in words), key=lambda x: (-len(x[1]), x[0])):
            seq = [tuple(s) for s in seq]
            assert all(seq) and gid['.notdef'] not in seq[0], w
            out.append((seq, [1], []))
            out += [(seq, la, []) for la in blockers(w)]
            out.append((seq, ahead(w), [(0, act)]))
        return out

    heh = [g for n in ('uni0647', 'uniFEEA') for g in forms(n)]
    waw = [g for n in ('uni0648', 'uniFEEE') for g in forms(n)]
    yeh = list(forms('uni06CC'))

    # 1. separate yeh. With ZWNJ the two underlines touch.
    pl = add(single({**warn(heh), **warn(yeh)}), False)
    joined = add(single({**warn(heh, '.left'), **warn(yeh, '.right')}), False)
    anything = sorted(letters)
    stop = sorted(inside)
    subs = []
    for gap, look in (([[zwnj]], joined), ([[space]], pl), ([[zwnj], [space]], pl)):
        inp = [heh, *gap, yeh]
        subs.append(chain3([anything], inp, [stop], []))
        subs.append(chain3([anything], inp, [], [(0, look), (len(inp) - 1, look)]))
    add((6, subs))

    # 2a. «این همه مردم», «باز هم» and «باز شدن» are correct: make their first letter a verb mark, so that no rule sees them.
    subs = []
    hame = shape('همه')
    for w in ('این', 'آن'):
        subs.append(chain3([*shape(w), [space]], hame, [], [(0, to_verb)]))
    for w in OPEN:
        for x in ('هم ', 'شدن', 'کردن', 'بودن', 'ماندن', 'نگه') + (() if w == 'پر' else ('از ',)):
            subs.append(chain3([[space]], shape(w), [[space], *shape(x)], [(0, to_verb)]))
    add((6, subs))
    # 2b. mark the verbs
    prefixes = [(shape(p + '‌'), [], [(0, to_verb)]) for p in ('می', 'نمی')]
    prefixes = [([tuple(s) for s in seq], la, act) for seq, la, act in prefixes]
    verbs = [w for w in WORDS['verbs'] if not w.startswith(('می‌', 'نمی‌'))]
    add(chain2(full_words(verbs, to_verb) + prefixes, inside, inside))

    after = {**inside, space: 2, **{v: 3 for v in marks[VERB].values()}, **{v: 4 for v in marks[MOD].values()},
             **{v: 5 for v in marks[RA].values()}}
    # Mark «را» first: «سیلو پر از گندم را دیدم» keeps its warning.
    add(chain2(full_words(['را'], to_ra), inside, after))
    # «سیلو پر از گندم است»: a verb one or two words after «پر از» makes «پر» a predicate.
    # ponytail: words of 14 glyphs at most; a longer phrase before the verb keeps its warning.
    full = [tuple(s) for s in shape('پر از')]
    sizes = range(1, 15)
    gaps = [[2] + [1] * a + [2] for a in sizes]
    gaps += [g + [1] * b + [2] for g in gaps for b in sizes]
    add(chain2([(full, g + [3], [(0, to_verb)]) for g in gaps], inside, after))

    alef = [g for g in marks[MOD] if names[g].split('.')[0] in ('uni0627', 'uniFE8D', 'uniFE8E')]
    lam_alef = [g for g in marks[MOD] if names[g].split('.')[0] in ('uniFEFB', 'uniFEFC')]
    end_warn = add(single(warn(heh + waw + alef + lam_alef)), False)
    # «خاله من» needs ezafe, but «خاله مریم» and «خاله من را دید» do not.
    titles = [([tuple(g) for g in shape(t + ' ' + p)], len(shape(t))) for t in TITLES for p in PRONOUNS]
    titles.sort(key=lambda x: -len(x[0]))
    add(chain2([r for q, n in titles for r in ((q, [1], []), (q, [2, 5], []), (q, [], [(n - 1, end_warn)]))],
               inside, after))

    clean = single(restore)
    # A head can be a modifier too («در خانه ما»), and then its first letter has a mark.
    marked = lambda w: [tuple(s) + tuple(marks[MOD][g] for g in s if g in marks[MOD]) for s in shape(w)]
    clean_mod = single({v: k for k, v in marks[MOD].items()})

    # 3. جلو before a noun
    add(chain2(full_words(WORDS['places'], to_mod), inside, after))
    waw_warn = add(single(warn(waw)), False)
    front = [(marked(w), [2, 4], [(len(marked(w)) - 1, waw_warn)]) for w in FRONT]
    add(chain2(front, inside, after))
    add(clean_mod)

    # 2c. mark the modifiers, then warn on the word before
    free = set(WORDS['modifiers'])
    mods = free | set(WORDS['modifiers_no_verb']) | set(OPEN)
    rare = set(WORDS['modifiers_before_ra']) - mods
    add(chain2(full_words(mods | rare, to_mod, lambda w: [] if w in free | rare else [[2, 3]],
                          lambda w: [2, 5] if w in rare else []), inside, after))
    # Any plural. First take out the adverbs and pronouns with this ending («تنها», «آنها»).
    out = [(seq, la, [(len(seq) - 1, to_verb)] if act else []) for seq, la, act in full_words(WORDS['not_ha'], to_verb)]
    add(chain2(out, inside, inside))
    ha = [list(s) for s in shape('ها')]
    ha[0] += forms('uniFEEC')
    add((6, [chain3([stop], ha, [[space], sorted(marks[MOD].values())], [(1, end_warn)])]))
    heads = sorted((marked(w) for w in WORDS['heads']), key=len, reverse=True)
    add(chain2([(q, [2, 4], [(len(q) - 1, end_warn)]) for q in heads], inside, after))
    add(clean)
    return lookups, in_calt


def gsub_count(font):
    d = font.reader['GSUB']
    return unpack_from('>H', d, unpack_from('>5H', d)[4])[0]


def build(name):
    with zipfile.ZipFile(os.path.join(DIST, 'Dorost-3.804.zip')) as z:
        src = z.read(name)
    font = TTFont(io.BytesIO(src), recalcTimestamp=False, recalcBBoxes=False)
    add_purple_lam_alef(font)
    blob = src
    if font.flavor:  # HarfBuzz cannot read WOFF2
        plain, out = TTFont(io.BytesIO(src), recalcTimestamp=False, recalcBBoxes=False), io.BytesIO()
        plain.flavor = None
        plain.save(out)
        blob = out.getvalue()
    table = DefaultTable('GSUB')
    table.data = splice(font.reader['GSUB'], *rules(font, blob))
    font['GSUB'] = table
    font.save(os.path.join(DIST, name))
    return name, len(src), os.path.getsize(os.path.join(DIST, name))


if __name__ == '__main__':
    with ProcessPoolExecutor() as ex:
        for r in ex.map(build, ['Dorost%s.%s' % (a, b) for a in ('Underline', 'Highlight') for b in ('ttf', 'woff2')]):
            print('%s %d -> %d bytes' % r)
