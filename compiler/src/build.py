"""Build Dorost Writing 4.002 with four in-font warning colors."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from budget import check
from compact import build
from estedad import apply,position_warnings
from webfont import optimize
from fontTools.ttLib import TTFont
from io import BytesIO
import json
import uharfbuzz as hb

# The original frozen 2.4 layout has only one warning target. Recompile
# the foundation even for legacy invocations with --frozen.
from foundation import f as layer
base=BytesIO()
layer.save(base)
pack_targets=[]
f=build(base,pack_targets=pack_targets)
f=apply(f)
from family import name_family
name_family(f,"Underline")
# Isolated Arabic presentation forms are separate code points, but use the
# same ink as the unjoined Arabic letters. Reuse their existing warnings.
for cmap in f['cmap'].tables:
 if cmap.isUnicode() and hasattr(cmap,'cmap'):
  for old,base_cp in [(0xfed9,0x643),(0xfeef,0x649),(0xfef1,0x64a)]:
   if old in cmap.cmap:cmap.cmap[old]=cmap.cmap[base_cp]
position_warnings(f)
from soft import prepare,add_joins
base_order=f.getGlyphOrder()[:]
groups=prepare(f)
from foundation import rules
def makefont(f):
 b=BytesIO();f.save(b);return hb.Font(hb.Face(b.getvalue()))
def shape(s,font):
 b=hb.Buffer();b.add_str(s);b.guess_segment_properties();b.language='fa';hb.shape(font,b);return [f.getGlyphName(i.codepoint) for i in reversed(b.glyph_infos)]
positive=['تخم مرغ','میوه هاشون','عالى','اولاً خوبه!!','درکل','چرا؟؟','بنظرم','غذارو','تو میدانی که او رفت','میکنه','میدم','میافتد','پایینتر','خامه ای','بی مزه','می تونم','سلام.دنیا','سلام ، دنیا','سلام،دنیا','سلام؛خوبی','سلام؟بله','بله!نه','پاسخ:بله','سلام.بعد','درود?','سلام,','سلام;','« سلام»','«سلام »','«سلام. »','( سلام)','(سلام )','الف(ب)','«سلام»گفت','سلام  دنیا','سلام،  دنیا','سلام،،','کارتن هایشان','پُرکار ترین','كتاب','علي','گفت:«سلام»']
negative=['ساندویچ هات داگ','اش','نان … خامه','خیلی خوب … ممنون','تازه بود …','مؤدب','بادام‌زمینی','عالی','کلاً','آوردن','خوبه...','این بار','آب','در کل','حرفهای او','تحقیق میدانی','برگهای درخت','از آن پس نمیرم','نمودهای ظاهری','هم زمان تحویل','خریدهای من','کردهای عراق','نامهای','ه.ق.','یو.اس.بی','خوب بود ;)','میگو','میوه','میلیون','میزان','میان','میهن','میمون','سلام، دنیا!','سلام؛ خوبی؟','پاسخ: «بله.»','خانه‌ها','چاهها','کتابها','کتاب‌ها','باغها','گرهها','کوهها','بهتر','بیشترین','کمتر','کهتر','مهتر','کلانتر','میدان','میوه','میانه','میهمان','همکار','همراه','همسایه','می‌خواهم','مرا صدا کن.','این هایکو زیباست.','حتماً','مثلاً','۳.۱۴','۱۲:۳۰','سه (۳) نفر','دوست دارم.','آنها','آن‌ها','دانش‌آموزان می‌توانند خانه‌های بزرگ‌تر را ببینند.','سلام، خوبی؟ گفت: «بله، خوبم.»','لطفاً از مسئول جلسه درباره برگزاری آن سؤال کنید.']
positive+=['کتابه من','دوسته من','عشقه من','اسمه تو','رنگه آبی','حاله من','ماله من','این خوبِ','این کتابِ','این خوبِ!','خوده مدرسه','مثله همیشه']
negative+=['خانهٔ من','کتابِ من','این خوبه','این کتابه','این خوبِ من','این کتابِ من','درسته','مثل همیشه','مثله شدن','زمانه این','حقه بازی','خوبِ_من','کتابه منم','بهتره من برم','یک ماهه اینجام']
positive+=['پیرهن بزرگه من.','پیراهن بزرگه من.','کتاب قدیمیه خودم','لباس قرمزه تو','امروز خیلی باهوشِ!','اون دانشمندِ','مثله خورشید','عینه همیم']
negative+=['پیرهن بزرگِ من.','پیراهن بزرگ من.','این پیرهن بزرگه.','اون بزرگه من کوچیکم','لباس بزرگه منصور','پیام بده من میام','کتابِ جدیدِ من','خیلی باهوشه!','دانشمندِ ایرانی','دانشمندِ‌ ایرانی','مثله کردن','مثله شدن','اللهِ','دانشمندِ_ایرانی','دانشمندِ۱۲']
positive+=['خوده انگلیسی','هوایه سرد','کتاب زرده مامانم','کاپشن گشاده من','اون باهوشِ، من نه','باهوشِ...','بدونه تردید','عینه خورشید']
negative+=['دسته دشمن','دسته مردم','دسته خودش','مثله خواهد شد','به عینه دیدم','مثله کنید','ماله بکشن','ماله کشیه','هوای سرد','کاپشن گشادِ من','اون باهوشه، من نه','مثله شدنش','ماله کشی','ماله بکش','پایه میز','بدونه که','کتابِ من','باهوشِ من','این کاپشن گشاده.']
positive+=['بخاطرش','بنظرت','سلام  ، دنیا','سره سوزن']
negative+=['می‌خواستم','به نظر تو','سلام، دنیا','سر سوزن','ساندویچ']
positive+=['اين','ايران','هيچ','درموردش','سالها','سره بریده']
negative+=['این','ایران','هیچ','گذاشتم','در موردش','سال‌ها','پ.ن','ج.ا','خوبم :)','بد شد :(']
# The shipped 3.704 clause guard already treats Persian comma as a break.
positive+=['دانشمندِ،','آبیِ','خُبِ','اشتباهِ','بویه کاغذ','از سره توالت','بدونه حجاب','مثله اب']
negative+=['دانشمندِ بزرگ،','دسته دسته خودتون','باید بدونه درد','مثله می‌شوند','آبیِ آسمان','خوده بکنه']
negative+=['تلوزیون','تلیزون','ابدوه','تأطیل','گزاشتم','غدا','کیفییت','منن رفتم']
positive+=list('٤٥٦')
negative+=['٠١٢٣٧٨٩','۰۱۲۳۴۵۶۷۸۹','0123456789','۱۴۰۵/۰۱/۰۴']
with TemporaryDirectory(dir='../dist') as stage:
 for ext in ('ttf','woff2'):
  if ext=='woff2':
   web=build(base,web=True)
   assert web.getGlyphOrder()==base_order
   f['GSUB']=web['GSUB']
  add_joins(f,groups)
  if ext=="ttf":
   from pack_context import optimize as pack_rules
   pack_rules(f,pack_targets)
  path=Path(stage)/('DorostUnderline.'+ext)
  f.flavor=None if ext=='ttf' else ext
  f.save(path)
  if ext=="woff2":optimize(path)
  check(path)
  loaded=TTFont(path);loaded.flavor=None
  font=makefont(loaded)
  def flagged(s):return any(g in f['COLR'].ColorLayers for g in shape(s,font))
  for text in ('پیرهن بزرگه من.','پیراهن بزرگه من.'):
   buf=hb.Buffer();buf.add_str(text);buf.guess_segment_properties();buf.language='fa';hb.shape(font,buf)
   assert [i.cluster for i in buf.glyph_infos if f.getGlyphName(i.codepoint) in f['COLR'].ColorLayers]==[text.index('ه من')]
  bad=[k for k in list(rules)+positive if not flagged(k)]
  false=[k for k in list(rules.values())+negative if flagged(k)]
  print(ext,len(rules),len(positive),len(negative),bad[:20],false[:20])
  assert not bad and not false
 for path in Path(stage).glob('DorostUnderline.*'):
  path.replace(Path('../dist')/path.name)
