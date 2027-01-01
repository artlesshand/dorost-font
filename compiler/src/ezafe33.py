"""Additional Persian ezafe patterns. Only called while building the font."""

# Classify adjective phrases with both the noun and possessor present.
nouns="""پیرهن پیراهن لباس شلوار کفش جوراب کت مانتو روسری شال کلاه کیف عینک
ساعت اتاق خونه خانه ماشین خودرو دوچرخه گوشی موبایل کتاب دفتر مداد خودکار میز
صندلی تخت بچه دختر پسر خواهر برادر داداش دوست رفیق پدر مادر مامان بابا
عشق دل چشم قلب دست مو روز شب شهر کشور مدرسه تیم کلاس کار زندگی خاطرات عکس
تصویر فیلم داستان حرف اسم غذای باغ سگ گربه پرنده دنیای خیال رویای هدیه
توییت پست پیام کامپیوتر سفر اهنگ بازی"""
adjectives="""بزرگ کوچیک کوچک بلند کوتاه قدیمی جدید خوب قشنگ زیبا خوشگل
سفید سیاه مشکی قرمز سبز زرد صورتی بنفش طوسی تمیز کثیف عزیز صمیمی مهربون
مهربان ناز نازنین بامزه رنگی پاره گرم سرد قبلی بعدی اول دوم سوم
بلندتر کوتاهتر بزرگتر کوچکتر کوچیکتر همیشگی گرون ارزون ایرانی واقعی شیرین تلخ"""
possessors='من تو ما شما او اون خودم خودت خودش خودمون خودتون خودشون'
pairs=[
 ('مال','تو منه خودته خودمه کیه کیست شماست ماست اینا اونه اونها اونا دیروزه پارساله الان فردا امسال کجاست کجاس کجایی کدومه ایرانه همین همون اونم منم منو'),
 ('عین','هم همیم همدیگه همدیگر همون همین خودش خودم خودت روز دیشب قبلا همیشه واقعی سال'),
 ('خود','یارو استاد طرف دکتر معلم مدیر مردم قلب متن دنیا طرف اکانت زندگی خودت خودم بقیه اصل جنس کتاب فیلم تصویر محصول برنامه داستان قضیه موضوع خونه کار خانواده ملت انقلاب سیستم رژیم خدا کشور رییس دختر پسر رفیق دوست'),
 ('دل حال نظر اسم عشق دوست','منه خودمه خوبیه صمیمی صمیمیم بهترین قدیمی واقعی عزیز منم منو مادرم پدرم مامانم بابام'),
 ('پیرهن پیراهن لباس اتاق کیف شغل تولد روزگار زندگی عشق','من تو ما شما خودم خودت خودش'),
 ('خود','خودش شاه ملت زندگی رفیق گربه شهر رژیم خبر داستان پروژه شرکت رودخونه رییس قهوه تصویر مدرسه درخت مردم رهبری زمین انقلاب کتاب پیج ایران خواننده پست ادمین برنامه خدا موضوع جواب شخص قضاوت جنس دستگاه محصول حیوان سگ بازی فیلم فوتبال'),
 ('موقع','دیدن رفتن خرید رسیدن گفتن خوابیدن خوندن خوردن درس بازی کار نوشتن انجام پرداخت سفارش ثبت استفاده نصب تحویل'),
 ('سر','هرچی مال پول جنگ جام خط صبح شب قبر میز کلاس پست خونه چی کوچه عقل دردسر امتحان'),
 ('دست','کی کیه خودمه خودته خودشه خودمون خودتون'),
 ('بدون','تعطیلی استرس گوشی ذخیره فیلتر فیلترشکن درد سانسور سس شک اجازه هماهنگی تعارف هدف وقفه دلیل نگرانی خستگی هزینه محدودیت معطلی اینکه ترس'),
 ('جواب','سوال سلام پیام پیامم حرف سوالت سوالم سلامم'),
 ('زبان زبون','مادری فارسی انگلیسی من ما شما'),
 ('عشق','خدا امام حسین زندگی منی منه خودمی'),
 ('کار','مهم مهمتر سخت سختی سختیهای خودمه خودشونه جالبی اشتباهی اشتباه بزرگ بزرگی درستی'),
]
# Avoid the valid verb مثله کردن or passive مثله شدن.
blocked='خواهد خواهند خواهیم خواهید نکن نکنید نکنند نکنین نکنم یعنی کنید کردنشون کردنشان کردیم کردمش کردش کردی میکرد میکردن بشیم ات شدنش شدنم شدنشان شدنشون هس میشوند میکند بشود کنن کن کردنش مثله میکنند شدن کردن کردید کردند کند کنی کنم کرده کردی میکنه میکنن شد شدن شده شدهها بشه بشن میشه میشن بود است هست رو هم و که را یا از با در به تا برای ولی اما'
# Suppress ambiguous heads in the older cross-product lists.
omit=set('مدیر پست وزن طعم پیش چشمه چشم احترام'.split())

def add(layout,f,m,first,warn,ids,he,table):
    from hekasre import words
    def context(left,sub):
        rows=[]
        for text in left:
            seq=ids(text)
            rows.append((seq[0],seq[1:],len(seq)-1))
        return layout.add(5,[table(rows,m,first,sub)],False)
    # Start at the preceding noun, then invoke two nested contextual lookups.
    if layout.word:
        from compact import batches
        from collections import defaultdict
        direct=defaultdict(list)
        for noun in words(nouns):
            head,*tail=ids(noun)
            for adj in words(adjectives):
                prefix=tail+[65]+ids(adj+'ه')
                for owner in words(possessors):
                    direct[head].append((prefix+[65]+ids(owner),len(prefix)))
        layout.add(5,[table(batch,m,first,warn) for batch in batches(direct,56000)])
    else:
        he_forms={g for g,c in m.items() if c==he}
        right=layout.add(5,[table([(he,[65]+ids(w),0) for w in words(possessors)],m,he_forms,warn)],False)
        adj=context([w+'ه' for w in words(adjectives)],right)
        rows=[]
        starts=sorted({ids(w+'ه')[0] for w in words(adjectives)})
        for noun in words(nouns):
            seq=ids(noun)
            for c in starts:
                rows.append((seq[0],seq[1:]+[65,c],len(seq)+1))
        layout.add(5,[table(rows,m,first,adj)])

    seq=ids('مثله')
    rows=[(seq[0],seq[1:]+[65]+ids(w),None) for w in words(blocked)]
    rows.extend((seq[0],seq[1:]+[65,c],3) for c in [*range(1,33),66])
    layout.add(5,[table(rows,m,first,warn)])

def terminal(layout,f,m,first,kasra,guard,warn,table):
    # A single kasra after a clean 3–16 letter word at a clause end
    # is often the informal copula. Do not match vocalized text, common
    # invocations, or a word ending in ه. Preserve lexical exceptions.
    from fragments import ALPHABET
    from compact import encode
    exceptions='الله علیه فیه رحمه جناب قیادت سلام تعالی حضرت امام رسول اللهم رضی عزت بسم ربنا الرحمن رحیم سمحت حسین زینب قول طرف جهت سمت وجود حضرت الله علی جناب'
    exact=[]
    for word in exceptions.split():
        seq=encode(word)
        seq[-1]-=32
        exact.append((seq[0],seq[1:]+[67],None))
    # Exclude a leading Arabic definite article on unseen words.
    # Common Persian predicates start with the same letters.
    for word in ('التماس','المللی','الحال','التصویر','الان','الکی','البته','الگوی','الزامی','الکترونیکی'):
        seq=encode(word)
        seq[-1]-=32
        exact.append((seq[0],seq[1:]+[67],len(seq)-1))
    exact.append((1,[ALPHABET.index('ل')+1],None))
    # Match the entire word from its marked start. Only the last letter
    # needs a special identity, so use a separate nested terminal gate.
    letters={g:1 for g,c in m.items() if 1<=c<=32}
    # Recognize madda and medial hamza as context, not warning targets.
    for ch in 'آأؤئإﺂﺄﺆﺊﺋﺌ':
        name=f.getBestCmap().get(ord(ch))
        if name:letters[f.getGlyphID(name)]=1
    # Estedad substitutes lam-alef before calt. A medial ligature or
    # Arabic keyboard variant should not cut the predicate in half.
    for g,name in enumerate(f.getGlyphOrder()):
        if name.startswith(('uniFEFB','uniFEFC','uniFEF3','uniFEF4','uniFEDB','uniFEDC')):
            letters[g]=1
    start=first | {g for g,name in enumerate(f.getGlyphOrder()) if name.startswith(('uniFEDB.warn','uniFEF3.warn'))} | {f.getGlyphID(f.getBestCmap()[ord('آ')])}
    letters[kasra]=3
    rows=[(1,[1]*(n-1)+[3],n-1) for n in range(3,17)]
    # Allow a medial vowel, e.g. خُبِ, and two in short words.
    for ch in 'َُّْ':letters[f.getGlyphID(f.getBestCmap()[ord(ch)])]=4
    letters[f.getGlyphID(f.getBestCmap()[0x200c])]=4
    for n in range(2,13):
        for offset in range(1,n):
            for mark in ((3,4) if n>2 else (4,)):
                rows.append((1,[1]*(offset-1)+[mark]+[1]*(n-offset)+[3],n))
            if n<=7:
                for second in range(offset+1,n):
                    rows.append((1,[1]*(offset-1)+[4]+[1]*(second-offset)+[4]+[1]*(n-second)+[3],n+1))
    # A few two-letter interrogatives are also vocalized with kasra.
    for word in ('کی','چی'):
        seq=encode(word)
        exact.insert(0,(seq[0],[67,seq[1]-32,67],2))
    eligible={g for g,c in m.items() if 1<=c<=32 and c!=ALPHABET.index('ه')+1}
    # Persian comma can end a spoken clause. Keep Latin punctuation guarded.
    strict=guard.copy()
    for name in ('uni0651064E','uni0651064F','uni06510650'):
        if name in f.getReverseGlyphMap():strict[f.getGlyphID(name)]=1
    for ch in ',;:':
        glyph=f.getBestCmap().get(ord(ch))
        for g in (glyph,glyph+'.warn'):
            if g in f.getReverseGlyphMap():strict[f.getGlyphID(g)]=1
    gate=layout.add(5,[table([(1,[2,1],None),(1,[2,2],None),(1,[2],0)],strict,eligible,warn)],False)
    last=layout.add(5,[table([(1,[3],0)],letters,eligible,gate)],False)
    layout.add(5,[table(exact,m,first,gate),table(rows,letters,start & letters.keys(),last)])
