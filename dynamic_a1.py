"""Explicit bindings for the bundled A1 template. Unknown templates fail closed."""
import re
from datetime import datetime
from pathlib import Path

IDS={'header':'52b5e55b','title':'0fa114e3','declaration':'7c204b3e','author':'dfd6f0b3','head':'b144850e','director':'5dd7e94f','scale':'d36c5c71','instructions':'656facda','legend_text':'f218f220','heading':'140d8138','frame':'856a3e25'}
REMOVE={'9805a17d','bbd09943','4d4bf8d8','ca2624c6','656facda','1f3c9ed8','a8ad85e6'}

def bind_a1(root, values, kaeks, *, emblem=None):
    from .release_support import case_identifiers, compiler_lines, validate_service
    validate_service(values,values.get('service_confirmed') is True)
    date=datetime.strptime(values['date'],'%d-%m-%Y').strftime('%d-%m-%Y')
    code=values['dossier']
    if not re.fullmatch(r'[a-z0-9_]{1,11}v[0-9]{3}',code):raise ValueError('Α1: μη έγκυρη κωδική ονομασία')
    if not kaeks or any(not re.fullmatch(r'\d{12}',k) for k in kaeks):raise ValueError('Α1: μη έγκυρα ΚΑΕΚ')
    items={}
    for e in root.findall('LayoutItem'):
        k=e.get('uuid','').strip('{}').split('-')[0]
        if k in items:raise ValueError('Α1: διπλό UUID')
        items[k]=e
    expected=set(IDS.values())|REMOVE
    if expected-set(items):raise ValueError('Α1: μη αναγνωρισμένο πρότυπο. Χρησιμοποιήστε το αρχικό QPT.')
    if any(k not in expected for k,e in items.items() if e.get('labelText','')):raise ValueError('Α1: άγνωστο πεδίο κειμένου στο πρότυπο')
    for k in REMOVE:root.remove(items[k])
    emblem=Path(emblem) if emblem is not None else Path(__file__).parent/'a2_rc20_preview'/'assets'/'Coat_of_Arms_of_Greece_(Ministries).svg'
    emblems=[item for item in root.findall('LayoutItem') if 'Coat_of_Arms' in item.get('file','')]
    if len(emblems)!=1 or not emblem.is_file():raise ValueError('Δεν βρέθηκε το εθνόσημο Α1.')
    emblems[0].set('file',str(emblem.resolve()))
    def setlabel(key,text,x,y,w,h,pt=9):
        e=items[IDS[key]];e.set('labelText',text);e.set('id','DGMDY_A1_'+key.upper());e.set('htmlState','0');e.set('position',f'{x},{y},mm');e.set('positionOnPage',f'{x},{y},mm');e.set('size',f'{w},{h},mm');e.set('marginX','1');e.set('marginY','1');e.set('valign','32');e.set('referencePoint','0')
        style=e.find('text-style')
        if style is not None:style.set('fontFamily','Arial');style.set('fontSize',str(pt))
    def v(k):return str(values.get(k,'')).strip()
    head='\n'.join(filter(None,['ΥΠΟΥΡΓΕΙΟ ΠΕΡΙΒΑΛΛΟΝΤΟΣ ΚΑΙ ΕΝΕΡΓΕΙΑΣ','ΓΕΝΙΚΗ ΓΡΑΜΜΑΤΕΙΑ ΔΑΣΩΝ',v('inspection'),v('service'),v('department')]))
    setlabel('header',head,10,51,158,32,9)
    setlabel('heading','ΔΙΑΓΡΑΜΜΑ ΔΑΣΙΚΟΥ ΧΑΡΤΗ',10,85,158,10,10)
    # Preserve the map's space; put case metadata in the vacated instruction block.
    title='ΔΙΑΓΡΑΜΜΑ ΔΑΣΙΚΟΥ ΧΑΡΤΗ — '+code+'\n'+case_identifiers(kaeks,v('submit_code'),columns=10)
    setlabel('title',title,180,8,640,17,9)
    identifiers=case_identifiers(kaeks,v('submit_code'),columns=3)
    setlabel('declaration','Στοιχεία υπόθεσης\nΚωδικός: '+code+'\nΑγωγή: '+v('lawsuit')+'\n'+('Νέα αγωγή: '+v('new_lawsuit')+'\n' if v('new_lawsuit') else '')+identifiers+'\nΘέση: '+v('location')+'\nΤ.Κ.: '+v('tk')+' | Δ.Ε.: '+v('de')+'\nΑπόφαση κύρωσης: '+v('ratification')+'\n'+v('seat')+' — '+date+'\nΠΡΟΣΧΕΔΙΟ — ΟΧΙ ΓΙΑ ΥΠΟΒΟΛΗ',10,98,158,126,9)
    setlabel('author','Ο ΣΥΝΤΑΞΑΣ\n'+compiler_lines(values),10,334,158,48,10)
    setlabel('head','Ο ΠΡΟΪΣΤΑΜΕΝΟΣ ΤΜΗΜΑΤΟΣ\n'+(v('supervisor')+'\n'+v('supervisor_role') if v('supervisor') else '……………'),10,390,158,55,10)
    setlabel('director','Ο ΔΙΕΥΘΥΝΤΗΣ\n'+(v('director')+'\n'+v('director_role') if v('director') else '……………'),10,455,158,55,10)
    setlabel('scale','ΚΛΙΜΑΚΑ — βλ. γραφική κλίμακα',199,510,160,10,9)
    from .map_scale import normalize_template_extent
    normalize_template_extent(root)
    return {k:items[IDS[k]].get('labelText','') for k in ('header','title','declaration','author','head','director','scale')}
