"""Build optional editable Word documents. Run from src with the extracted spelling directory."""
from io import BytesIO
from pathlib import Path
from struct import pack_into, unpack_from
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo
from uuid import uuid5, NAMESPACE_URL
import sys

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.DefaultTable import DefaultTable
from compact import build, u
from word_sample import document, relationships, R
LINES = ("تلیزون را روشن کن.", "از شدت ابدوه گریه کرد.", "مراقبس خودت باش.", "از او مراقبس کن.")

ROOT = Path(__file__).resolve().parents[1]


def direct_spelling(raw):
    # In Word the nested matcher cannot reliably read beyond its three-letter
    # parent. Expose each existing child in calt, in dictionary order. All
    # competing phrases sharing a prefix already live in the same child.
    def read(p):
        return unpack_from('>H', raw, p)[0]

    def array(p):
        return unpack_from(f'>{read(p)}H', raw, p + 2)

    script, features, lookups = unpack_from('>3H', raw, 4)
    calt, = [i for i in range(features + 6, features + 6*read(features) + 1, 6)
             if raw[i-4:i] == b'calt']
    active = array(features + read(calt) + 2)
    assert len(active) == 7
    router = lookups + array(lookups)[active[4]]
    children = set()
    assert read(router) == 7
    for off in array(router + 4):
        ext = router + off
        assert read(ext + 2) == 5
        sub = ext + unpack_from('>I', raw, ext + 4)[0]
        assert read(sub) == 2
        for d in array(sub + 6):
            if not d:
                continue
            for offset in array(sub + d):
                row = sub + d + offset
                assert (read(row), read(row+2), read(row+8)) == (3, 1, 0)
                children.add(read(row + 10))
    assert children == set(range(min(children), active[4]))
    indices = (*active[:4], *sorted(children), *active[-2:])
    block = u(0, len(indices), *indices)
    data = bytearray(raw[:lookups] + block + raw[lookups:])
    # Script and feature records can point past the lookup list in packed GSUB.
    for base in (script, features):
        assert base + 2 + read(base)*6 <= lookups
        for p in range(base + 6, base + 6*read(base) + 1, 6):
            if base + read(p) >= lookups:
                pack_into('>H', data, p, read(p) + len(block))
    pack_into('>H', data, calt, lookups - features)
    pack_into('>H', data, 8, lookups + len(block))
    return bytes(data)


def writing_layout():
    from foundation import f as layer
    from estedad import apply, position_warnings
    from soft import prepare, add_joins
    from pack_context import optimize
    source = BytesIO()
    layer.save(source)
    targets = []
    font = apply(build(source, pack_targets=targets, word=True))
    position_warnings(font)
    add_joins(font, prepare(font))
    optimize(font, targets)
    return font


def embedded(rows, family, font):
    # ECMA-376 obfuscated font part. Word restores the first 32 bytes using
    # the reversed GUID. Keep the entire font so edits can use any rule.
    key = uuid5(NAMESPACE_URL, family + font['name'].getDebugName(5))
    data = BytesIO()
    font.save(data)
    payload = data.getbuffer()
    for i in range(32):
        payload[i] ^= key.bytes[15-i%16]
    with ZipFile(BytesIO(document((family, text) for text in rows))) as doc:
        files = {k:doc.read(k).decode() for k in doc.namelist()}
    types = '[Content_Types].xml'
    files[types] = files[types].replace('</Types>', '<Default Extension="odttf" '
        'ContentType="application/vnd.openxmlformats-officedocument.obfuscatedFont"/></Types>')
    table = 'word/fontTable.xml'
    files[table] = files[table].replace('<w:fonts ', f'<w:fonts xmlns:r="{R}" ').replace(
        '</w:font>', f'<w:embedRegular r:id="rId1" w:fontKey="{{{str(key).upper()}}}"/></w:font>')
    files['word/_rels/fontTable.xml.rels'] = relationships([('font','fonts/dorost.odttf')])
    files['word/fonts/dorost.odttf'] = payload
    output = BytesIO()
    with ZipFile(output,'w') as doc:
        for name, value in files.items():
            doc.writestr(ZipInfo(name),value,compress_type=ZIP_DEFLATED)
    return output.getvalue()


def generate(spelling, output, layout):
    output.mkdir(exist_ok=True, parents=True)
    for style in ('Underline','Highlight'):
        for spell in (False, True):
            stem = 'Dorost' + ('Spelling' if spell else '') + style
            path = (spelling if spell else ROOT/'dist') / (stem+'.ttf')
            font = TTFont(path, lazy=True, recalcTimestamp=False)
            assert font['OS/2'].fsType == 0
            if spell:
                rules = direct_spelling(font.reader['GSUB'])
                rows = LINES + ('تلویزیون را روشن کن. از شدت اندوه گریه کرد.',)
            else:
                assert font.getGlyphOrder()[:len(layout.getGlyphOrder())] == layout.getGlyphOrder()
                rules = layout.getTableData('GSUB')
                rows = ('میخواهم یکساعت زودتر برسم.', 'سلام ، دنیا', 'پیرهن بزرگه من',
                        'پلاک ٤٥', 'می‌خواهم یک ساعت زودتر برسم.', 'سلام، دنیا', 'پیرهن بزرگِ من', 'پلاک ۴۵')
            font['GSUB'] = DefaultTable('GSUB')
            font['GSUB'].data = rules
            family = 'Dorost Word ' + ('Spelling ' if spell else '') + style
            for entry in font['name'].names:
                if entry.nameID in (1,3,4,6,16):
                    text = entry.toUnicode().replace('Dorost','DorostWord' if entry.nameID==6 else 'Dorost Word')
                    entry.string = text.encode(entry.getEncoding())
            assert font['name'].getDebugName(1) == family
            dest = output / (stem+'-Word.docx')
            dest.write_bytes(embedded(rows, family, font))
            print(dest, dest.stat().st_size, flush=True)


if __name__ == '__main__':
    generate(Path(sys.argv[1]), ROOT/'dist/word', writing_layout())
