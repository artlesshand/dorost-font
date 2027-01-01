<div align="center">

# درست · Dorost

[فارسی](README.fa.md) · [English](README.en.md) · **العربية**

[الموقع](https://artlesshand.github.io/dorost-font/index-ar.html) · [دليل التثبيت](https://artlesshand.github.io/dorost-font/guide-ar.html) · [بناء الخطوط](compiler/README.md) · [المساهمة](CONTRIBUTING.md) · [الإبلاغ عن مشكلة](https://github.com/artlesshand/dorost-font/issues/new/choose)

</div>

<div dir="rtl">

«درست» خطّان للتدقيق في النصوص الفارسية أثناء الكتابة. قواعد التدقيق مضمّنة في ملف الخط نفسه. عند تغيير الخط تختفي العلامات ويبقى النص كما كتبته.

## أيّ الخطين أختار؟

### <img src="media/edition-general.svg" width="26" alt=""> نگارش · الكتابة

يتحقق من المسافات وأنصاف المسافات وعلامات الترقيم والخلط بين الهاء في آخر الكلمة والكسرة. وينبّه إلى استعمال الحرفين «ي» و«ك» والأرقام «٤٥٦» بأشكالها العربية في النص الفارسي. مثلًا، يضع علامة على «مینویسم» لتكتبها «می‌نویسم».

[تنزيل خط الكتابة](https://artlesshand.github.io/dorost-font/dorost-ar.html#download) · [التجربة في المتصفح](https://artlesshand.github.io/dorost-font/dorost-ar.html#play) · [نتائج الاختبار](https://artlesshand.github.io/dorost-font/report.html)

### <img src="media/edition-spelling.svg" width="26" alt=""> املا · الإملاء

خطّ أكبر حجمًا مخصّص للحاسوب. يحدّد الأخطاء الإملائية ويعرض التصحيح المقترح تحت الكلمة. مثلًا، يظهر «تلویزیون» تحت «تلیزون». تراعي بعض القواعد الكلمات المجاورة، لكن الخط لا يحلّل معنى الجملة.

[تنزيل خط الإملاء](https://artlesshand.github.io/dorost-font/spelling-ar.html#download) · [نتائج الاختبار](https://artlesshand.github.io/dorost-font/spelling-report.html)

لكل خط أسلوبان لعرض الأخطاء. يضع **Underline** خطًا تحت الخطأ، ويلوّن **Highlight** خلفيته. اختر الملف المناسب لنظام التشغيل والبرنامج. إذا كنت تستخدم Word على جهاز ماك، ابدأ بنسخة من المستند المرفق.

## كيف يعمل الخط؟

يستخدم محرّك تشكيل النص قواعد جدول GSUB لاختيار أشكال بديلة للحروف. يحدّد جدول COLR طبقات الرسم، ويحدّد جدول CPAL ألوان التنبيهات.

[بنية خط الكتابة](https://artlesshand.github.io/dorost-font/engineering.html) · [بنية خط الإملاء](https://artlesshand.github.io/dorost-font/spelling-engineering.html)

## بناء الخطوط والمساهمة

[أنشئ نسختك من المستودع](https://github.com/artlesshand/dorost-font/fork) واتّبع [دليل البناء](compiler/README.md). يضم المستودع أداة البناء وجميع قواعد الإصدارين المستقرّين، «نگارش» 4.002 و«املا» 1.300. يتطلّب الإصدار التجريبي المنفصل للإملاء على ويندوز 1.312 RC ملفات تطوير إضافية غير متاحة هنا.

يمكنك [إضافة اختبار أو تعديل](CONTRIBUTING.md) أو [الإبلاغ عن مشكلة](https://github.com/artlesshand/dorost-font/issues/new/choose) بإرسال مثال قصير مع تصحيحه بعد حذف أي معلومات خاصة.

## التراخيص

تخضع شيفرة أداة البناء لترخيص [MIT](compiler/LICENSE)، والبيانات المعجمية المعدّلة لترخيص [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

يستند «درست» إلى خطّي [استعداد](https://github.com/aminabedi68/Estedad) و[وزيرمتن](https://github.com/rastikerdar/vazirmatn). عند إعادة توزيع الخطوط، أرفق [ترخيص SIL OFL 1.1](OFL.txt) و[ترخيص استعداد](Estedad-OFL.txt) وإشعارات [الكتابة](NOTICES.txt) و[الإملاء](spelling/NOTICES.txt).

</div>
