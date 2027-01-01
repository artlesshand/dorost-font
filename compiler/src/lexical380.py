"""Conservative whole-token families, compiled once into the last dictionary."""
from itertools import product

def extend(entries, red, blue):
    # Reuse the existing edge classes and shared dispatch tree. Never expand
    # arbitrary edit distance over the lexicon (many near neighbours are words).
    def add(w, pos, color):
        entries.setdefault(w,(pos,color))
    for correct, variants in [
        ('سفارش','سفراش سفارظ سفارص سفاررش'),
        ('کیفیت','میفیت کفیت کیفییت کیفیط کیفیبت'),
        ('محصول','محسول محضول مصحول محصوول'),
        ('قیمت','قمییت قییمت قیمط قیمیت قمیت'),
        ('خدمات','خدماط خدماات خدماعت'),
        ('تحویل','تحوبل تحوییل تحیول'),
        ('پرداخت','پزداخت پرداحت پرادخت پرداخخت'),
        ('پیشنهاد','پشنهاد پیشهناد پیشناهد پبشنهاد پیشنهاذ'),
        ('انتظار','انتضار انتظاز اننظار انظتار'),
        ('اطلاعات','اطالعات'),
        ('ارتباط','ارتباظ ارطباط'),
        ('مشکل','مشککل مشلک'),
        ('رستوران','رستوارن رسنوران رستورران'),
        ('ساندویچ','ساندویج ساندیچ ساندوچ ساندوویچ'),
        ('افتضاح','افتضاخ افتضاه افتزاح افتظاح افتضح افتضاحح'),
        ('متاسفانه','متاستفانه متاصفانه متاسفنه متسافانه'),
        ('ممنون','ممنوم ممونن منمون'),
        ('تشکر','تشگر تشککر'),
        ('تلویزیون','تلوزیون تلویزون تلویزییون'),
        ('مدیریت','مدرییت مدیریط مدیربت'),
        ('برنامه','برنانه برناهم برناممه'),
        ('پشتیبانی','پشتیبای پشتیانی پشتبانی پشتیباین'),
    ]:
        endings=['','م','ت','ش','تون','مون','شون','ها','های','ی']
        if correct.endswith('ه'):endings=['']
        for v in variants.split():
            pos=next((i for i,(a,b) in enumerate(zip(v,correct)) if a!=b),len(v)-1)
            for end in endings:add(v+end,min(pos,len(v)-1),red)
    spacing(entries,blue)

def spacing(entries,blue):
    def add(w,pos,color):
        entries.setdefault(w,(pos,color))
    for stem,ending in product('رستوران برگر همبرگر کباب سفارش کیک سیب نوشیدنی خوراکی مشتری سس محصول ظرف خورشت قیمت خدمت مرغ تخفیف کارمند شرکت پیام تراکنش گزارش نمایش مشکل تماس'.split(),
                               'ها های هایی هایم هایت هایش هایمان هایتان هایشان'.split()):
        if stem[-1] not in 'ادذرزژوه':add(stem+ending,len(stem),blue)
    for n,unit in product('یک دو سه چهار پنج شش هفت هشت ده بیست سی چهل پنجاه صد چند'.split(),
                          'دقیقه ساعت ثانیه هفته ماه روز عدد بسته پرس سیخ کیلو گرم لیتر متر تومان صفحه'.split()):
        add(n+unit,len(n),blue)
    for left,right in [('خیلی','خوب بد عالی خوشمزه ممنون کم زیاد سرد دیر زود'),
                       ('از','سفارش خرید ارسال قیمت کیفیت رستوران مشتری'),
                       ('برای','خرید سفارش ارسال اولین بار'),
                       ('در','مجموع صورت زمان ساعات سفارش خرید اولین'),
                       ('به','موقع دستم موقعیت نظرم دلیل شدت')]:
        for w in right.split():add(left+w,len(left),blue)
