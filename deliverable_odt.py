"""Exact-source ODT letter; no rebuilding of paragraphs, tables or images."""
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
from xml.dom import minidom
import re, io

from hashlib import sha256
from datetime import datetime
import copy

TEMPLATE_SHA256 = '6e2a7fdd62a528cfdabfdef7010c68ffef073d9355c05b4a8bb2def95cd3127a'
EXTRA = {
    'inspection_full':'Πλήρης τίτλος Επιθεώρησης', 'directorate_full':'Πλήρης τίτλος Διεύθυνσης',
    'department_full':'Πλήρης τίτλος Τμήματος', 'coordination':'Διεύθυνση Συντονισμού',
    'address':'Ταχυδρομική διεύθυνση', 'post_city':'ΤΚ και πόλη', 'contact':'Πληροφορίες',
    'phone':'Τηλέφωνο υπηρεσίας', 'email':'Email υπηρεσίας', 'recipient':'Παραλήπτης',
    'rec_address':'Διεύθυνση παραλήπτη', 'rec_post_city':'ΤΚ και πόλη παραλήπτη',
    'rec_phone':'Τηλέφωνο παραλήπτη', 'rec_email':'Email παραλήπτη',
    'municipality':'Δήμος (γενική)', 'toponym':'Θέση', 'body_service':'Υπηρεσία (στο κυρίως κείμενο)',
    'author_acc':'Συντάκτης (αιτιατική)', 'directorate_genitive':'Διεύθυνση υπογράφοντος (γενική, με άρθρο)',
    'director_qualification':'Πρόσθετος τίτλος υπογράφοντος',
    'submission_date':'Ημερομηνία ηλεκτρονικής υποβολής (ΗΗ-ΜΜ-ΕΕΕΕ)',
    'proposal_number':'Αριθμός πρότασης αγωγής', 'proposal_date':'Ημερομηνία πρότασης αγωγής (ΗΗ-ΜΜ-ΕΕΕΕ)',
}
DEFAULTS = dict.fromkeys(EXTRA,'')
PROFILE_KEYS=set(EXTRA)-{'municipality','toponym','author_acc','inspection_full','directorate_full',
                         'submission_date','proposal_number','proposal_date'}

def approved_template(data):
    if sha256(data).hexdigest()!=TEMPLATE_SHA256:
        raise ValueError('Επιλέξτε το εγκεκριμένο παραμετροποιημένο πρότυπο Τ28 στο Βήμα 01.')
    return data

def nodes(n):
    if n.nodeType==n.TEXT_NODE: yield n
    for c in n.childNodes:yield from nodes(c)
def text(n):return ''.join(c.data for c in nodes(n))
def patch(p,old,new,count=1):
    """Replace exact text ranges, retaining all existing span/paragraph properties."""
    ns=list(nodes(p)); s=''.join(n.data for n in ns)
    if s.count(old)!=count:raise ValueError('Ασυμφωνία αυθεντικού προτύπου: '+old)
    starts=[m.start() for m in re.finditer(re.escape(old),s)]
    for start in reversed(starts):
        end=start+len(old); pos=0; inserted=False
        for n in ns:
            q=pos+len(n.data)
            if q>start and pos<end:
                a=max(0,start-pos); b=min(len(n.data),end-pos)
                n.data=n.data[:a]+(new if not inserted else '')+n.data[b:];inserted=True
            pos=q

def defaults_for(case, profile, old):
    d=dict(DEFAULTS)
    for k,src in [('inspection_full','inspection'),('directorate_full','service'),('department_full','department'),('body_service','service'),('author_acc','author'),('contact','author')]:d[k]=case.get(src,'')
    d.update({k:v for k,v in profile.items() if k in PROFILE_KEYS})
    d.update({k:v for k,v in old.items() if k in EXTRA})
    for key, source in [('toponym','location'),('municipality','municipality')]:
        if not old.get(key):
            d[key]=case.get(key) or case.get(source,'')
    # Actual case identity takes precedence over a previously saved letter profile.
    for k,src in [('inspection_full','inspection'),('directorate_full','service')]:d[k]=case.get(src,'')
    return d

def newer_versions(root,stem):
    m=re.fullmatch(r'(.*v)(\d{3})',stem,re.I)
    if not m:raise ValueError('Μη έγκυρος κωδικός έκδοσης.')
    base=Path(root)/'05_exports'/'PARADOTEA'
    return sorted({p.stem for p in base.rglob('*.dxf') if re.fullmatch(re.escape(m[1])+r'\d{3}',p.stem,re.I) and int(p.stem[-3:])>int(m[2])})

def _enumeration(n):
    letters='ΑBΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ'
    label=''
    while n:
        n,i=divmod(n-1,len(letters))
        label=letters[i]+label
    return label


def _date(value, label):
    try:
        if not re.fullmatch(r'[0-9]{2}-[0-9]{2}-[0-9]{4}',value):
            raise ValueError()
        return datetime.strptime(value,'%d-%m-%Y')
    except ValueError:
        raise ValueError('Μη έγκυρη ημερομηνία '+label+' (ΗΗ-ΜΜ-ΕΕΕΕ).') from None


def values_for(case, extra, stem, kaeks, dkamks, *, warnings=None):
    warnings=[] if warnings is None else warnings
    kahy=case.get('submit_code','').strip()
    if not re.fullmatch(r'[1-9][0-9]*',kahy):
        warnings.append('ΚΑΗΥ: κενός ή μη έγκυρος.')
        kahy=''
    if case.get('kaek') and set(re.findall(r'[0-9]{12}',case['kaek']))!=set(kaeks):
        warnings.append('Τα καταχωρισμένα ΚΑΕΚ διαφέρουν από την ενεργή επιλογή. Χρησιμοποιήθηκε η ενεργή επιλογή.')
    kaeks=[k for k in kaeks if re.fullmatch(r'[0-9]{12}',k)]
    dkamks=[k for k in dkamks if re.fullmatch(r'[0-9]{15}',k)]
    if not kaeks:
        warnings.append('ΚΑΕΚ: κενό.')
    if not dkamks:
        warnings.append('DKAMK: κενό.')
    v={k:str(extra.get(k,'')).strip() for k in EXTRA}
    def optional_date(key,label):
        if not v[key]:
            warnings.append('Λείπει η ημερομηνία '+label+'.')
            return None
        try:
            return _date(v[key],label)
        except ValueError as exc:
            warnings.append(str(exc))
            return None
    date=optional_date('submission_date','υποβολής')
    proposal=optional_date('proposal_date','πρότασης αγωγής')
    if not re.fullmatch(r'[0-9]+',v['proposal_number']):
        warnings.append('Αριθμός πρότασης αγωγής: κενός ή μη έγκυρος.')
        v['proposal_number']=''
    phone=v.pop('phone')
    prefix,separator,number=phone.rpartition(' ')
    if not separator:
        prefix,number=phone,''
    v.update(inspection=case.get('inspection',''),directorate=case.get('service',''),
             department=v.pop('department_full'),director=case.get('director',''),
             director_role=case.get('director_role',''),phone_prefix=prefix,phone_number=number)
    del v['inspection_full'],v['directorate_full'],v['submission_date'],v['proposal_date']
    required={'municipality','author_acc','recipient','director','director_role','directorate_genitive',
              'body_service','inspection','directorate'}
    missing=[EXTRA.get(k,k) for k in sorted(required) if not v[k]]
    for key,label in (('lawsuit','Αριθμός αγωγής'),('de','Δημοτική Ενότητα'),('tk','Τοπική Κοινότητα')):
        if not case.get(key):
            missing.append(label)
    if missing:
        warnings.append('Λείπουν στοιχεία διαβιβαστικού: '+', '.join(missing))
    month=date.strftime('%m') if date else ''
    v.update(ahy_day=date.strftime('%d') if date else '',ahy_month_tens=month[:1],
             ahy_month_units=month[1:],ahy_year=date.strftime('%Y') if date else '',
             ahy_month_year=date.strftime('%m-%Y') if date else '',proposal_date=proposal.strftime('%d-%m-%Y') if proposal else '',
             kahy=kahy,kaek=', '.join(dict.fromkeys(kaeks)),
             dkamk=', '.join(f'{_enumeration(i)}) {k}' for i,k in enumerate(dict.fromkeys(dkamks),1)),
             de=case.get('de',''),tk=case.get('tk',''),lawsuit=case.get('lawsuit',''))
    return {**{k.upper():val for k,val in v.items()},'CODE':stem}


def generate(template, folder, v, submitted=False):
    # Keep the optional argument for callers of the previous release.
    if not re.fullmatch(r'd[0-9]{6}(?:_n[0-9]{2}|_)v[0-9]{3}',v.get('CODE',''),re.I):
        raise ValueError('Μη έγκυρη ενεργή έκδοση DXF.')
    if any(not isinstance(x,str) or any(ord(c)<32 for c in x) or '[[' in x for x in v.values()):
        raise ValueError('Μη αποδεκτός χαρακτήρας μεταβλητής.')
    data=approved_template(Path(template).read_bytes())
    result=io.BytesIO()
    with ZipFile(io.BytesIO(data)) as source, ZipFile(result,'w') as destination:
        document=minidom.parseString(source.read('content.xml'))
        for node in nodes(document):
            node.data=re.sub(r'\[\[([A-Z_]+)\]\]',lambda match:v[match[1]],node.data)
        xml=document.toxml(encoding='UTF-8')
        for item in source.infolist():
            destination.writestr(copy.copy(item),xml if item.filename=='content.xml' else source.read(item.filename))
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    for n in range(1,1000):
        dest=folder/f"{v['CODE']}_DIAVIVASTIKO_REVIEW_v{n:03d}.odt"
        try:
            with dest.open('xb') as stream:
                stream.write(result.getvalue())
            return dest
        except FileExistsError:
            continue
    raise ValueError('Εξαντλήθηκαν οι εκδόσεις διαβιβαστικού.')
