"""Case-independent, read-only preparation of A2 tables.
Geometry operations use an injected backend; no dependency on reference CSVs.
"""
from collections import defaultdict
from decimal import Decimal
from math import isfinite
import re

ORIGINAL='KORYFES_ARXIKOU_KAEK.csv'
CLAIMS='KORYFES_DIEKDIKOUMENON_TMHMATON.csv'
NEW='KORYFES_NEON_KAEK.csv'
VERTEX_FIELDS={'PINAKAS','GEOM_ID','GEOM_LABEL','RING_ID','ORD','TXT','X','Y','EMVADON_TM'}
PART_FIELDS={'TMHMA','MORFH','EMVADON_TM','APO_KAEK','DKA_DKAMK','SE_KAEK_DKAMK'}
BALANCE_FIELDS={'AA','PERIGRAFH','KAEK_REF','EMVADON_PRIN','METAVOLI','EMVADON_META','PARATHRHSH'}


def part_id(value):
    m=re.fullmatch(r'(?:[AΑΔD]\s*)?(\d+)',str(value).strip().upper())
    if not m or int(m.group(1))<1: raise ValueError('Μη αναγνωρίσιμο τμήμα: '+str(value))
    return 'A'+str(int(m.group(1)))


def new_id(value):
    m=re.fullmatch(r'ΝΕΟ\s+ΚΑΕΚ\s+(\d+)',str(value).strip().upper())
    if not m or int(m.group(1))<1: raise ValueError('Μη αναγνωρίσιμο νέο ΚΑΕΚ: '+str(value))
    return int(m.group(1))


def number(value):
    d=Decimal(str(value).strip())
    if not d.is_finite(): raise ValueError('Μη πεπερασμένη αριθμητική τιμή')
    return d


def require(row,fields):
    missing=fields-set(row)
    if missing: raise ValueError('Λείπουν πεδία: '+', '.join(sorted(missing)))


def prepare(raw, parts, balance, expected, geo, original_geoms=None, claim_geoms=None):
    """Validate the actual current case, preserving source rows; map claims by geometry.
    geo exposes polygon, union, area, perimeter, difference_area and validity.
    original_geoms/claim_geoms are the original live polygon features when available.
    """
    raw={name:[dict(r) for r in raw[name]] for name in (ORIGINAL,CLAIMS,NEW)}
    parts=[dict(r) for r in parts]; balance=[dict(r) for r in balance]
    if not parts or not balance: raise ValueError('Κενός πίνακας διορθώσεων/ισοζυγίου')
    expected=set(expected)
    if not expected or any(not re.fullmatch(r'\d{12}',k) for k in expected): raise ValueError('Μη έγκυρα αρχικά ΚΑΕΚ')
    source={}
    for r in parts:
        require(r,PART_FIELDS)
        p=part_id(r['TMHMA']); r['TMHMA']=p
        if p in source or r['APO_KAEK'] not in expected or not r['MORFH'].strip() or not r['DKA_DKAMK'].strip() or number(r['EMVADON_TM'])<=0:
            raise ValueError('Ελλιπή ή διπλά στοιχεία τμήματος '+p)
        source[p]=r
    def build(rows,kind):
        groups=defaultdict(list)
        for r in rows:
            require(r,VERTEX_FIELDS)
            if kind=='original': k=r['GEOM_ID'].strip()
            elif kind=='claim': k=part_id(r['GEOM_ID']); r['GEOM_ID']=k; r['GEOM_LABEL']=k
            else: k=new_id(r['GEOM_LABEL'])
            if not r['TXT'].strip() or not r['PINAKAS'].strip(): raise ValueError('Κενή κορυφή/τίτλος '+str(k))
            if not all(isfinite(float(r[c])) for c in ('X','Y')): raise ValueError('Μη έγκυρες συντεταγμένες')
            groups[k].append(r)
        geoms={}; areas={}
        for k,rr in groups.items():
            area_values={number(r['EMVADON_TM']) for r in rr}
            if len(area_values)!=1 or min(area_values)<=0: raise ValueError('Ασυμφωνία εμβαδού '+str(k))
            rings=defaultdict(list)
            for r in rr:rings[int(r['RING_ID'])].append(r)
            coords=[]
            for ring, rs in sorted(rings.items()):
                rs=sorted(rs,key=lambda r:int(r['ORD']))
                if len({int(r['ORD']) for r in rs})!=len(rs):raise ValueError('Διπλή σειρά κορυφής '+str(k))
                pts=[(float(r['X']),float(r['Y'])) for r in rs]
                if len(set(pts))<3:raise ValueError('Εκφυλισμένος δακτύλιος '+str(k))
                coords.append(pts)
            g=geo.polygon(coords)
            if not geo.valid(g):raise ValueError('Μη έγκυρο πολύγωνο '+str(k))
            area=next(iter(area_values))
            # millimetre coordinate rounding, not a cadastral acceptance tolerance
            if abs(geo.area(g)-float(area))>max(0.02,0.001*geo.perimeter(g)):
                raise ValueError('Εμβαδόν κορυφών δεν συμφωνεί με πηγή: '+str(k))
            geoms[k]=g; areas[k]=area
        return geoms,areas
    originals,oa=build(raw[ORIGINAL],'original'); claims,ca=build(raw[CLAIMS],'claim'); new,na=build(raw[NEW],'new')
    if set(originals)!=expected or set(claims)!=set(source) or not new:raise ValueError('Ασυμφωνία ομάδων ΚΑΕΚ/τμημάτων')
    def compare(a,b,tag):
        if not geo.valid(a) or not geo.valid(b):raise ValueError('Μη έγκυρη γεωμετρία '+tag)
        diff=geo.difference_area(a,b)+geo.difference_area(b,a)
        if diff>max(0.02,0.001*max(geo.perimeter(a),geo.perimeter(b))):raise ValueError('Γεωμετρική ασυμφωνία '+tag+': '+str(diff)+' τ.μ.')
    for actual,reconstructed,tag in ((original_geoms,originals,'αρχικό'),(claim_geoms,claims,'τμήμα')):
        if actual is not None:
            if set(actual)!=set(reconstructed):raise ValueError('Ασυμφωνία πραγματικών γεωμετριών: '+tag)
            for k,g in reconstructed.items():compare(g,actual[k],tag+' '+str(k))
    mapping={}
    for p,g in claims.items():
        if abs(ca[p]-number(source[p]['EMVADON_TM']))>Decimal('0.01'):raise ValueError('Ασυμφωνία εμβαδού τμήματος '+p)
        owner=source[p]['APO_KAEK']
        tol=max(0.02,0.001*geo.perimeter(g))
        if geo.difference_area(g,originals[owner])>tol:raise ValueError('Τμήμα εκτός αρχικού ΚΑΕΚ '+p)
        # unique containment, never assignment by equality of recorded area
        candidates=[n for n,ng in new.items() if geo.difference_area(g,ng)<=tol]
        if len(candidates)!=1:raise ValueError('Αμφίσημος προορισμός τμήματος '+p+': '+str(candidates))
        mapping[p]=candidates[0]
    for n,g in new.items():
        pp=[p for p in mapping if mapping[p]==n]
        if not pp:raise ValueError('Νέο ΚΑΕΚ χωρίς τμήματα '+str(n))
        if len({source[p]['APO_KAEK'] for p in pp})!=1:raise ValueError('Νέο ΚΑΕΚ από πολλούς ιδιοκτήτες: απαιτείται ειδικός έλεγχος')
        union=geo.union([claims[p] for p in pp]); compare(union,g,'νέο ΚΑΕΚ '+str(n))
        if abs(sum(ca[p] for p in pp)-na[n])>Decimal('0.01')*len(pp):raise ValueError('Ασυμφωνία ισοζυγίου νέου ΚΑΕΚ '+str(n))
        if sum(geo.area(claims[p]) for p in pp)-geo.area(union)>max(0.02,0.001*geo.perimeter(union)):
            raise ValueError('Επικάλυψη διεκδικούμενων τμημάτων')
    # Validate balance row identities, recorded amounts and totals before rendering.
    original_balance={}; new_balance={}; total_rows=[]
    for r in balance:
        require(r,BALANCE_FIELDS)
        text=r['PERIGRAFH'].strip(); owner=r['KAEK_REF'].strip()
        if text.upper().startswith('ΝΕΟ ΚΑΕΚ'):
            n=new_id(text)
            if n in new_balance or n not in new:raise ValueError('Διπλή/άγνωστη εγγραφή νέου ΚΑΕΚ στο ισοζύγιο')
            if owner!={source[p]['APO_KAEK'] for p in mapping if mapping[p]==n}.pop():raise ValueError('Λανθασμένο ΚΑΕΚ αναφοράς στο ισοζύγιο')
            if abs(number(r['EMVADON_META'])-na[n])>Decimal('0.01') or abs(number(r['METAVOLI'])-na[n])>Decimal('0.01') or number(r['EMVADON_PRIN'])!=0:raise ValueError('Ασυμφωνία ισοζυγίου νέου ΚΑΕΚ')
            new_balance[n]=r
        elif owner in expected:
            if owner in original_balance:raise ValueError('Διπλό αρχικό ΚΑΕΚ στο ισοζύγιο')
            removed=sum((ca[p] for p in claims if source[p]['APO_KAEK']==owner),Decimal(0))
            before=number(r['EMVADON_PRIN']); delta=number(r['METAVOLI']); after=number(r['EMVADON_META'])
            if abs(before-oa[owner])>Decimal('0.01') or abs(delta+removed)>Decimal('0.01')*max(1,len(parts)) or abs(before+delta-after)>Decimal('0.01') or after<0:raise ValueError('Ασυμφωνία ισοζυγίου αρχικού ΚΑΕΚ '+owner)
            original_balance[owner]=r
        elif not owner and 'ΣΥΝΟΛ' in text.upper().replace('Ύ','Υ'):total_rows.append(r)
        else:raise ValueError('Άγνωστη εγγραφή ισοζυγίου: '+text)
    if set(original_balance)!=expected or set(new_balance)!=set(new) or len(total_rows)!=1:raise ValueError('Μη πλήρες ισοζύγιο')
    total=sum(ca.values())
    if any(abs(number(total_rows[0][f])-total)>Decimal('0.01')*len(parts) for f in ('METAVOLI','EMVADON_META')):raise ValueError('Ασυμφωνία συνολικού εμβαδού')
    # Stable order by semantic object, ring and vertex order (not height/FID).
    raw[ORIGINAL].sort(key=lambda r:(r['GEOM_ID'],int(r['RING_ID']),int(r['ORD'])))
    raw[CLAIMS].sort(key=lambda r:(int(r['GEOM_ID'][1:]),int(r['RING_ID']),int(r['ORD'])))
    raw[NEW].sort(key=lambda r:(new_id(r['GEOM_LABEL']),int(r['RING_ID']),int(r['ORD'])))
    parts.sort(key=lambda r:int(r['TMHMA'][1:]))
    balance.sort(key=lambda r:int(r['AA']))
    return raw,parts,balance,mapping
