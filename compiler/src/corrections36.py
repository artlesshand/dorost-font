"""Color overrides and additional lexical rules from the development pass."""
def additions():
    # Conjugate only confusable stems. Both a stem and a missing ZWNJ can
    # be wrong at once. A missing lexical letter takes precedence.
    for prefix in ('می','نمی'):
        for stem,right in [('خاست','خواست'),('خا','خوا'),('زار','ذار')]:
            for ending in ('م','ی','د','یم','ید','ن','ین','ند','ه',''):
                if stem=='خا' and ending in ('','ی','ن','ه','ین'):continue
                if stem=='زار' and not ending:continue
                yield prefix+stem+ending,prefix+'‌'+right+ending
    for ending in ('م','ی','ه','ن','ین','ید','یم'):
        yield 'بزار'+ending,'بذار'+ending
        yield 'نزار'+ending,'نذار'+ending
    for suffix in ('م','ت','ش','مون','تون','شون'):
        yield 'بخاطر'+suffix,'به‌خاطر'+suffix
        yield 'بنظر'+suffix,'به نظر'+suffix
    for left,right in [
        ('این','همه کار روزها موضوع حرف چیز دفعه مشکل اتفاق ماجرا داستان'),
        ('اون','موقع روز روزا کار چیز شب'),
        ('در','حال حد کنار مورد واقع حقیقت نهایت نتیجه ضمن اون'),
        ('از','من هم یک شما همه طرف نظر اول'),
        ('هر','شب وقت هفته ماه سال چندتا'),
        ('هیچ','چیز کسی کدام'),
        ('فکر','کنم کردم'),
        ('من','که'),
        ('به','عنوان جای خاطر منظور نظر شکل'),
        ('سه','تا ساعت بار روز نفر ماه سال'),
        ('همه','چیز'),
        ('تو','این'),
        ('وقتی','که'),
        ('حرف','زدن')
    ]:
        for tail in right.split():
            yield left+tail,left+' '+tail
    yield 'درحالیکه','در حالی که'
    yield 'خواهشن','خواهشاً'
    yield 'اشتباهن','اشتباهاً'
    yield 'ساندویج','ساندویچ'
    yield 'مسعولیت','مسئولیت'
    yield 'امیداورم','امیدوارم'
    yield 'علارغم','علی‌رغم'

# Explicit ezafe contexts only. Avoid the verb بدونه and the noun رویه.
pairs=[
    ('خود','صاحب صاحبش واقعیات فوتبال سینما جنگ داستان دولتش مدیرعامل بازیکنا'),
    ('موقع','فوتبال برگشت برگشتن تولد شروع امتحان مسابقه جنگ حمله حرف'),
    ('سر','انتخاب جنازه قبرش فوتبال سوزن امتحانا امتحانات ماجرا تصادف دعواش'),
    ('دل','دیوونه مهربون خسته شکسته کوچیک بیقرار'),
    ('اسم','دوا دارو بازیکن پزشک نویسنده خواننده'),
    ('بدون','گوشواره اشتباه خطر اکسیژن محدودیت مرخصی استثنا نقشه معطلی دخالت دردسر'),
    ('جواب','درستی دقیقی سوالش حرفم حرفش سوالات'),
]
