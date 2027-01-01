"""Generate localized static pages from Persian originals and shared messages."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[1]
pages=['index','dorost','spelling','guide']
messages=json.loads((root/'i18n/messages.json').read_text())
langs={'fa':'فارسی','en':'English','ar':'العربية'}
site='https://artlesshand.github.io/dorost-font/'
repo='https://github.com/artlesshand/dorost-font'
source={'fa':'متن‌باز در گیت‌هاب','en':'Open source on GitHub','ar':'مفتوح المصدر على غيت هب'}
copy={
 'fa':('درست متن‌باز است','کد کامپایلر و همهٔ قواعد نسخه‌های پایدار نگارش ۴٫۰۰۲ و املا ۱٫۳۰۰ در گیت‌هاب منتشر شده‌اند. می‌توانید قواعد را تغییر دهید و هر دو قلم را بسازید.','راهنمای ساخت','مشارکت'),
 'en':('Open source','The compiler and complete rules for Writing 4.002 and Spelling 1.300 are on GitHub. Fork the project, edit the rules and build both fonts.','Build the fonts','Contribute'),
 'ar':('مشروع مفتوح المصدر','شيفرة أداة البناء وجميع قواعد الإصدارين المستقرّين للكتابة 4.002 والإملاء 1.300 متاحة على غيت هب. يمكنك نسخ المشروع وتعديل القواعد وبناء الخطّين.','دليل البناء','المساهمة')}
def filename(page,lang):
 return page+('' if lang=='fa' else '-'+lang)+'.html'

def block(html):
 return '<!-- locale -->'+html+'<!-- /locale -->'

def translated(text,lang):
 # Translate complete text nodes and quoted attributes. Keep Persian samples
 # and all non-UI JavaScript intact, including the font loading probe.
 idx=0 if lang=='en' else 1
 def string(match):
  quote,key=match.groups()
  if key=='درست' and quote=="'":return match[0]
  if key not in messages:return match[0]
  return quote+messages[key][idx]+quote
 def fragment(match):
  part=match[0]
  key=part.strip()
  if key in messages:return part.replace(key,messages[key][idx])
  if re.search('[آ-ی]',part):
   return re.sub(r"""(["'])([^"'\n]*[آ-ی][^"'\n]*)\1""",string,part)
  return part
 return re.sub(r'<[^>\n]+>|[^<\n]+',fragment,text)

def render(page,original,lang):
 s=original
 if lang!='fa':
  s=translated(s,lang)
  s=s.replace('lang="fa" dir="rtl"', 'lang="'+lang+'" dir="'+('ltr' if lang=='en' else 'rtl')+'"',1)
  s=s.replace('fa_IR','en_US' if lang=='en' else 'ar_SA')
  s=s.replace('<span>Version </span>', '').replace('<span>الإصدار </span>','').replace('<span></span>','')
  s=s.replace('media/film.js','media/film-'+lang+'.js').replace('media/download.js','media/download-'+lang+'.js')
  for other in pages:
   s=s.replace(other+'.html',filename(other,lang))
  if page=='index':
   s=s.replace(site+'"',site+filename(page,lang)+'"')
  if lang=='en':
   s=re.sub(r'(?<= )(ي|ك|٤٥٦)(?=[ .,])',r'<bdi>\1</bdi>',s)
   s=s.replace('Michael’s post</a>،','Michael’s post</a>,')
   s=s.replace('the <bdi>Format</bdi> settings and enable','the <bdi>Format</bdi> menu to select')
   s=s.replace('menu to select <bdi>Make Rich Text</bdi> command.', 'menu to select <bdi>Make Rich Text</bdi>.')
  else:
   s=s.replace('قائمة <bdi>Format</bdi> وفعّل','قائمة <bdi>Format</bdi> اختر')
  s=s.replace('</bdi> .','</bdi>.').replace('</a> .','</a>.')
  s=s.replace('id="editor"', 'id="editor" lang="fa" dir="rtl"').replace('id="corrected"', 'id="corrected" lang="fa" dir="rtl"')
  s=s.replace('class="proof-word"', 'lang="fa" dir="rtl" class="proof-word"')
  s=s.replace('class="example row"', 'lang="fa" class="example row"')
  if page=='spelling':
   s=s.replace('<span class="row">','<span class="row" lang="fa" dir="rtl">').replace('<option>','<option lang="fa" dir="rtl">')
 links=[]
 for code,label in langs.items():
  current=' aria-current="page"' if lang==code else ''
  links.append(f'<a href="{filename(page,code)}" lang="{code}" hreflang="{code}"{current}>{label}</a>')
 chooser='<div class="languages" dir="ltr">'+' '.join(links)+'</div>'
 s=s.replace('</header>',block(chooser)+'</header>',1)
 head='\n'.join(f'<link rel="alternate" hreflang="{code}" href="{site}{filename(page,code)}">' for code in langs)
 if page=='guide':head+=f'\n<link rel="canonical" href="{site}{filename(page,lang)}">'
 head+='\n<link rel="stylesheet" href="media/locales.css">'
 s=s.replace('<link rel="stylesheet" href="media/type.css">','<link rel="stylesheet" href="media/type.css">'+block(head))
 badge=f'<a class="source-link" href="{repo}/tree/main/compiler">{source[lang]}</a>'
 if page=='index':
  s=s.replace('<h1>',block(badge)+'<h1>',1)
 elif page=='guide':
  s=s.replace('</h1>','</h1>'+block(badge),1)
 else:
  s=s.replace('</p>\n  <h1>',block('<span class="source-dot"> · </span>'+badge)+'</p>\n  <h1>',1)
 title,desc,build,contribute=copy[lang]
 section=f'''<section class="source-info" id="source">
 <h2>{title}</h2>
 <div><p>{desc}</p>
 <a href="{repo}/tree/main/compiler">{build}</a> · <a href="{repo}/blob/main/CONTRIBUTING.md">{contribute}</a></div>
</section>'''
 if page=='index' or page=='guide':
  s=s.replace('</main>',block(section)+'</main>')
 assert 'class="source-link"' in s,page
 (root/filename(page,lang)).write_text(s)

for page in pages:
 original=re.sub('<!-- locale -->.*?<!-- /locale -->','',(root/filename(page,'fa')).read_text(),flags=re.S)
 for lang in langs:render(page,original,lang)
for asset in ['download','film']:
 for lang in ['en','ar']:
  src=root/'media'/(asset+'.js')
  src.with_name(f'{asset}-{lang}.js').write_text(translated(src.read_text(),lang))
