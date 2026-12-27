"""Make words.json from the train files of UD_Persian-PerDT and UD_Persian-Seraji.

    python learn.py DIR_WITH_BOTH_TREEBANKS

Prints precision and recall on the dev and test files, which are not used for the lists.
"""
import collections as C, glob, json, os, re, sys

HAMZA = re.compile('(هٔ|ۀ|ه‌ی)$')
MARKS = re.compile('[\u064b-\u0652\u0654\u0670]')
CLITICS = 'م ش ت مان تان شان یم یت یش یمان یتان یشان ام ات اش'.split()
NOMINAL = ('NOUN', 'PROPN', 'PRON', 'DET', 'ADJ', 'NUM')
# A pronounced heh takes a kasra, not a hamza (کلاهِ من). The rest are Arabic forms measure words or adverbs.
NOT_HEAD = re.compile('.*(اه|الله|لااله|شنبه)$|(ویژه|سلسله|هماره|بیراهه|فقه|کار‌گه|عده|الطاعه|لتاوله|لحیاته|حیاته|لنفسه|بوجهه|کنفثه|اعزه|دارالعباده)$').match
# Everyday words that the treebanks do not have, or have too rarely.
MORE_HEADS = '''قهوه خاله عمه گوشواره دوچرخه قابلمه ملافه بیمه فروشنده پله کوله چانه پوشه عموزاده
    ماهیتابه حوله دستگیره کرکره نرده باغچه تاقچه طاقچه آلوچه ترانه رایانه سامانه یارانه پایان‌نامه گواهینامه
    گواهی‌نامه شناسنامه بیمه‌نامه سفرنامه داروخانه رودخانه گلخانه چاپخانه قهوه‌خانه پیاله ملاقه کلوچه شکوفه
    پروانه مورچه گوساله بزغاله جوجه حشره پیشینه هزینه گنجینه آدینه زمینه'''.split()
END = ('', 'PUNCT', False, '')


def norm(w):
    if w.endswith('ه‌ی'):
        w = w[:-2]
    w = w.replace('ي', 'ی').replace('ك', 'ک').replace('ۀ', 'ه')
    return MARKS.sub('', w).strip('\u200c')


def sentences(path):
    """Yield lists of (word, POS, has_ezafe, deprel). Clitics are joined to their word."""
    perdt = 'perdt' in path
    for block in open(path, encoding='utf-8').read().split('\n\n'):
        ws, glue = [], False
        for c in (l.split('\t') for l in block.split('\n') if l[:1].isdigit()):
            if not c[0].isdigit():
                continue
            if ws and ws[-1]['p'] != 'PUNCT' and c[3] != 'PUNCT' and (glue or c[1] in CLITICS and c[3] == 'PRON'):
                ws[-1]['f'] += c[1]
                ws[-1]['ids'].append(c[0])
            else:
                ws.append(dict(f=c[1], p=c[3], h=c[6], r=c[7].split(':')[0], full=c[7], ids=[c[0]]))
            glue = 'SpaceAfter=No' in c[9]
        out = []
        for a, b in zip(ws, ws[1:] + [None]):
            dep = bool(b and b['r'] in ('nmod', 'amod', 'flat') and a['p'] not in ('VERB', 'AUX', 'PUNCT', 'CCONJ', 'SCONJ')
                       and (b['h'] in a['ids'] or b['h'] == a['h'] and a['r'] in ('amod', 'nmod')))
            w = norm(a['f'])
            # PerDT writes the hamza, so there the spelling is the label.
            e = bool(HAMZA.search(a['f'])) or dep and not (perdt and w.endswith('ه'))
            if w in ('درباره', 'کلیه', 'بقیه') and b and b['p'] in NOMINAL:
                e = True  # the treebanks often omit the hamza here
            out.append((w, a['p'], e, a['full']))
        if out:
            yield [END] + out + [END] * 3


def rate(n, k, prior):
    return (n[1] + k * prior) / (n[0] + n[1] + k)


def main(root):
    files = sorted(glob.glob(root + '/UD_Persian-*/*.conllu'))
    train = [s for f in files if 'train' in f for s in sentences(f)]
    held = [s for f in files if 'train' not in f for s in sentences(f)]

    total, verb, noun, lvc = C.Counter(), C.Counter(), C.Counter(), C.Counter()
    for s in train:
        for w, p, _, r in s:
            total[w] += 1
            verb[w] += p in ('VERB', 'AUX')
            noun[w] += p in ('NOUN', 'PROPN', 'PRON')
            lvc[w] += r == 'compound:lvc'
    verbs = {w for w, n in verb.items() if n >= 2 and n / total[w] > .8}
    key = lambda s, i: (s[i + 1][0], s[i + 2][0] in verbs or s[i + 2][0].startswith(('می‌', 'نمی‌')))

    after = C.defaultdict(lambda: [0, 0])  # next word -> is it an ezafe modifier of any noun?
    for s in train:
        for i in range(1, len(s) - 3):
            if s[i + 1][1] != 'PUNCT' and s[i][1] in ('NOUN', 'PROPN') and not s[i][0].endswith('ه'):
                after[key(s, i)][s[i][2]] += 1
    after = {k: rate(v, 2, .4) for k, v in after.items()}

    def pairs(data):
        for s in data:
            for i in range(1, len(s) - 3):
                if s[i][0].endswith('ه') and len(s[i][0]) > 2 and s[i + 1][1] != 'PUNCT':
                    yield s[i][0], key(s, i), s[i][2]

    P, mods = list(pairs(train)), {k for k, v in after.items() if v >= .7}
    for _ in range(3):
        c = C.defaultdict(lambda: [0, 0])
        for w, k, e in P:
            if k in mods or e:
                c[w][e] += 1
        heads = {w for w, n in c.items() if rate(n, 1, .3) >= .65}
        c = C.defaultdict(lambda: [0, 0])
        for w, k, e in P:
            if w in heads:
                c[k][e] += 1
        mods = {k for k in {*after, *c} if rate(c.get(k, [0, 0]), 3, after.get(k, .4)) >= .7}

    heads = {w for w in heads if not NOT_HEAD(w)} | {*MORE_HEADS}
    hits = C.Counter((e, w in heads and k in mods) for w, k, e in pairs(held))
    tp = hits[True, True]
    print('held-out precision %.3f recall %.3f' % (tp / (tp + hits[False, True]), tp / (tp + hits[True, False])))

    ok = re.compile('[ء-ی‌]+$').match
    places = {w for w, n in total.items() if n >= 3 and noun[w] / n > .8 and lvc[w] / n < .05
              and after.get((w, False), .5) >= .4}
    data = dict(
        heads=heads,
        modifiers={w for w, v in mods if not v and (w, True) in mods},
        modifiers_no_verb={w for w, v in mods if not v and (w, True) not in mods},
        places=places, verbs=verbs)
    data = {k: sorted(w for w in v if ok(w)) for k, v in data.items()}
    print({k: len(v) for k, v in data.items()})
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'words.json')
    json.dump(data, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)

    for s in held + train:  # for a manual check of the جلو rule
        for i in range(1, len(s) - 3):
            if s[i][0] in ('جلو', 'پهلو', 'روبرو', 'روبه‌رو') and s[i + 1][0] in places:
                print('  ', ' '.join(w[0] for w in s[i - 1:i + 5]))


if __name__ == '__main__':
    main(sys.argv[1])
