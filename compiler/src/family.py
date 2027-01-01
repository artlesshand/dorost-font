"""Use distinct family names so both regular faces can be installed together."""
def name_family(font, style, version='4.002'):
    family = 'Dorost ' + style
    names = {1:family, 3:family+' Regular '+version, 4:family+' Regular',
             5:'Version '+version, 6:'Dorost'+style+'-Regular', 16:family}
    for entry in font['name'].names:
        if entry.nameID in names:
            entry.string = names[entry.nameID].encode(entry.getEncoding())
    font['head'].fontRevision = float(version)
