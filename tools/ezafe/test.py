"""python tools/ezafe/test.py [TREEBANK_DIR]   # shapes with the built fonts in dist/"""
import glob, io, os, sys, zipfile
from concurrent.futures import ProcessPoolExecutor

import uharfbuzz as hb
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(HERE, '..', '..', 'dist')
FILES = ['Dorost%s.%s' % (a, b) for a in ('Underline', 'Highlight') for b in ('ttf', 'woff2')]

# [x] = the letters with a purple warning
CASES = '''پنجر[ه] باز|پنجر[ه] [ی] باز|پنجر[ه]‌[ی] باز|پنجرهٔ باز|پنجرۀ باز|پنجره‌ی|پنجره باز است|پنجره باز شد
پنجره باز می‌شود|پنجر[ه] باز، در بسته|پنجر[ه] باز.|جل[و] بیمارستان|جلوی بیمارستان|جلو رفت|جلو آمد|از جل[و] خانه رد شد
خان[ه] ما|خانهٔ ما|خانه را|خانه است|به ما|که من|خانه‌ها|خانه‌های ما|خانه‌ای بزرگ|بچه‌ها|این همه مردم|هم[ه] مردم
خانه باز هم خالی بود|پنجر[هِ] باز|کلاه من|دانشگاه تهران|راه من|او راه من را دید|مدرس[ه] ما|بچه من‌من کرد
سینه‌خیز|ه ی|اجازه باز شدن|در خان[ه] ما|به ویژه ایران|سه‌شنبه ساختمان|پنجره یک|پنجره یخ زد|پنجره‌یی|گزینه یک|پهل[و] پنجره|روبه‌ر[و] مدرسه|پیرو مدرسه|قهو[ه] تلخ|سیل[و] پر|سیلوی پر|سیلو پر است|سیل[و] پر از گندم|سیلو پر از گندم است|سیلو پر از گندم تازه بود|سیلو پر از گندم می‌شود|سیل[و] پر از گندم را دیدم|سیل[و] پر از گندم.|کاس[ه] پر از آب|کاسه پر از آب شد|خانه باز از پشت
خان[ه] فرهاد|خانهٔ فرهاد|پار[و] بلند|پاروی بلند|نم[ا] زیبا|نمای زیبا|نما زیبا است|نما زیبا شد|دعو[ا] مفصل|دعوا مفصل بود
کتاب‌ه[ا] جدید|کتاب‌های جدید|کتابه[ا] جدید را خواندم|کتاب‌ها جدید هستند|آنها جدید|تنها فرهاد|گاو بزرگ|اما بزرگ|دانشج[و] ممتاز
قهو[ه] خوب را|قهو[ه] خوب|قهوه خوب بود|کتاب‌ه[ا] من|کا[لا] ارزان|کالا ارزان است|کالای ارزان|ط[لا] زرد|بچ[ه] لاغر|بچه لاغر شد|هوا سرد شد|هوا امروز سرد است|چاق[و] تیز را بردار|غذ[ا] خوشمزه مادرم|هوا سرد می‌شود|غذ[ا] گرم را خوردم|غذا گرم شد|گروه بزرگ|خاله مریم|خال[ه] من|خالهٔ من|خاله! من آمدم|خاله، من آمدم|خاله من را دید|خاله منیژه|عم[و] ما|باب[ا] من|عم[ه] خودم|رضا کتاب خرید|راه بلند'''


def load(data):
    f = TTFont(io.BytesIO(data))
    names = f.getGlyphOrder()
    if f.flavor:
        f.flavor, out = None, io.BytesIO()
        f.save(out)
        data = out.getvalue()
    return hb.Font(hb.Face(data)), names


def shape(font, text):
    b = hb.Buffer()
    b.add_str(text)
    b.direction, b.script, b.language = 'rtl', 'Arab', 'fa'
    hb.shape(font, b)
    return b


def purple(font_names, text):
    font, names = font_names
    return {i.cluster for i in shape(font, text).glyph_infos if '.ezafe.warn' in names[i.codepoint]}


def check(name):
    new = load(open(os.path.join(DIST, name), 'rb').read())
    bad = []
    for case in CASES.replace('\n', '|').split('|'):
        text, want, on = '', set(), False
        for c in case:
            if c in '[]':
                on = c == '['
            else:
                if on and c not in '\u0650':
                    want.add(len(text) - (text[-1:] == 'ل' and c == 'ا' and '[لا]' in case))
                text += c
        got = purple(new, text)
        if text == 'پنجره‌ی':
            want = {4, 6}
        if got != want:
            bad.append((case, sorted(got)))
        left = [new[1][i.codepoint] for i in shape(new[0], text).glyph_infos if any(x in new[1][i.codepoint] for x in ('.edge', '.start', '.end'))]
        if left:
            bad.append((case, left))
    return name, bad


def corpus(f):
    """Held-out text: precision and recall, no other change against 3.804, and shaping time."""
    import time
    sys.path.insert(0, HERE)
    import json, learn
    heads = {w for w in json.load(open(os.path.join(HERE, 'words.json')))['heads'] if w[-1] != 'ه'}
    new = load(open(os.path.join(DIST, FILES[0]), 'rb').read())
    old = load(zipfile.ZipFile(os.path.join(DIST, 'Dorost-3.804.zip')).read(FILES[0]))
    changed, wrong, t, n = 0, [], [0, 0], {k: [0, 0, 0] for k in ('ه', 'ا', 'و', 'ها')}
    for s in learn.sentences(f):
        s = learn.drop_ye([w for w in s if w[0]], heads)
        s = [(w[:-1], *r) if r[1] and w.endswith('های') else (w, *r) for w, *r in s]
        text, ends = '', {}
        for w, p, e, _ in s:
            text += '' if p == 'PUNCT' or not text else ' '
            text += w
            ends[len(text) - 1] = (w, e)
        t0 = time.perf_counter(); a = shape(old[0], text)
        t1 = time.perf_counter(); b = shape(new[0], text)
        t[0] += t1 - t0; t[1] += time.perf_counter() - t1
        was = {i.cluster for i in a.glyph_infos if '.ezafe.warn' in old[1][i.codepoint]}
        got = {i.cluster for i in b.glyph_infos if '.ezafe.warn' in new[1][i.codepoint]} - was
        strip = lambda x, n: [(n[i.codepoint].split('.ezafe')[0] if i.cluster in got else i.codepoint, i.cluster, q.x_advance)
                              for i, q in zip(x.glyph_infos, x.glyph_positions)]
        changed += strip(a, old[1]) != strip(b, new[1])
        for i, (w, e) in ends.items():
            if w[-1] not in 'هاو' or len(w) < 3 or i in was:
                continue
            i -= w.endswith('لا')  # one glyph, and its cluster is the lam
            c = n['ها' if w.endswith('ها') else w[-1]]
            c[0] += bool(i in got and e)
            c[2] += bool(i not in got and e)
            if i in got and not e:
                c[1] += 1
                wrong.append(text[max(0, i - 15):i + 25])
    return n, changed, t, wrong


if __name__ == '__main__':
    with ProcessPoolExecutor() as ex:
        c = [ex.submit(corpus, f) for r in sys.argv[1:2] for f in glob.glob(r + '/UD_Persian-*/*.conllu') if 'train' not in f]
        failed = [r for r in ex.map(check, FILES) if r[1]]
        for r in failed:
            print(r)
        c = [x.result() for x in c]
    if c:
        print('\n'.join(w for x in c for w in x[3]))
        for k in c[0][0]:
            tp, fp, fn = (sum(x[0][k][i] for x in c) for i in range(3))
            print('%s: precision %.3f recall %.3f (tp %d, fp %d, fn %d)' % (k, tp / (tp + fp), tp / (tp + fn), tp, fp, fn))
        print('other glyph changes: %d, time %.2fs -> %.2fs' % (
            sum(x[1] for x in c), *(sum(x[2][i] for x in c) for i in (0, 1))))
    print('FAILED' if failed else 'all cases pass')
    sys.exit(bool(failed))
