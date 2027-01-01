from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from io import BytesIO
import uharfbuzz as hb
f=instantiateVariableFont(TTFont('base.ttf'),{'wght':400})
def makefont(f):
 b=BytesIO();f.save(b);return hb.Font(hb.Face(b.getvalue()))
base=makefont(f)
def shape(s,font=base):
 b=hb.Buffer();b.add_str(s);b.guess_segment_properties();b.language='fa';hb.shape(font,b);return [f.getGlyphName(i.codepoint) for i in reversed(b.glyph_infos)]
import math,json
from fontTools.colorLib.builder import buildCOLR
from colors import palette,spacing_error
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
rules=json.load(open('rules.json'))
from corrections36 import additions
import corrections37
for source,corrected in (*additions(),*corrections37.additions()):
 rules.setdefault(source,corrected)
rules={k:v for k,v in rules.items() if spacing_error(k,v)}
rules['هرچندتا']='هر چند تا'
plural='ها های هایی هایم هایت هایش هایمان هایتان هایشان'.split()
zwnj=f.getBestCmap()[0x200c]
def encoded(k):
 parts=k.split('‌');gs=[]
 for i,part in enumerate(parts):
  if i:gs.append(zwnj)
  gs+=shape(part)
 return tuple(gs)
patterns=sorted({encoded(k) for k in rules},key=lambda x:(-len(x),x))
foreign={shape(p+c+q)[len(p)] for c in 'يكى' for p in ('','ب') for q in ('','ب')}
# Estedad selects elongated Arabic yeh forms before contextual alternates.
# Their Persian counterparts have separate FBxx glyphs.
foreign.update(g for g in f.getGlyphOrder() if g.startswith(('uniFEF3.long','uniFEF4.long')))
def cls(gs):return '['+' '.join(sorted(set(gs)))+']'
def glyphs(chars):return [shape('س'+c)[-1] for c in chars]
punct={'space'}|set(glyphs('،؛؟!.:,…,;?«»()[]'))
import fragments
forms=fragments.letter_classes(f,shape)
# Spelling 1.300 retains the hamza slots from its original drawing base.
import os
if os.getenv("DOROST_BASE") == "spelling":
 foreign_slots = {"uni0625","uni0626","uniFE8B"}
else:
 foreign_slots = set()
marked=sorted(foreign_slots | foreign.union(punct,forms,*patterns)-{zwnj})
layers={}
for g in marked:
 w,l=f['hmtx'][g]
 pen=TTGlyphPen(None)
 n=max(1,round(w/340))
 for i in range(n):
  a,b=round(i*w/n),round((i+1)*w/n)
  if i==0:pen.moveTo((a,-765))
  pen.qCurveTo(((3*a+b)//4,-665),((a+b)//2,-765));pen.qCurveTo(((a+3*b)//4,-865),(b,-765))
 for i in reversed(range(n)):
  a,b=round(i*w/n),round((i+1)*w/n)
  if i==n-1:pen.lineTo((b,-835))
  pen.qCurveTo(((a+3*b)//4,-935),((a+b)//2,-835));pen.qCurveTo(((3*a+b)//4,-735),(a,-835))
 pen.closePath()
 wave=g+'.wave';alt=g+'.warn'
 f['glyf'][wave]=pen.glyph();f['hmtx'][wave]=(w,0)
 pen=TTGlyphPen(f.getGlyphSet())
 for name in [g,wave]:pen.addComponent(name,(1,0,0,1,0,0))
 f['glyf'][alt]=pen.glyph();f['hmtx'][alt]=(w,min(l,0))
 layers[alt]=[(g,65535),(wave,1 if g=='space' else 2 if g in punct else 0)]
# Reserve alternates before feature compilation. Reuse the same monochrome
# composite and wave outline for each color of the same letter.
spaced=sorted(set(marked)-punct)
for suffix,index,letters_to_add in [('.spacing.warn',1,spaced),('.ezafe.warn',3,sorted(forms))]:
 for g in letters_to_add:
  f['glyf'][g+suffix]=f['glyf'][g+'.warn']
  f['hmtx'][g+suffix]=f['hmtx'][g+'.warn']
  layers[g+suffix]=[(g,65535),(g+'.wave',index)]
blue=[g+'.spacing.warn' for g in spaced]

f['COLR']=buildCOLR(layers);f['CPAL']=palette()
letters=sorted(set(shape(' '.join(c+p+c for c in 'بت' for p in 'آابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهیئؤأيك'))+shape(' '.join('آابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهیئؤأيك'))+marked)-{'space'})
letters=sorted(set(letters)-punct)
fea='@L='+cls(letters)+'; @Any='+cls(glyphs('ًٌٍَُِّْٔ')+letters+blue+[g+'.warn' for g in letters if g in marked])+'; lookup Warn { '+' '.join(f'sub {g} by {g}.warn;' for g in marked)+' } Warn; lookup Spacing { '+' '.join(f'sub {g} by {g}.spacing.warn;' for g in spaced)+' } Spacing; feature calt {\n'
# Protect possible copulas before matching. A normal kasra within a word
# or before the following space remains transparent. Restore the mark
# before the existing hekasre rules examine its complete clause context.
from copy import copy
held='kasra.terminal'
f['glyf'][held]=copy(f['glyf']['uni0650'])
f['hmtx'][held]=f['hmtx']['uni0650']
f['GDEF'].table.GlyphClassDef.classDefs[held]=3
fea=fea.replace('@Any=[','@Any=[kasra.terminal ')
fea+="lookup Hold { ignore sub uni0650' @Any; ignore sub uni0650' space; sub @L uni0650' by kasra.terminal; } Hold;\n"
from itertools import groupby
i=0
for _,group in groupby(sorted(patterns,key=lambda x:x[0]),key=lambda x:x[0]):
 group=list(group)
 for j in range(0,len(group),120):
  i+=1
  fea+=f"lookup P{i} {{ ignore sub @Any {group[0][0]}';\n"
  for seq in group[j:j+120]:
   fea+="ignore sub "+" ".join(g+"'" for g in seq)+" @Any;\n"
   action=' lookup Spacing'
   fea+='sub '+' '.join(g+"'" +(action if g not in ('space',zwnj) else '') for g in seq)+';\n'
  fea+=f'}} P{i};\n'
# Keep the noun/adjective میدانی unmarked. Only mark the verb before که.
seq=shape('میدانی')
fea+="lookup Know { ignore sub @Any "+seq[0]+"';\n"
fea+="ignore sub "+" ".join(g+"'" for g in seq)+" space "+" ".join(shape('که'))+" @Any;\n"
fea+="sub "+" ".join(g+"' lookup Spacing" for g in seq)+" space "+" ".join(shape('که'))+"; } Know;\n"
fea+='lookup Foreign { '+' '.join(f'sub {g} by {g}.warn;' for g in sorted(foreign))+' } Foreign;\n'
fea+='lookup Suffix {\n'
for s in sorted(plural+['تر','ترین'],key=len,reverse=True):
 seq=shape(s)
 fea+="ignore sub @Any space "+" ".join(g+"'" for g in seq)+" @Any;\n"
 fea+="sub @Any space "+" ".join(g+"' lookup Spacing" for g in seq)+";\n"
fea+='} Suffix; lookup Punct {\n'
# Exempt abbreviation dots and winks before the general punctuation lookups.
for abbr in ['پ.ن','ج.ا','ه.ق','ه.ش','پ.م','ق.م','ه.خ','بی.ام.دبلیو','یو.اس.بی','اچ.آی.وی','بی.بی.سی','پی.دی.اف','آی.تی','آی.دی','سی.دی','ای.تی.ام','دی.وی.دی','ای.پی','وی.آی.پی']:
 seq=shape(abbr)
 for j,g in enumerate(seq):
  if g=='period':fea+='ignore sub '+' '.join(v+("'" if k==j else '') for k,v in enumerate(seq))+';\n'
for wink in [';)', ';-)', ';(', ';-(']:
 seq=glyphs(wink)
 fea+="ignore sub semicolon' "+' '.join(seq[1:])+';\n'
# Treat colon faces as punctuation art, including repeated parentheses.
for face in [':)',':-)',':(',':-(']:
 seq=glyphs(face)
 fea+="ignore sub colon' "+' '.join(seq[1:])+';\n'
for left,chars,right in [('@Any space','،؛؟!.:',''),('','،؛؟!.:…','@Any'),('@Any',',;?',''),('@Any space',',;?',''),('','«([','space @Any'),('@Any space','»)]',''),('@Any','«([',''),('','»)]','@Any'),('@Any','،؛','uni060C'),('@Any','،؛','uni061B')]:
 fea+=f"sub {left} {cls(glyphs(chars))}' lookup Warn {right};\n"
fea+="sub @Any space' lookup Warn space @Any;\n"
fea+="sub @Any space' lookup Warn space space @Any;\n"
fea+="sub @Any "+cls(glyphs('،؛؟!:.'))+" ' lookup Warn "+cls(glyphs('«(['))+";\n"
fea+="sub "+cls(glyphs('،؛؟!:.…'))+" space "+cls(glyphs('»)]'))+"' lookup Warn;\n"
fea+="sub "+cls(glyphs('»)]'))+" space "+cls(glyphs('،؛؟!:.…'))+"' lookup Warn;\n"
fea+="sub @Any "+cls(glyphs('،؛؟!:'))+" space' lookup Warn space @Any;\n"
# Do not lose a punctuation target when several spaces precede it.
for count in range(2,5):
 fea+='sub @Any '+'space '*count+cls(glyphs('،؛؟!.:,;?'))+"' lookup Warn;\n"
# Repeated punctuation in edited prose. Allow a three-dot ellipsis.
for sym in '؟!،؛':
 g=glyphs(sym)[0]
 fea+=f"sub @Any {g}' lookup Warn {g};\n"
fea+="ignore sub @Any period' period period;\nsub @Any period' lookup Warn period;\n"
fea+="sub @Any period' lookup Warn exclam;\n"
fea+="sub ellipsis' lookup Warn period;\n"
fea+='} Punct; } calt;'
tmp=TTFont();tmp.setGlyphOrder(f.getGlyphOrder());addOpenTypeFeaturesFromString(tmp,fea,tables=['GSUB'])
t=f['GSUB'].table;extra=tmp['GSUB'].table;off=len(t.LookupList.Lookup)
for lk in extra.LookupList.Lookup:
 for st in lk.SubTable:
  st=getattr(st,'ExtSubTable',st)
  for cs in getattr(st,'ChainSubClassSet',[]):
   if cs:
    for rule in cs.ChainSubClassRule:
     for r in rule.SubstLookupRecord:r.LookupListIndex+=off
  for r in getattr(st,'SubstLookupRecord',[]):r.LookupListIndex+=off
  for rs in getattr(st,'ChainSubRuleSet',[]):
   for rule in rs.ChainSubRule:
    for r in rule.SubstLookupRecord:r.LookupListIndex+=off
 t.LookupList.Lookup.append(lk)
t.LookupList.LookupCount=len(t.LookupList.Lookup)
ft=t.FeatureList.FeatureRecord[1].Feature
ft.LookupListIndex.extend(off+i for i in extra.FeatureList.FeatureRecord[0].Feature.LookupListIndex);ft.LookupCount=len(ft.LookupListIndex)
boundaries={held}|set(letters)|set(blue)|{g+'.warn' for g in letters if g in marked}|set(glyphs('ًٌٍَُِّْٔ'))

for r in f['name'].names:
 if r.nameID in [1,3,4,6,16]:r.string={1:'Dorost',3:'Dorost Regular 2.4',4:'Dorost Regular',6:'Dorost-Regular',16:'Dorost'}[r.nameID].encode(r.getEncoding())
f['head'].fontRevision=2.400
f['name'].setName('Version 2.400',5,3,1,1033)

# Factor only after all feaLib lookup indices have been relocated.
from actions import share_actions
share_actions(f, off, (off, off+1))

# Keep tanwin, hamza, maddah, and other structural marks visible. Short vowels, sukun and shadda
# (including combined shadda glyphs) are transparent only in lexical passes.
from fontTools.ttLib.tables.otTables import ClassDef
gdef=f['GDEF'].table
assert gdef.MarkAttachClassDef is None
assert not any(l.LookupFlag & 0xff00 for k in ('GSUB','GPOS') for l in f[k].table.LookupList.Lookup)
import re
gdef.MarkAttachClassDef=ClassDef()
gdef.MarkAttachClassDef.classDefs={n:1 for n,v in gdef.GlyphClassDef.classDefs.items()
    if v==3 and not re.fullmatch(r'uni(?:064[E-F]|065[0-2])+',n)}
# Hold, P1...Pn, Know, Foreign, Suffix and Punct in declaration order.
lexical=extra.FeatureList.FeatureRecord[0].Feature.LookupListIndex
assert len(lexical)==i+5
literal={off+lexical[0]}|{off+j for j in lexical[-2:]}
for number,lookup in enumerate(t.LookupList.Lookup[off:],off):
    if number in literal:continue
    if lookup.LookupType in (5,6) or (lookup.LookupType==7 and lookup.SubTable[0].ExtensionLookupType in (5,6)):
        lookup.LookupFlag |= 0x100
