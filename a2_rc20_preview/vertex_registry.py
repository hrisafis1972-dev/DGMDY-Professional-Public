# -*- coding: utf-8 -*-
"""Non-destructive vertex-name reconciliation for RC20 CSV exports.

Rules: each original KAEK retains its *own* vertex names (even if two source
KAEKs share a physical coordinate with different original vertex IDs).
Claimed pieces first inherit names from their *source* original KAEK;
newly created claim intersection vertices are numbered once per class (ΔΔ, ΠΔ,...).
New KAEK corner names inherit from their source KAEK / claimed pieces.
Unmatched new-KAEK-only coordinates are tagged for review, never guessed.
Coordinates, rings, area and source data are not modified.
"""
from collections import defaultdict
from math import hypot, floor

def edge_distance(pt, a, b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=dx*dx+dy*dy
    if not length: return float("inf")
    t=((pt[0]-a[0])*dx+(pt[1]-a[1])*dy)/length
    if not 0<t<1: return float("inf")
    return hypot(pt[0]-a[0]-t*dx,pt[1]-a[1]-t*dy)


TOL_M = 0.005
NEW_DESTINATION = {'A1': 1, 'A2': 1, 'A3': 1, 'A4': 2, 'A5': 3, 'A6': 3, 'A7': 4}

class PointIndex:
    def __init__(self, tol=TOL_M):
        self.tol = tol
        self.cells = defaultdict(list)
    def _cell(self, xy):
        return (floor(xy[0] / self.tol), floor(xy[1] / self.tol))
    def insert(self, xy, val):
        self.cells[self._cell(xy)].append((xy, val))
    def matches(self, xy):
        a, b = self._cell(xy)
        result = []
        for i in (a-1,a,a+1):
            for j in (b-1,b,b+1):
                for pt, val in self.cells.get((i,j), []):
                    d = hypot(xy[0]-pt[0], xy[1]-pt[1])
                    if d <= self.tol:
                        result.append((d,val))
        return sorted(result, key=lambda t: t[0])

def xy(row):
    return float(row['X']), float(row['Y'])

def output_key(category):
    return category

def reconcile(raw, parts, destination=None):
    """Return copied rows and full diagnostic (pure Python, no QGIS dependency).

    raw keys: KORYFES_ARXIKOU_KAEK.csv,
              KORYFES_DIEKDIKOUMENON_TMHMATON.csv,
              KORYFES_NEON_KAEK.csv
    """
    destination = dict(NEW_DESTINATION if destination is None else destination)
    src = {r['TMHMA'].strip().upper():r for r in parts}
    if set(src) != set(destination):
        raise ValueError('Ασυμφωνία τμημάτων στο μητρώο ονομασίας')
    sources = defaultdict(set)
    for part,num in destination.items():
        sources[num].add(src[part]['APO_KAEK'].strip())
    if any(len(ss)!=1 for ss in sources.values()):
        raise ValueError('Ένα νέο γεωτεμάχιο έχει περισσότερα από ένα αρχικά ΚΑΕΚ — απαιτείται έλεγχος')
    new_sources = {num: next(iter(ss)) for num,ss in sources.items()}
    copies = {name:[dict(r) for r in rows] for name,rows in raw.items()}
    originals = copies['KORYFES_ARXIKOU_KAEK.csv']
    claims = copies['KORYFES_DIEKDIKOUMENON_TMHMATON.csv']
    proposed = copies['KORYFES_NEON_KAEK.csv']
    original_indices = defaultdict(PointIndex)
    original_duplicates = []
    for r in originals:
        owner = r['GEOM_ID'].strip()
        matches = original_indices[owner].matches(xy(r))
        different = {v for _,v in matches if v != r['TXT'].strip()}
        if different:
            original_duplicates.append({'source_kaek':owner, 'coordinates':[r['X'],r['Y']], 'names':sorted(different|{r['TXT'].strip()})})
        original_indices[owner].insert(xy(r),r['TXT'].strip())
    # Original KAEK names remain unmodified in every case.
    generated_indices = defaultdict(PointIndex)
    next_num = defaultdict(int)
    audit = {'original_rows':len(originals),'claimed_rows':len(claims),
             'proposed_rows':len(proposed),'inherited_original_claim':0,
             'generated_claim':0,'reused_generated_claim':0,
             'inherited_original_new':0,'inherited_claim_new':0,
             'unmatched_new':[], 'intermediate_new':[], 'ambiguous_original':[],
             'original_duplicate_vertices':original_duplicates,
             'original_shared_different_names':[],
             'generated_by_class':{}}
    # A shared coordinate can legitimately have multiple ORIGINAL names, one per
    # source KAEK. Never merge those names across owners.
    all_original=PointIndex()
    for r in originals:all_original.insert(xy(r),(r['GEOM_ID'].strip(),r['TXT'].strip()))
    warned=set()
    for r in originals:
        matches=all_original.matches(xy(r))
        unique=tuple(sorted(set(v for _,v in matches)))
        if len(unique)>1 and unique not in warned:
            audit['original_shared_different_names'].append({'coordinate':[r['X'],r['Y']], 'source_names':list(unique)})
            warned.add(unique)
    # Assign the claimed-piece intersections in a reproducible order.
    claims.sort(key=lambda r:(int(r['GEOM_ID'].strip().upper()[1:]),int(r.get('RING_ID') or '1'),int(r['ORD'])))
    for r in claims:
        part=r['GEOM_ID'].strip().upper()
        owner=src[part]['APO_KAEK'].strip()
        morph=src[part]['MORFH'].strip().upper().replace(' ','')
        if not morph:raise ValueError('Κενός μορφολογικός χαρακτηρισμός για '+part)
        found=original_indices[owner].matches(xy(r))
        names={name for _,name in found}
        if len(names)>1:
            audit['ambiguous_original'].append({'part':part,'coordinates':[r['X'],r['Y']],'names':sorted(names)})
            raise ValueError('Αμφίσημη ταύτιση κορυφών αρχικού ΚΑΕΚ: '+part)
        if names:
            r['TXT']=next(iter(names));audit['inherited_original_claim']+=1
            continue
        generated=generated_indices[owner].matches(xy(r))
        if generated:
            # The first encountered intersected point sets the class/name;
            # all later coincident geometries inherit the identical name.
            vals={v for _,v in generated}
            if len(vals)>1:raise ValueError('Αμφίσημη νέα κορυφή στο '+part)
            r['TXT']=next(iter(vals))
            audit['reused_generated_claim']+=1
        else:
            next_num[morph]+=1
            r['TXT']='{}{}'.format(morph,next_num[morph])
            generated_indices[owner].insert(xy(r),r['TXT'])
            audit['generated_claim']+=1
    # Claimed names already include appropriate original+generated distinction.
    claim_index=defaultdict(PointIndex)
    for r in claims:
        owner=src[r['GEOM_ID'].strip().upper()]['APO_KAEK'].strip()
        claim_index[owner].insert(xy(r),r['TXT'])
    rings=defaultdict(list)
    for r in claims:
        rings[(r['GEOM_ID'].strip().upper(),r['RING_ID'])].append(r)
    intermediate=defaultdict(PointIndex)
    for r in proposed:
        import re
        m=re.search(r'ΝΕΟ\s+ΚΑΕΚ\s+(\d+)',r['GEOM_LABEL'].upper())
        if not m or int(m.group(1)) not in new_sources:
            raise ValueError('Δεν αναγνωρίζεται ο προορισμός νέου ΚΑΕΚ: '+r['GEOM_LABEL'])
        owner=new_sources[int(m.group(1))]
        found=original_indices[owner].matches(xy(r))
        names={v for _,v in found}
        if len(names)>1:raise ValueError('Αμφίσημη αρχική κορυφή Νέου ΚΑΕΚ '+m.group(1))
        if names:
            r['TXT']=next(iter(names));audit['inherited_original_new']+=1
            continue
        match_claim=claim_index[owner].matches(xy(r))
        names={v for _,v in match_claim}
        if len(names)>1:raise ValueError('Αμφίσημη νέα κορυφή Νέου ΚΑΕΚ '+m.group(1))
        if names:
            r['TXT']=next(iter(names));audit['inherited_claim_new']+=1
        else:
            # Only resolve a unique edge of a claim belonging to this destination.
            candidates=[]
            for (part,ring), rr in rings.items():
                if destination[part]!=int(m.group(1)): continue
                for a,b in zip(rr,rr[1:]+rr[:1]):
                    d=edge_distance(xy(r),xy(a),xy(b))
                    if d<=TOL_M: candidates.append((part,ring,a['TXT'],b['TXT'],d))
            if len(candidates)==1:
                part,ring,start,end,d=candidates[0]
                morph=src[part]['MORFH'].strip().upper().replace(' ','')
                existing={v for _,v in intermediate[owner].matches(xy(r))}
                if len(existing)>1: raise ValueError('Αμφίσημη ενδιάμεση κορυφή')
                if existing: label=next(iter(existing))
                else:
                    next_num[morph]+=1
                    label=f'{morph}{next_num[morph]}'
                    intermediate[owner].insert(xy(r),label)
                r['TXT']=label
                audit['intermediate_new'].append(dict(part=part,ring=ring,edge=[start,end],distance_m=d,name=label,coordinate=[r['X'],r['Y']]))
                continue
            # Never invent a class/name when the edge is ambiguous or absent.
            label='ΕΛΕΓΧΟΣ_{}'.format(len(audit['unmatched_new'])+1)
            r['TXT']=label
            audit['unmatched_new'].append({'new_kaek':int(m.group(1)), 'source_kaek':owner,
                  'coordinate':[r['X'],r['Y']], 'ring':r['RING_ID'], 'ord':r['ORD'], 'placeholder':label})
    audit['generated_by_class']=dict(next_num)
    return copies,audit
