"""Make words.json from the train files of UD_Persian-PerDT and UD_Persian-Seraji, and the Hazm dictionary.

    python learn.py DIR_WITH_BOTH_TREEBANKS hazm/data/words.dat

Prints precision and recall on the dev and test files, which are not used for the lists.
"""
import collections as C, glob, json, os, re, sys

HAMZA = re.compile('(هٔ|ۀ|ه‌ی)$')
MARKS = re.compile('[\u064b-\u0652\u0654\u0670]')
CLITICS = 'م ش ت مان تان شان یم یت یش یمان یتان یشان ام ات اش'.split()
NOMINAL = ('NOUN', 'PROPN', 'PRON', 'DET', 'ADJ', 'NUM')
# A pronounced heh takes a kasra, not a hamza (کلاهِ من). The rest are Arabic forms measure words or adverbs.
NOT_HEAD = re.compile('.*(اه|الله|لااله|شنبه|گروه|پژوه|شکوه|الیه)$|(ویژه|سلسله|هماره|بیراهه|فقه|کار‌گه|عده|الطاعه|لتاوله|لحیاته|حیاته|لنفسه|بوجهه|کنفثه|اعزه|دارالعباده)$').match
# Everyday words that the treebanks do not have, or have too rarely.
# Titles stand before a name without ezafe (خاله مریم).
TITLES = set('خاله عمه عمو ننه علامه خواجه حمزه بانو میرزا ملا شهربانو'.split())
MORE_HEADS = '''نما فضا قهوه گوشواره دوچرخه قابلمه ملافه بیمه فروشنده پله کوله چانه پوشه عموزاده
    ماهیتابه حوله دستگیره کرکره نرده باغچه تاقچه طاقچه آلوچه ترانه رایانه سامانه یارانه پایان‌نامه گواهینامه
    گواهی‌نامه شناسنامه بیمه‌نامه سفرنامه داروخانه رودخانه گلخانه چاپخانه قهوه‌خانه پیاله ملاقه کلوچه شکوفه
    پروانه مورچه گوساله بزغاله جوجه حشره پیشینه هزینه گنجینه آدینه زمینه'''.split()
# Adverbs of time: «هوا امروز سرد است».
NOT_MODIFIER = set('امروز دیروز فردا امشب دیشب پریروز پارسال امسال اکنون الان هنوز همیشه صبح عصر شب ظهر'.split())
# Everyday adjectives that the treebanks and the dictionary tags miss.
MORE_ADJECTIVES = set('''تیز کند خوشمزه بدمزه شیرین ترش شور تند نرم سفت خیس خشک چاق لاغر شلوغ خلوت ساکت پرسروصدا تاریک روشن
    گشاد تنگ ضخیم نازک پهن باریک کلفت گران ارزان دست‌دوم دنج شیک بامزه بی‌مزه چوبی فلزی پلاستیکی شیشه‌ای پارچه‌ای چرمی'''.split())
# These end in a consonant (گاوِ نر) or a diphthong, or are not nouns in practice.
NOT_WAW = set('''پیرو پیشرو رهرو دنباله‌رو کج‌رو میانه‌رو تیزرو حشو رزرو کنسرو گاو دیو عضو سرو نحو محو جزو لغو سهو عفو هجو لهو عدو مدعو مرو ناو واو گرو درو جلو پرتو نو جو دلو غلو علو بدو
    رو مو تو کو سو ابو عمرو اکتیو آلترناتیو استیو آرشیو غریو ریو اسلاو یوگسلاو گوستاو تل‌آویو کیخسرو خسرو لو صفو مگو الو یاهو
    بازگو تلوتلو کفو هم‌کفو چوآیو یارو پیکاسو ارسطو خواجو شاملو هلاکو روسو فوکو رنو پژو ماریو لئوناردو رونالدو مورینیو
    نتانیاهو کاسترو پینوکیو آپولو مارکوپولو آل‌پاچینو مینو جوجو کوکو سوسو ژنو ماکو ایزو یورو بویو ببو
    پررو پرگو دورو ترشرو کم‌رو خوش‌رو بدبو خوش‌بو پشمالو کوچولو زورگو دروغ‌گو راست‌گو تاشو'''.split())
NOT_ALEF = set('''ابتدا اما یا تا با ما شما را آیا چرا کجا اینجا آنجا جا بیا گویا مبادا حتما لطفا کاملا اصلا مثلا قبلا بعدا فعلا واقعا
    فقط‌ها فردا آقا خدا خدایا بابا ماورا سوا جدا پیدا ابدا اتفاقا احتمالا معمولا تقریبا نسبتا شدیدا سریعا صرفا ظاهرا طبیعتا
    عمدتا غالبا مجددا مستقیما مطمئنا نهایتا دقیقا شخصا ذاتا رسما عمیقا قطعا حقیقتا اساسا ضمنا فورا اکثرا عمدا الا ولا لا ها'''.split())
NOT_HA = 'شماها آنها آن‌ها اینها این‌ها تنها بارها خیلی‌ها بعضی‌ها بعضیها رها مها سها ساعت‌ها سال‌ها سالها روزها مدت‌ها مدتها صدها ده‌ها دهها هزارها میلیون‌ها همین‌ها ماه‌ها قرن‌ها شب‌ها صبح‌ها عصرها وقت‌ها'.split()
HARD_HEH = set('''گروه کوه رشته‌کوه انبوه اندوه شکوه ستوه وجوه نستوه باشکوه مکروه پژوه دانش‌پژوه پرشکوه وجه توجه متوجه موجه مواجه
    شبیه فقیه توجیه تنبیه تشبیه سفیه نزیه تشابه مشابه متشابه فربه ده مه زره گره کره‌خر فرمانده سازمانده مرفه تفقه مشافه
    نه به که چه همیشه البته اگرچه گرچه چنانچه هرچه آنچه درباره دوباره یکباره بلکه وگرنه چگونه این‌گونه بیهوده روزانه سالانه
    ماهانه متاسفانه متأسفانه خوشبختانه بدبختانه علیه عده آنکه اینکه همینکه چونکه اینگونه آنگونه هرگونه هیچگونه    زهره روبه تبه به‌به بسنده ستوده غیره'''.split()) - {'درباره'}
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


def drop_ye(s, nouns):
    """«نمای زیبا» -> «نما زیبا»: make the error, so that recall can be measured for alef and waw."""
    return [(w[:-1], *r) if r[1] and w[-2:] in ('ای', 'وی') and w[:-1] in nouns else (w, *r) for w, *r in s]


def main(root, dictionary):
    files = sorted(glob.glob(root + '/UD_Persian-*/*.conllu'))
    train = [s for f in files if 'train' in f for s in sentences(f)]
    held = [s for f in files if 'train' not in f for s in sentences(f)]

    tags = {}
    for line in open(dictionary, encoding='utf-8'):
        w, freq, t = line.rstrip('\n').split('\t')
        tags[norm(w)] = int(freq), set(t.split(','))
    pos, lvc = C.defaultdict(C.Counter), C.Counter()
    for s in train:
        for w, p, _, r in s:
            pos[w][p] += 1
            lvc[w] += r == 'compound:lvc'
    total = {w: sum(c.values()) for w, c in pos.items()}
    share = lambda w, *ps: sum(pos[w][p] for p in ps) / total[w] if w in total else 0
    verbs = {w for w in total if total[w] >= 2 and share(w, 'VERB', 'AUX') > .8}
    is_verb = lambda w: w in verbs or w.startswith(('می‌', 'نمی‌'))
    key = lambda s, i: (s[i + 1][0], is_verb(s[i + 2][0]))

    def noun(w):
        if total.get(w, 0) >= 3:
            return share(w, 'NOUN') > .6
        f, t = tags.get(w, (0, set()))
        return f >= 5000 and 'N' in t and not t & {'ADV', 'CONJ', 'P', 'PRO', 'DET', 'PR'}

    def adjective(w):
        if w in MORE_ADJECTIVES:
            return True
        if total.get(w, 0) >= 3:
            return share(w, 'ADJ') > .7
        f, t = tags.get(w, (0, set()))
        return f >= 10000 and 'AJ' in t and 'ADV' not in t and not is_verb(w)

    vocabulary = {*total, *tags}
    adjectives = {w for w in vocabulary if adjective(w)}
    nouns = {w for w in vocabulary if noun(w)}
    alef_waw = {w for w in nouns if len(w) > 2 and w[-1] in 'او' and not w.endswith('ها')
                and w not in NOT_WAW and w not in NOT_ALEF}
    new_heh = {w for w in nouns if len(w) > 2 and w[-1] == 'ه' and w not in HARD_HEH}
    train, held = ([drop_ye(s, alef_waw) for s in d] for d in (train, held))

    def prior(k):  # P(ezafe) of a next word that the treebanks do not show
        w, v = k
        if v:
            return .3
        if adjective(w):
            return .75
        f, t = tags.get(w, (0, set()))
        if share(w, 'PROPN') > .7:
            return .72
        return .72 if w not in total and t == {'N'} and f >= 100000 else .4

    after = C.defaultdict(lambda: [0, 0])  # next word -> is it an ezafe modifier of any noun?
    for s in train:
        for i in range(1, len(s) - 3):
            if s[i + 1][1] != 'PUNCT' and s[i][1] in ('NOUN', 'PROPN') and s[i][0][-1:] not in tuple('هاو'):
                after[key(s, i)][s[i][2]] += 1
    keys = {*after, *((w, False) for w in vocabulary if w and prior((w, False)) > .5)}
    after = {k: rate(after.get(k, [0, 0]), 2, prior(k)) for k in keys}

    def pairs(data):
        for s in data:
            for i in range(1, len(s) - 3):
                w = s[i][0]
                if w[-1:] in tuple('هاو') and len(w) > 2 and not w.endswith('ها') and s[i + 1][1] != 'PUNCT':
                    yield w, key(s, i), s[i][2]

    P, mods = list(pairs(train)), {k for k, v in after.items() if v >= .7}
    known = alef_waw | new_heh
    for _ in range(3):
        c = C.defaultdict(lambda: [0, 0])
        for w, k, e in P:
            if k in mods or e:
                c[w][e] += 1
        # A dictionary noun without evidence is a head.
        heads = {w for w in {*c, *known} if (w[-1] == 'ه' or w in alef_waw)
                 and rate(c.get(w, [0, 0]), 1, .7 if w in known else .3) >= .65}
        c = C.defaultdict(lambda: [0, 0])
        for w, k, e in P:
            if w in heads:
                c[k][e] += 1
        mods = {k for k in {*after, *c} if rate(c.get(k, [0, 0]), 3, after.get(k, .4)) >= (.55 if not k[1] and k[0] in adjectives else .7)}

    heads = {w for w in heads if w not in TITLES and not (w[-1] == 'ه' and (NOT_HEAD(w) or w in HARD_HEH))} | {*MORE_HEADS}
    for end in 'هاو':
        hits = C.Counter((e, w in heads and k in mods) for w, k, e in pairs(held) if w[-1] == end)
        tp = hits[True, True]
        print(end, 'held-out precision %.3f recall %.3f' % (tp / (tp + hits[False, True]), tp / (tp + hits[True, False])), dict(hits))

    ok = re.compile('[ء-ی‌]+$').match
    places = {w for w, n in total.items() if n >= 3 and share(w, 'NOUN', 'PROPN', 'PRON') > .8 and lvc[w] / n < .05
              and after.get((w, False), .5) >= .4}
    mods = {k for k in mods if k[0] not in NOT_MODIFIER} | {(w, False) for w in MORE_ADJECTIVES}
    # A verb after an adjective can always make it a predicate («کتاب‌ها جدید هستند»).
    free = {w for w, v in mods if not v and (w, True) in mods and share(w, 'ADJ') < .5}
    no_verb = {w for w, v in mods if not v} - free
    data = dict(
        heads=heads, modifiers=free, modifiers_no_verb=no_verb,
        modifiers_before_ra=adjectives - free - no_verb,
        places=places, verbs=verbs, not_ha=NOT_HA)
    data = {k: sorted(w for w in v if ok(w)) for k, v in data.items()}
    print({k: len(v) for k, v in data.items()})
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'words.json')
    json.dump(data, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)


if __name__ == '__main__':
    main(*sys.argv[1:3])
