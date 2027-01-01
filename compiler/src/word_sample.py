"""Generate editable Word fixtures with the Persian run font explicitly set."""
from io import BytesIO
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
W14 = 'http://schemas.microsoft.com/office/word/2010/wordml'


def relationships(parts):
    return ('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + ''.join(f'<Relationship Id="rId{i}" Type="{R}/{kind}" Target="{target}"/>'
                      for i,(kind,target) in enumerate(parts,1)) + '</Relationships>')


def document(rows):
    # Word chooses w:cs for Persian even when the ribbon displays w:ascii.
    # Suppress the editor's spelling squiggles only in these example runs.
    rows = list(rows)
    names = dict.fromkeys(family for family,_ in rows)
    body = []
    for family,text in rows:
        fonts = ' '.join(f'w:{attr}="{family}"' for attr in ('ascii','hAnsi','eastAsia','cs'))
        spacing = 1040 if 'Spelling' in family else 620
        body.append(
            f'<w:p><w:pPr><w:bidi/><w:spacing w:line="{spacing}" w:lineRule="atLeast"/></w:pPr>'
            f'<w:r><w:rPr><w:rFonts {fonts}/><w:noProof/><w:sz w:val="36"/><w:szCs w:val="36"/>'
            '<w:rtl/><w:cs/><w:lang w:val="fa-IR" w:bidi="fa-IR"/>'
            '<w14:contextualAlternates w14:val="1"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>')
    types = [('document','document.main'),('settings','settings'),('fontTable','fontTable')]
    files = {
        '[Content_Types].xml': (
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            + ''.join(f'<Override PartName="/word/{name}.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.{kind}+xml"/>'
                      for name,kind in types) + '</Types>'),
        '_rels/.rels': relationships([('officeDocument','word/document.xml')]),
        'word/_rels/document.xml.rels': relationships([('settings','settings.xml'),('fontTable','fontTable.xml')]),
        'word/settings.xml': (f'<w:settings xmlns:w="{W}"><w:compat><w:compatSetting w:name="compatibilityMode" '
                              'w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat></w:settings>'),
        'word/fontTable.xml': (f'<w:fonts xmlns:w="{W}">' + ''.join(
            f'<w:font w:name="{name}"><w:charset w:val="B2"/><w:family w:val="auto"/>'
            '<w:pitch w:val="variable"/></w:font>' for name in names) + '</w:fonts>'),
        'word/document.xml': (f'<w:document xmlns:w="{W}" xmlns:w14="{W14}" '
                              'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
                              'mc:Ignorable="w14"><w:body>' + ''.join(body) + '</w:body></w:document>')
    }
    data = BytesIO()
    with ZipFile(data,'w') as archive:
        for name,xml in files.items():
            archive.writestr(ZipInfo(name),xml.encode(),compress_type=ZIP_DEFLATED)
    return data.getvalue()
