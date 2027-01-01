"""Build contextual heh/ezafe warnings using Dorost's temporary word edges."""
from collections import defaultdict
from fragments import ALPHABET

# Each group is a set of allowed left stems and a set of complete complements.
# Do not treat every noun + ه as an error. It can end a spoken sentence.
owners='من تو ما شما اون او ایشون ایشان اونا اونها خودم خودت خودش خودمون خودتون خودشون'
people=owners+' مامان بابا مردم ایران علی سارا محمد مریم خدا دنیا خانواده بچه پسر دختر دوست'
things='این اون یک یه هر همین همون همه هیچ تمام کل بیشتر بعضی دو چند سال روز شب کار زندگی خانه خونه غذا خرید سفارش محصول کالا کتاب لباس گوشی پول ماشین شهر کشور حکومت دولت مدرسه شرکت مردم دنیا ایران تهران دوست بچه پدر مادر خواهر برادر دختر پسر خدا مشتری رستوران فروشگاه فروشنده دستگاه ساعت کیف کفش بسته پیتزا برنج مرغ گوشت نون آب بازی فیلم عکس تصویر قیمت رنگ جنس سایز کیفیت'
groups=[
 ('خود', people+' '+things+' منم تویی خود خودم خودت خودش خودتون خودمون خوده خودشی خودشه خداااا خونه زندگی پیج توییت تیم شهر سایت برنامه دانشگاه پیتزا غذا دستگاه شرکت جنس کیفیت کار پول کانال بسته کالا شماست وزیر رهبر دولت طرف شخص استاد کشور طرفدار مردم دنیا انسان ماشین فروشنده عکس دستگاه سفارش فیلم گروه محل مدرسه موضوع ماجرا داستان منبع اصلی پست حرف سوال جواب پیام کتاب طرف توییتر رهبری مساله مهندس دکتر مادر پدر بابا کسی چیزی بازی موسیقی ادم شخص بنده فروشگاه'),
 ('مثل عین', people+' '+things+' قبلی قبل همیشه اینکه دفعه دفعات وقتی هرچی الان دیروز بقیه عکسش عکسه عکسشه دیگه قدیم اول پارسال دیجی اصلی اصلیش گذشته امروز فردا دیوونه سگ خر بچگی ادم توییتر توییت سابق هرروز هرسال هربار شعر فیلم بچگیا بچگیم مسخره دانشگاه'),
 ('پدر مادر بابا مامان همسر شوهر','من ما شما خودم خودت خودش خودمون خودتون خودشون'),
 ('اسم حال احساس دل قلب عشق دوست رفیق برادر خواهر زندگی حرفای نظر فکر ذهن خیال روح جان غم شادی لب چشم دستای موهای صدای عکسای دنیای رویای جای مشکل هدف راه رفتار اخلاق داستان سرنوشت انتخاب امید اعتماد پیام تلفن خدای کتاب کیف لباس کفش ماشین گوشی غذای سفارش کشور تولد مورد تقصیر قسمت سهم بوی یاد کنار پیش',people),
 ('سمت وسط پشت بالای جلوی جای بجای مورد جهت خلاف نسبت حین طول شروع دوران قیمت تاریخ تعداد وزن جنس مدل نوع سایز اسم طعم بوی متن عنوان نتیجه داستان قسمت نظر نظرهای نظرای وزیر جمهور وضعیت حس احساس انتخاب',things),
 ('موقع','حساب مدرسه کتاب استفاده کار خرید خوردن نوشتن رسیدن بازی'),
 ('زبان زبون','من شما ما مردم فارسی انگلیسی'),
 ('سر','عقل زمین کار قبلی کلاس جلسه قبر میز بحث مدرسه وقت'),
 ('عشق','منی منه خودمی'),
 ('رنگ','آبی قرمز سفید سیاه زرد سبز مشکی بنفش صورتی نارنجی طوسی خاکستری طلایی روشن تیره دلخواه زیبایی زیبای قشنگی خاصی'),
 ('کیفیت جنس طعم بوی قیمت سایز وزن طراحی اخلاق رفتار حس حال دوست کتاب فیلم زندگی جای خاطرات خبر اتفاق چیز محصول کالای','خوب بد مناسب بدی خوبی بالایی پایینی مناسبی زیبایی قشنگی جدید جدیدی قدیمی قشنگ بزرگ بزرگتر کوچیک کوچک بزرگتری کوچکتر ضعیفی خاصی جالبی تلخ شیرین بهتری'),
 ('کتاب دفتر درس کلاس شهروند تیم مدیر مجلس مرکز مردم ملت تاریخ فرهنگ زبان حقوق دانشگاه خیابان میدان استان شمال جنوب شرق غرب پایتخت بازی','ایران تهران ایرانی فارسی انگلیسی ملی جدید گذشته آینده اول دوم سوم بعدی قبلی امروز فردا دیروز'),
 ('برای','یک یه این اون من شما ما همه خرید کار'),
 ('بدون','هیچ اینکه مشکل دلیل شک اجازه دردسر توجه تغییر هزینه استثنا عیب چربی طعم بو کیفیت نمک سس اینترنت'),
 ('مثل','طرح گل شیر کوه سنگ ماه بچه انسان ادم گلوله یه یخ همیشه دفعه دیوونه ادم الان من تو ما شما اون سابق مردم بچه قبل هر پارسال خودم خودت خودش خودتون خودمون'),
 ('کار','من ما شما خودم خودت خودش بابا داداش داداشت خوب عالی مهم زشت قشنگ بزرگی خاصی'),
 ('اسم','منه خودم خودت خودش شما شماست این اون کتاب فیلم علی حسین خدا'),
 ('بدون','مزد شلاق پول حرف خداحافظی خدافظی گل پاس اغراق اینکه ترس فکر اینترنت صدا سانسور'),
 ('مال','منن خودمه خودته فیلم فیلمه یکیش یکی همون همه ماست خودشه دولت مجلس کشور من ما شما اون او خودم خودش خودت خودمون خودتون خودشان اونا یک یه چند امروز دیروز پارسال سال هفته ماه روز قبل ایران کی چی کجا کدوم دیروزه پارساله کیه امروزه پریروز چندروز چندین'),
 ('قبل','از خواب ظهر شام کلاس امتحان'),
 ('سر','کار قبر جلسه سفره راه کلاس میز کوچه خیابون صبح خط امتحان'),
 ('کار','درستی بدی اشتباهی معمولی خوبی خوب قشنگی عالی جالبی ارزشمندی سختی بزرگ مهم بزرگتر پیش'),
 ('حال','خوب بد عجیب عجیبی بدی خوبیه خندیدن حاضر'),
 ('دست','من خودم'),
 ('مردم ملت','ما ایران کشور شهر تهران دنیا'),
 ('بعد','از ظهر ظهرش ظهرها شام ناهار غذا کار نماز بازی کلاس امتحان خرید خواب مدتی اون این چند چندین یک'),
 ('برخلاف','همیشه انتظار تصور نظر دفعه'),
 ('شروع تموم','کردن شدن'),
 ('بدون','استرس نگرانی مخلفات خستگی ترس مرز شک هیچگونه قیمت عوارض نیاز محدودیت هماهنگی معطلی اطلاع اجازه سس فلفل'),
 ('قیمت','دیجی چلو مناسب مناسبش بازار خرید فروش بیرون اصلی روز کالا محصول جنس خودش'),
 ('بوی','بد بدی خوب خوبی نفت پلاستیک روغن عطر غذا سیر پیاز سوختگی'),
 ('طعم','کباب پیتزا ساندویچ غذا برنج سس همیشگی'),
 ('عشق','پاک واقعی اول اولم بزرگ قدیمی ابدی حقیقی'),
 ('جواب پاسخ نتیجه صدای علت ترس اشک یاد حسرت معنی انتخاب روزگار شکل صحبت فیلم متن عکسای توییت پست پدر مادر','این اون همین همون مردم ایران'),
 ('اضطراب استرس گناه حجاب امنیت احترام صداقت لیاقت استعداد شخصیت شادی سلامتی خاطرخواه غرور تنهایی مهربونی خوشحالی لبخند عشق زندگی وجود قلب جان دلتنگی دنیای','من ما شما خودم خودت خودش'),
 ('جنس','خوب بدنه درجه پارچه کار مرغوب محصول کالا'),
 ('کیفیت','غذا محصول ساخت جنس کار کالا پیتزا'),
 ('موقع','خرید سفارش تحویل خوردن استفاده نصب پرداخت خواب کار رفتن دیدن انتخابات ثبت'),
]
productive=('صدای','بجای','توی','زیبای','رویای','دنیای','جای','غذای')
# A bare kasra may be ordinary ezafe before the next word. Require
# terminal position plus a common spoken predicate or an explicit subject.
reverse=set("""احمق اخر ادم ارزون اسمش اصلی اعصاب الان امروز امسال امشب امید انسان اول ایران بازی
باش بالاتر بد بدبخت بدتر بدجور برعکس بزرگ بش بعد بعید بهتر بودن بگ بیخود بیسواد بیشتر
تاریخ ترسناک تلخ تموم تنگ توان جالب جالبتر جمع جهان جهنم جواب حالم حتمی حرام حرف حرفش
حساس حسرت حق حقش حقم حقیقت حلال خاص خاطرات خالی خراب خریدن خطرناک خندیدن خنک خواب خوب
خوبی خودت خودش خودشون خودم خوردن خوشبخت خوشحال خوشحالی خوشگل خون خوندن دادن دار داشتن
داغ درد درس درست دزد دل دلم دلگیر دلیل دنیا دورتر دوستانم دیدن دیر دیروز راحت راحتتر
راضی رفاقت رفتن روز روشن رویای زدن زرد زشت زمان زندگی زود زیاد زیادی زیبا ساعت سال
سالم سبز سخت سختتر سختی سرد سرنوشت سفید سنگین شاد شانس شب شدن شرایط شروع شیرین صادق
صحیح صدا ضروری ضعیف طبیعی طولانی عادی عاقل عالی عجیب عزیز عشق عصبانی غریب غلط
غیرطبیعی غیرممکن فردا فقیر قانون قبل قرمز قشنگ قشنگتر قوی قویتر مبهم متفاوت مجرم
محترم مدل مرد مرگ مشخص مشهود مشکل مشکوک مشکی مضحک معلوم معمولی مفید ممکن منطقی
مهربونی مهم مهمتر موقع موندن میار میبر میبین میترس میتون میخر میخند میخون مید میدون
میرس میزن میش میفرست میپرس میکن میگ میگرد میگیر ناراحت ناراضی ندار نرمال نزدیک
نزدیکتر نظرت نظرتون نظرش نظرم نمیتون نمیدون نمیش نمیکن نمیگ نوبت نوشتن نچسب نکردن
نگران واجب واضح واقعی واقعیت وضعیت وطن وقت پاک پایینتر پر پول پولدار پیام چرت کار
کارش کارم کاری کافی کثیف کردن کشور کلی کم کمتر کوچیک کی گرفتن گرم گرون گفتن""".split())
reverse.update('این '+x for x in ['کتاب','ماشین','مرد','زن','دوست','خون'])

def words(s):
    assert set("".join(s.split()))<=set(ALPHABET+"آ"),s
    return sorted(set(s.split()))

def install(layout,initial,final,letters,restore,mapping,first,warn):
    from compact import single,edge,table,encode
    import ezafe33 as extra
    import ezafe34 as fresh
    import ezafe385, ezafe381, ezafe38, corrections36, corrections37, ezafe_patch
    f=layout.font
    # Run after every pre-existing warning. Restore edge glyphs before rendering.
    # A vowel or a combined shadda is internal, never a new word edge.
    internal=letters | {g for g,name in enumerate(f.getGlyphOrder())
                        if name.startswith(('uni064E','uni064F','uni0650','uni0651','uni0652'))}
    layout.add(6,edge(initial,internal,layout.add(1,[single(initial)],False),True))
    layout.add(6,edge(final,letters,layout.add(1,[single(final)],False),False))
    m=mapping.copy()
    m[f.getGlyphID(f.getBestCmap()[0x622])]=66
    def ids(s):
        return [66 if c=='آ' else i for c,i in zip(s,encode(s.replace('آ','ا')))]
    ezafe38.protect(layout,f,m,first,restore,ids,table)
    he=encode('ه')[0]
    he_forms={g for g,c in m.items() if c==he}
    # The nested lookup checks the right word starting at the suspect heh.
    # Factor the two sides to avoid storing a Cartesian product of phrases.
    # Interpret Arabic keyboard variants only while reading the
    # right-hand context. Their red letter warnings remain visible.
    context=m.copy()
    for g,name in enumerate(f.getGlyphOrder()):
        for ch,medial,finals in [('ی',('uniFEF3','uniFEF4'),('uniFEF2','uni064A')),
                                 ('ک',('uniFEDB','uniFEDC'),('uniFEDA','uni0643'))]:
            if name.endswith('.warn'):
                if name.startswith(medial):context[g]=ids(ch+'ا')[0]
                if name.startswith(finals):context[g]=ids(ch)[0]
    combined={}
    for stems,followers in groups+extra.pairs+fresh.pairs+corrections36.pairs+corrections37.pairs+ezafe_patch.pairs+ezafe38.pairs+ezafe38.mined()+ezafe381.pairs+ezafe385.pairs:
        combined.setdefault(stems,set()).update(words(followers))
    for stem,phrases in ezafe385.phrases.items():
        combined[stem].update(phrases)
    for stems,followers in combined.items():
        rows=[(he,[65]+ids(w),0) for w in sorted(followers)]
        if layout.word:
            from compact import batches
            direct=defaultdict(list)
            for w in words(stems):
                if w in extra.omit and len(stems.split())>1:continue
                head,*tail=ids(w+'ه')
                for _,suffix,_ in rows:
                    direct[head].append((tail+suffix,len(w)))
            if direct:
                layout.add(5,[table(batch,context,first,warn) for batch in batches(direct,56000)])
            continue
        sub=layout.add(5,[table(rows,context,he_forms,warn)],False)
        left=[]
        for w in words(stems):
            if w in extra.omit and len(stems.split())>1:continue
            assert not w.startswith('آ')
            head,*tail=ids(w+'ه')
            left.append((head,tail,len(w)))
        layout.add(5,[table(left,m,first,sub)])
    head,*tail=ids('خوده')
    exclusions=[(head,tail+[65]+ids(w),None) for w in words(ezafe_patch.avoid+' بکنه بکنم بکنیم بکنند بکنن بکنید بکن کنی کنید کنه جور')]
    for prefix in ('می','نمی'):
        exclusions.append((head,tail+[65]+ids(prefix+'ا')[:-1],None))
    matches=[(head,tail+[65,c],3) for c in [*range(1,33),66]]
    layout.add(5,[table(exclusions+matches,m,first,warn)])
    fresh.add(layout,m,first,warn,ids,he,table)
    extra.add(layout,f,m,first,warn,ids,he,table)
    # An overextended linking ی in forms like صدایه is productive.
    # Require a space and the beginning of another Persian word.
    rows=[]
    for w in (*productive,*fresh.linkers):
        seq=ids(w+'ه')
        rows.extend((seq[0],seq[1:]+[65,c],len(w)) for c in [*range(1,33),66])
    layout.add(5,[table(rows,m,first,warn)])
    ezafe38.add(layout,f,m,first,warn,ids,table)
    # Kasra participates in the input, and shares a cluster with the
    # preceding letter. Never treat a following space as a sentence end.
    # One nested guard shared across all predicates. Collapse every
    # known continuation into class 1 and keep punctuation outside it.
    kasra=f.getGlyphID(f.getBestCmap()[0x650])
    m[kasra]=67
    ends={g for g,c in m.items() if 1<=c<=32}
    guard=dict.fromkeys(internal | set(m),1)
    for char in '۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩0123456789:؛«»_#“”"()[]/‌‍':
        if ord(char) in f.getBestCmap():guard[f.getGlyphID(f.getBestCmap()[ord(char)])]=1
    for code,glyph in f.getBestCmap().items():
        if chr(code).isspace():guard[f.getGlyphID(glyph)]=1
    for char in '،؛؟!.:,…,;?«»()[]':
        if char not in '،؟!.…?':guard[f.getGlyphID(f.getBestCmap()[ord(char)]+'.warn')]=1
    guard[f.getGlyphID('space.warn')]=1
    # A Latin continuation or editorial asterisk is not a clause break.
    for char in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ*-':
        if ord(char) in f.getBestCmap():guard[f.getGlyphID(f.getBestCmap()[ord(char)])]=1
    for char in 'ـًٌٍَُّْ':
        if ord(char) in f.getBestCmap():guard[f.getGlyphID(f.getBestCmap()[ord(char)])]=1
    for name in (f.getBestCmap()[ord('؛')],f.getBestCmap()[ord('؛')]+'.warn'):
        guard.pop(f.getGlyphID(name),None)
    # Non-Persian script continuations and Quranic signs cannot
    # terminate the predicate. Preserve clause punctuation.
    for code,name in f.getBestCmap().items():
        if 0x670<=code<=0x6ff and code not in (0x6d4,):
            guard[f.getGlyphID(name)]=1
    guard[kasra]=2
    if layout.word:
        # Word can limit a nested lookup to the parent match, hiding the
        # next space. Protect nonterminal kasra before either predicate pass.
        held=f.getGlyphID('kasra.terminal')
        hold=layout.add(1,[single({kasra:held})],False)
        layout.add(5,[table([(2,[1],0),(2,[2],0)],guard,{kasra},hold)])
    gate=layout.add(5,[table([(1,[2,1],None),(1,[2,2],None),(1,[2],0)],guard,ends,warn)],False)
    rows=[]
    for w in sorted(reverse | set(ezafe38.terminal.split()) | set('تر پس چپ فن سن بس حس حق زن تن من کی چی سی پی بی کم نو دو تب گل سگ خر شب بد سم رز قم حل هم باهوش درصد نعمت باگ احترام مخالف چندش کچل رستوران شاد خوشحال ناراحت'.split())):
        seq=ids(w)
        seq[-1]-=32
        rows.append((seq[0],seq[1:]+[67],len(seq)-1))
    layout.add(5,[table(rows,m,first,gate)])
    extra.terminal(layout,f,m,first,kasra,guard,warn,table)
    if layout.word:
        layout.add(1,[single({held:kasra})])
    layout.add(1,[single(restore)])
