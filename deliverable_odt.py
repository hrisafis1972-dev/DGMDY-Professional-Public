"""Exact-source ODT letter; no rebuilding of paragraphs, tables or images."""
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
from .xml_input import MAX_XML_BYTES, parse_dom
import re, io
import logging

from hashlib import sha256
from datetime import datetime
import copy

LOGGER = logging.getLogger(__name__)

TEMPLATE_SHA256 = '6e2a7fdd62a528cfdabfdef7010c68ffef073d9355c05b4a8bb2def95cd3127a'
EXTRA = {
    'inspection_full':'Πλήρης τίτλος Επιθεώρησης', 'directorate_full':'Πλήρης τίτλος Διεύθυνσης',
    'department_full':'Πλήρης τίτλος Τμήματος', 'coordination':'Διεύθυνση Συντονισμού',
    'address':'Ταχυδρομική διεύθυνση', 'post_city':'ΤΚ και πόλη', 'contact':'Πληροφορίες',
    'phone':'Τηλέφωνο υπηρεσίας', 'email':'Email υπηρεσίας', 'recipient':'Παραλήπτης',
    'rec_address':'Διεύθυνση παραλήπτη', 'rec_post_city':'ΤΚ και πόλη παραλήπτη',
    'rec_phone':'Τηλέφωνο παραλήπτη', 'rec_email':'Email παραλήπτη',
    'municipality':'Δήμος (γενική)', 'toponym':'Θέση', 'body_service':'Υπηρεσία (στο κυρίως κείμενο)',
    'author_acc':'Συντάκτης (αιτιατική, με άρθρο εφόσον επιθυμείτε)', 'directorate_genitive':'Διεύθυνση υπογράφοντος (γενική, με άρθρο)',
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

DRAFT_NOTICES = (
    '(ΠΡΟΣΧΕΔΙΟ — εκκρεμεί επιβεβαίωση υποβολής)',
    'Η ηλεκτρονική υποβολή και ο ΚΑΗΥ εκκρεμούν προς επιβεβαίωση.',
    'Προβλεπόμενα συνημμένα (εκκρεμεί επιβεβαίωση):',
)

def highlight_draft_notices(document, notices=DRAFT_NOTICES):
    """Style only the three exact draft notices; leave all variable spans intact."""
    style_name = 'DGMDYDraftNotice'
    style = document.createElement('style:style')
    style.setAttribute('style:name', style_name)
    style.setAttribute('style:family', 'text')
    props = document.createElement('style:text-properties')
    props.setAttribute('fo:color', '#C00000')
    props.setAttribute('fo:font-weight', 'bold')
    style.appendChild(props)
    document.getElementsByTagName('office:automatic-styles')[0].appendChild(style)
    for notice in notices:
        matches = [n for n in nodes(document) if notice in n.data]
        if len(matches) != 1 or matches[0].data.count(notice) != 1:
            raise ValueError('Ασυμφωνία σήμανσης προσχεδίου: '+notice)
        n = matches[0]
        before, after = n.data.split(notice, 1)
        parent = n.parentNode
        span = document.createElement('text:span')
        span.setAttribute('text:style-name', style_name)
        span.appendChild(document.createTextNode(notice))
        parent.insertBefore(document.createTextNode(before), n)
        parent.insertBefore(span, n)
        parent.insertBefore(document.createTextNode(after), n)
        parent.removeChild(n)


def defaults_for(case, profile, old):
    d=dict(DEFAULTS)
    for k,src in [('inspection_full','inspection'),('directorate_full','service'),('department_full','department'),('body_service','service'),('contact','author')]:d[k]=case.get(src,'')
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


def _address_fields(v, address_key, city_key, warnings):
    # Only remove the exact, separately confirmed trailing postcode/city.
    # Do not infer the destination or mutate stored profile data.
    address, city = v[address_key], v[city_key]
    marker = r'(?:Τ\s*\.?\s*Κ\s*\.?\s*)?'
    city = re.sub(r'^'+marker, '', city, flags=re.I).strip()
    v[city_key] = city
    if city and re.match(r'^\d{3}\s?\d{2}\b', city):
        suffix = r'(?:[,;]\s*|\s+)'+marker+r'\s*'+r'\s+'.join(re.escape(x) for x in city.split())+r'\s*$'
        match = re.search(suffix, address, flags=re.I)
        if match:
            v[address_key] = address[:match.start()].rstrip(' ,;')
    if re.search(r'(?<!\d)\d{3}\s?\d{2}(?!\d)',v[address_key]):
        warnings.append('Ελέγξτε χωριστά διεύθυνση και ΤΚ/πόλη: '+EXTRA[address_key]+'. Δεν αφαιρέθηκε μη επιβεβαιωμένο στοιχείο.')


def _admin_display(value, prefix, pattern):
    # Preserve the explicitly confirmed administrative text, including multiple
    # selections; add a descriptive label only to a bare name.
    value=str(value or '').strip()
    return value if re.match(pattern,value,re.I) else (prefix+' '+value if value else prefix+' —')


def _prepare_letter_content(document, v, submitted, *, original=False):
    # These are generated-copy-only adjustments to the hash-pinned T28.
    # Keep the header table, emblem, all populated rows and their styles.
    for style in document.getElementsByTagName('style:style'):
        if style.getAttribute('style:name') in {'T16','T17','T18','T19','T20','T23'}:
            props=style.getElementsByTagName('style:text-properties')[0]
            if props.getAttribute('fo:color') != '#0070c0':
                raise ValueError('Ασυμφωνία χρώματος προτύπου.')
            props.setAttribute('fo:color','#000000')
    rows=[row for row in document.getElementsByTagName('table:table-row')
          if row.getAttribute('table:style-name')=='Πίνακας1.15']
    if len(rows)!=1 or text(rows[0]).strip() or any(
        el.tagName not in {'table:table-cell','text:p'} for el in rows[0].getElementsByTagName('*')):
        raise ValueError('Ασυμφωνία κενής γραμμής κεφαλίδας.')
    rows[0].parentNode.removeChild(rows[0])
    for paragraph in document.getElementsByTagName('text:p'):
        current=text(paragraph)
        if current.startswith('ΘΕΜΑ:') and not original:
            patch(paragraph,"'[[KAEK]] '","[[KAEK]]")
        if current.startswith('Σας διαβιβάζουμε'):
            if original:
                # The supplied source has no separator between the variable
                # toponym and the next word. Separate them, without rephrasing.
                patch(paragraph,'[[TOPONYM]]του','[[TOPONYM]] του')
                if re.match(r'^(?:τον|την|το|τους|τις) +', v.get('AUTHOR_ACC',''),re.I):
                    patch(paragraph,'από τον [[AUTHOR_ACC]]','από [[AUTHOR_ACC]]')
            else:
                patch(paragraph,"'[[KAEK]] ’","[[KAEK]]",count=2)
                patch(paragraph,'στην θέση [[TOPONYM]]του Δήμου [[MUNICIPALITY]] της ΔΕ [[DE]] της ΤΚ [[TK]]',
                      'στη θέση [[TOPONYM]] ([[MUNICIPALITY_DISPLAY]], [[DE_DISPLAY]], [[TK_DISPLAY]])')
                patch(paragraph,'από τον [[AUTHOR_ACC]]','από [[AUTHOR_ACC]]')
            if not v.get('PROPOSAL_NUMBER') or not v.get('PROPOSAL_DATE'):
                patch(paragraph,' σε συσχέτιση και συνέχεια με την Πρόταση Αγωγής υπ αριθμ. [[PROPOSAL_NUMBER]]/[[PROPOSAL_DATE]]','')
        if not submitted and current=='[[COORDINATION]]' and not v.get('COORDINATION'):
            patch(paragraph,'[[COORDINATION]]','Διεύθυνση Συντονισμού: —')
        if not submitted:
            for field in ('ADDRESS','POST_CITY','REC_ADDRESS','REC_POST_CITY','REC_PHONE','REC_EMAIL','AUTHOR_ACC'):
                token='[['+field+']]'
                if token in current and not v.get(field):
                    patch(paragraph,token,'—')


def values_for(case, extra, stem, kaeks, dkamks, *, warnings=None, prepared=False):
    warnings=[] if warnings is None else warnings
    kahy=case.get('submit_code','').strip()
    if not re.fullmatch(r'[1-9][0-9]*',kahy):
        warnings.append('ΚΑΗΥ: κενός ή μη έγκυρος.')
        kahy=''
    if case.get('kaek') and set(re.findall(r'[0-9]{12}',case['kaek']))!=set(kaeks):
        warnings.append('Τα καταχωρισμένα ΚΑΕΚ διαφέρουν από την ενεργή επιλογή. Χρησιμοποιήθηκε η ενεργή επιλογή.')
    kaeks=[k for k in kaeks if re.fullmatch(r'[0-9]{12}',k)]
    codes=list(dict.fromkeys(str(k) for k in dkamks))
    dkamks=[k for k in codes if re.fullmatch(r'[0-9]{15}',k)]
    dkas=[k for k in codes if re.fullmatch(r'[0-9]{10}',k)]
    if dkas:
        warnings.append('Υπάρχουν πραγματικοί κωδικοί ΔΚΑ χωρίς DKAMK. Ελέγξτε την πηγή.')
    if len(dkamks)+len(dkas)!=len(codes):
        warnings.append('Υπάρχουν ελλιπείς ή μη έγκυροι κωδικοί δασικού χάρτη.')
    if not kaeks:
        warnings.append('ΚΑΕΚ: κενό.')
    if not dkamks and not dkas:
        warnings.append('DKAMK/ΔΚΑ: κενό.')
    from .letter_state import COMMON, central_letter_fields
    v={k:str(extra.get(k,'')).strip() for k in EXTRA}
    v.update({k:str(case.get(src,'') or '').strip() for k,src in COMMON.items()})
    v.update(central_letter_fields(case))
    _address_fields(v,'address','post_city',warnings)
    _address_fields(v,'rec_address','rec_post_city',warnings)
    def optional_date(key,label):
        if not v[key]:
            warnings.append('Λείπει η ημερομηνία '+label+'.')
            return None
        try:
            return _date(v[key],label)
        except ValueError as exc:
            warnings.append(str(exc))
            return None
    v['submission_date']=str(case.get('submission_date','') or '')
    if prepared:
        # Use the already-entered KAHY issue date only, never infer a submission date.
        date=None
        issue_date=str(case.get('kahy_date') or '').strip().replace('/','-')
        if issue_date:
            try:date=_date(issue_date,'απόδοσης ΚΑΗΥ')
            except ValueError as exc:warnings.append(str(exc))
    else:date=optional_date('submission_date','υποβολής')
    no_proposal=extra.get('no_proposal') is True
    proposal=None if no_proposal else optional_date('proposal_date','πρότασης αγωγής')
    if no_proposal: v['proposal_number']=''
    elif not re.fullmatch(r'[0-9]+',v['proposal_number']):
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
    required={'municipality','toponym','author_acc','recipient','director','director_role','directorate_genitive',
              'body_service','inspection','directorate','address','post_city','contact','email',
              'rec_address','rec_post_city','rec_phone','rec_email','phone_prefix'}
    if not extra.get('no_department'): required.add('department')
    required.add('coordination')  # required service title; no legacy waiver for FINAL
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
             dkamk=', '.join(f'{_enumeration(i)}) {k}' for i,k in enumerate(dkamks+dkas,1)),
             forest_code_label='ΔΚΑ/DKAMK' if dkas and dkamks else ('ΔΚΑ' if dkas else 'DKAMK'),
             de=case.get('de',''),tk=case.get('tk',''),lawsuit=case.get('lawsuit',''))
    v['municipality_display']=_admin_display(v['municipality'],'Δήμος',r'^(?:δ[ήη]μος|δ[ήη]μου)\b')
    v['de_display']=_admin_display(v['de'],'ΔΕ',r'^(?:δημοτικ[ήη]\s+εν[όο]τητα|δ\.?\s*ε\.?)\b')
    v['tk_display']=_admin_display(v['tk'],'ΤΚ',r'^(?:(?:δημοτικ[ήη]|τοπικ[ήη])\s+κοιν[όο]τητα|κοιν[όο]τητα|[τδ]\.?\s*κ\.?)\b')
    if prepared:
        # These tokens follow fixed labels in the original document. Remove
        # only a duplicated administrative class prefix from the variable.
        v['municipality']=re.sub(r'^(?:Δήμος|Δήμου)\s+', '', v['municipality'], flags=re.I)
        v['de']=re.sub(r'^(?:Δημοτικ[ήη]\s+Εν[όο]τητα|Δ\.?\s*Ε\.?)\s+', '', v['de'], flags=re.I)
        v['tk']=re.sub(r'^(?:(?:Δημοτικ[ήη]|Τοπικ[ήη])\s+Κοιν[όο]τητα|[ΤΔ]\.?\s*Κ\.?)\s+', '', v['tk'], flags=re.I)
    return {**{k.upper():val for k,val in v.items()},'CODE':stem,'REVIEW_BLOCKERS':'; '.join(warnings)}


def generate(template, folder, v, submitted=False, *, evidence=None, prepared=False):
    # Preserve the approved template and adapt only identifiable text ranges.
    if not re.fullmatch(r'd[0-9]{6}(?:_n[0-9]{2}|_)v[0-9]{3}',v.get('CODE',''),re.I):
        raise ValueError('Μη έγκυρη ενεργή έκδοση DXF.')
    if any(not isinstance(x,str) or any(ord(c)<32 for c in x) or '[[' in x for x in v.values()):
        raise ValueError('Μη αποδεκτός χαρακτήρας μεταβλητής.')
    if prepared and (submitted or v.get('REVIEW_BLOCKERS') or not re.fullmatch(r'[1-9][0-9]*',v.get('KAHY',''))):
        raise ValueError('Ολοκληρωμένο διαβιβαστικό απαιτεί ΚΑΗΥ και πλήρη στοιχεία: '+v.get('REVIEW_BLOCKERS',''))
    if submitted and (not evidence or not all(k in evidence for k in ('dxf','signed_pdf','ahy','application_report'))):
        raise ValueError('Τελικό διαβιβαστικό απαιτεί ελεγμένα τεκμήρια υποβολής.')
    if submitted:
        if not v.get('COORDINATION','').strip():
            raise ValueError('Απαιτείται πλήρης τίτλος Διεύθυνσης Συντονισμού για τελικό διαβιβαστικό.')
        if v.get('REVIEW_BLOCKERS'):
            raise ValueError('Εκκρεμούν έλεγχοι πληρότητας διαβιβαστικού: '+v['REVIEW_BLOCKERS'])
        from .final_declaration import evidence_hashes
        actual=evidence_hashes(*(Path(evidence[k]['path']) for k in ('dxf','signed_pdf','ahy','application_report')))
        if actual!=evidence or Path(actual['dxf']['path']).stem!=v['CODE'] or not re.fullmatch(r'[1-9][0-9]*',v.get('KAHY','')):
            raise ValueError('Τα τεκμήρια ή η ενεργή έκδοση δεν συμφωνούν.')
        _date(v.get('AHY_DAY','')+'-'+v.get('AHY_MONTH_YEAR',''),'υποβολής')
    data=approved_template(Path(template).read_bytes())
    result=io.BytesIO()
    known_kahy = bool(re.fullmatch(r'[1-9][0-9]*', v.get('KAHY', '')))
    submission_notice = DRAFT_NOTICES[1]
    if known_kahy:
        submission_notice = 'Καταχωρισμένος ΚΑΗΥ (προς επιβεβαίωση από το ΑΗΥ): [[KAHY]]'
        if v.get('AHY_DAY') and v.get('AHY_MONTH_YEAR'):
            submission_notice += ' /[[AHY_DAY]]-[[AHY_MONTH_YEAR]]'
        submission_notice += '. Η ηλεκτρονική υποβολή δεν έχει επιβεβαιωθεί.'
    notices = (DRAFT_NOTICES[0], submission_notice, DRAFT_NOTICES[2])
    with ZipFile(io.BytesIO(data)) as source, ZipFile(result,'w') as destination:
        with source.open('content.xml') as member:
            content_xml = member.read(MAX_XML_BYTES + 1)
        document=parse_dom(content_xml)
        _prepare_letter_content(document,v,submitted or prepared,original=prepared)
        for paragraph in document.getElementsByTagName('text:p'):
            current=text(paragraph)
            if 'με DKAMK το [[DKAMK]]' in current and v.get('FOREST_CODE_LABEL','DKAMK')!='DKAMK':
                patch(paragraph,'με DKAMK το [[DKAMK]]','με '+v['FOREST_CODE_LABEL']+' το [[DKAMK]]')
            if prepared and not v.get('AHY_DAY'):
                if current.startswith('ΘΕΜΑ:'):
                    patch(paragraph,' /[[AHY_DAY]]-[[AHY_MONTH_TENS]][[AHY_MONTH_UNITS]]-[[AHY_YEAR]]','')
                if current.startswith('Σας διαβιβάζουμε'):
                    patch(paragraph,' /[[AHY_DAY]]-[[AHY_MONTH_YEAR]]','')
            if not submitted and not prepared:
                if current.startswith('ΘΕΜΑ:'):
                    patch(paragraph,'κατόπιν ηλεκτρονικής υποβολής με ΚΑΗΥ \xa0[[KAHY]] /[[AHY_DAY]]-[[AHY_MONTH_TENS]][[AHY_MONTH_UNITS]]-[[AHY_YEAR]]',DRAFT_NOTICES[0])
                if current.startswith('Σας διαβιβάζουμε'):
                    patch(paragraph,' και υποβλήθηκε ηλεκτρονικά',' και προορίζεται για ηλεκτρονική υποβολή')
                    patch(paragraph,'Η ηλεκτρονική υποβολή πραγματοποιήθηκε μέσω της ειδικής διαδικτυακής εφαρμογής του «Ελληνικού Κτηματολογίου» και έλαβε Κωδικό Αριθμό Ηλεκτρονικού Υποβαλλόμενου Διαγράμματος (ΚΑΗΥ): [[KAHY]] /[[AHY_DAY]]-[[AHY_MONTH_YEAR]].', submission_notice)
                    patch(paragraph,'Το υποβληθέν διάγραμμα','Το υπό προετοιμασία διάγραμμα')
                if current=='Συνημμένα:':
                    patch(paragraph,'Συνημμένα:',DRAFT_NOTICES[2])
        if not submitted and not prepared:
            highlight_draft_notices(document, notices)
        for node in nodes(document):
            node.data=re.sub(r'\[\[([A-Z_]+)\]\]',lambda match:v[match[1]],node.data)
        xml=document.toxml(encoding='UTF-8')
        for item in source.infolist():
            destination.writestr(copy.copy(item),xml if item.filename=='content.xml' else source.read(item.filename))
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    for n in range(1,1000):
        stage='FINAL' if submitted or prepared else 'REVIEW'
        dest=folder/f"{v['CODE']}_DIAVIVASTIKO_{stage}_v{n:03d}.odt"
        try:
            with dest.open('xb') as stream:
                stream.write(result.getvalue())
            return dest
        except FileExistsError:
            LOGGER.debug("ODT version already exists; trying the next version.")
            continue
    raise ValueError('Εξαντλήθηκαν οι εκδόσεις διαβιβαστικού.')
