"""Development-day additions, compiled as whole forms into GSUB."""
def additions():
    # Conservative editorial preference for separated plural endings.
    # Keep previously accepted variants such as کتابها and lexical forms.
    for stem in 'آدم سال وقت بازی شب ماه زن عکس فیلم تیم گروه ساعت راه چشم دولت اسم ماشین جنگ دوست'.split():
        for suffix in 'ها های هایی هایم هایت هایش هایمان هایتان هایشان'.split():
            if stem=='سال' and suffix=='های':continue
            yield stem+suffix,stem+'‌'+suffix
    for stem in ['کتاب','شهر']:
        for suffix in 'های هایی هایم هایت هایش هایمان هایتان هایشان'.split():
            yield stem+suffix,stem+'‌'+suffix
    for left,rights in [
        ('در','موردش موردم موردت موردتون موردشون موردمون رابطه مقابل'),
        ('اون','طرف طرفا'),('این','هم کشور طرف حرف'),
        ('به','خودم خودت خودش خودمان خودمون خودتون خودشون همین اندازه قول قولی نظرم نظرش نظرت نظرتون نظرشون'),
        ('از','خودم خودت خودش خودمون خودتون خودشون همون'),
        ('هر','هفته ماه سال'),('چند','دقیقه ماه'),
        ('یک','دقیقه هفته شب'),('دو','ماه هفته شب بار'),
        ('سه','روز ماه نفر بار'),('فکر','کردن کنیم کنید کردنم'),
        ('تو','همین'),('دوست','دارم داری داریم دارید دارند دارن')
    ]:
        for right in rights.split():
            yield left+right,left+' '+right
    for prefix in ['','می','نمی']:
        for ending in 'م ی یم ید ند ن ین'.split()+['']:
            yield prefix+'گزاشت'+ending,(prefix+'‌' if prefix else '')+'گذاشت'+ending
    for prefix in ['می','نمی']:
        for verb in 'بازیم بازید بازند بازن'.split():
            yield prefix+verb,prefix+'‌'+verb
    yield 'حضینه','هزینه'
    yield 'واقن','واقعاً'
    yield 'احتامل','احتمال'
    yield 'موقیعت','موقعیت'
    yield 'مسعولین','مسئولین'

# No generic rule for ambiguous بدونه, طعمه or دسته.
pairs=[('سر','بریده مو پرسپولیس استقلال جاشه جاشون تو آن'),
       ('خود','صبح هزاره'), ('عشق','همین')]
