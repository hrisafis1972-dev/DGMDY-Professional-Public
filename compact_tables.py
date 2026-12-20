"""Pure layout planning and non-destructive coordinate diagnostics."""
from collections import defaultdict
from decimal import Decimal
WIDTH=68.; ROW=4.4; LINE=4.5; GAP=6.; TABLE_CLEARANCE=8.; TOP=18.; BOTTOM=575.
COLS=(16.,25.,27.)
def coordinate_blocks(category,key,rows,headers):
    geom_id,geom_label,_=key
    byring=defaultdict(list)
    for r in rows:byring[int(r['RING_ID'])].append(r)
    for ring,rr in sorted(byring.items()):
        rr=sorted(rr,key=lambda r:int(r['ORD']))
        if category=='ΔΙΕΚΔΙΚΟΥΜΕΝΟ ΤΜΗΜΑ':
            info=headers[geom_id]
            lines=[category+' '+geom_id,'Από ΚΑΕΚ '+info['APO_KAEK'],'Προς Νέο ΚΑΕΚ '+str(info['destination']),'ΔΚΑ/ΔΚΑΜΚ '+info['DKA_DKAMK']]
        else:lines=[category,geom_label]
        if len(byring)>1:lines.append('Δακτύλιος '+str(ring))
        # Reserve a continuation line before splitting; no row omitted.
        maxrows=int((BOTTOM-TOP-(len(lines)+2)*LINE-ROW)//ROW)
        if maxrows<1:raise ValueError('Ανεπαρκές ύψος πίνακα')
        chunks=[rr[i:i+maxrows] for i in range(0,len(rr),maxrows)]
        for i,chunk in enumerate(chunks):
            title=lines+(['Συνέχεια {}/{}'.format(i+1,len(chunks))] if len(chunks)>1 else [])
            canonical=all('REG_ID' in r for r in chunk)
            show_alias=canonical and category=='ΑΡΧΙΚΟ ΚΑΕΚ'
            cols=(16.,16.,27.,29.) if show_alias else (16.,27.,29.) if canonical else COLS
            yield dict(kind='coordinates',title=str(key),lines=title,rows=chunk,width=sum(cols),cols=cols,show_alias=show_alias,decimals=2,height=(len(title)+1)*LINE+(len(chunk)+1)*ROW,ring=ring)

def coordinate_audit(raw):
    issues=[]
    for category,rows in raw.items():
        rings=defaultdict(list)
        for r in rows:rings[(r['GEOM_ID'],r['GEOM_LABEL'],r['PINAKAS'],r['RING_ID'])].append(r)
        for (gid,label,table,ring),rr in rings.items():
            seen={}; names={}
            for r in sorted(rr,key=lambda r:int(r['ORD'])):
                pt=(Decimal(r['X']),Decimal(r['Y'])); name=r['TXT']; order=r['ORD']
                if pt in seen:issues.append(dict(source=category,geometry=gid,geometry_label=label,table=table,ring=ring,order=order,previous=seen[pt],name=name,kind='REPEATED_COORDINATE'))
                if name in names and names[name][0]!=pt:issues.append(dict(source=category,geometry=gid,geometry_label=label,table=table,ring=ring,order=order,previous=names[name][1],name=name,kind='SAME_NAME_DIFFERENT_COORDINATE'))
                seen[pt]=order; names[name]=(pt,order)
    return issues

def positions(blocks,start=1105.):
    result=[];x=start
    for kind,default_width in [('summary',440.),('coordinates',WIDTH)]:
        group=[b for b in blocks if b['kind']==kind];y=TOP;colw=0.
        for b in group:
            h=b['height'];w=b.get('width',default_width)
            if not 0<h<=BOTTOM-TOP:raise ValueError('Μη αποδεκτό ύψος πίνακα')
            if y+h>BOTTOM+1e-7:x+=colw+GAP;y=TOP;colw=0.
            result.append((x,y,w,b));y+=h+GAP;colw=max(colw,w)
        if group:x+=colw+GAP
    return result


def _greedy_positions(blocks, obstacles, base_width, left, right_margin=12., *, extra_edges=False):
    """Deterministic rectangle placement, in input order; prefer existing sheet.

    Obstacles and placements are (x,y,width,height) in physical mm. Candidate
    edges suffice for bottom/left stable axis-aligned placements. The template
    region to the left of `left` is protected (main map and signatures).
    """
    from math import isfinite
    eps=1e-7
    occupied=[tuple(map(float,r)) for r in obstacles]
    if not all(len(r)==4 and all(isfinite(v) for v in r) and r[2]>0 and r[3]>0 for r in occupied):
        raise ValueError('Invalid layout obstacle')
    result=[]; extent=float(base_width)
    def clear(x,y,w,h,gap):
        return all(x+w+gap<=a+eps or a+c+gap<=x+eps or y+h+gap<=b+eps or b+d+gap<=y+eps for a,b,c,d in occupied)
    previous_by_kind={}
    for block in blocks:
        w=float(block.get('width',440. if block['kind']=='summary' else WIDTH));h=float(block['height'])
        if not (isfinite(w) and isfinite(h) and w>0 and 0<h<=BOTTOM-TOP+eps):raise ValueError('Invalid table dimensions')
        gap=TABLE_CLEARANCE
        xs={left,*(a+c+gap for a,b,c,d in occupied if a+c+gap>=left),extent+gap}
        ys={TOP,*(b+d+gap for a,b,c,d in occupied if b+d+gap>=TOP)}
        if extra_edges:
            xs.update(a-gap-w for a,b,c,d in occupied if a-gap-w>=left)
            ys.update(b-gap-h for a,b,c,d in occupied if b-gap-h>=TOP)
        xs=sorted(xs);ys=sorted(ys)
        best=None
        # Keep each set of tables in reading order.
        previous=previous_by_kind.get(block['kind'])
        if previous is not None:
            px,py,pw,ph=previous
            xs=sorted(set(xs+[px,px+pw+gap]))
            ys=sorted(set(ys+[py+ph+gap]))
        for x in xs:
            if previous is not None and x<px-eps:continue
            if best is not None and x+w+right_margin>best[0][0]+eps:break
            for y in ys:
                if y+h>BOTTOM+eps:break
                if previous is not None and x<px+pw+gap-eps and y<py+ph+gap-eps:continue
                if clear(x,y,w,h,gap):
                    score=(max(extent,x+w+right_margin),x,y)
                    if best is None or score<best[0]:best=(score,x,y)
                    break
        if best is None:raise ValueError('No safe table placement')
        _,x,y=best;occupied.append((x,y,w,h));result.append((x,y,w,block));extent=max(extent,x+w+right_margin)
        previous_by_kind[block['kind']]=(x,y,w,h)
    return result,extent



def adaptive_positions(blocks, obstacles, base_width, left, right_margin=12.):
    """Place summaries before using bounded lookahead for coordinate tables.

    Compare complete plans with the greedy placement and preserve ordered
    columns and 8 mm clearance.
    """
    baseline, baseline_width = _greedy_positions(blocks, obstacles, base_width, left, right_margin)
    if baseline_width>base_width+1e-7:
        packed, packed_width = _greedy_positions(blocks, obstacles, base_width, left, right_margin,extra_edges=True)
        if packed_width<baseline_width-1e-7:
            baseline,baseline_width=packed,packed_width
    summaries = [p for p in baseline if p[3]['kind'] != 'coordinates']
    coords = [p[3] for p in baseline if p[3]['kind'] == 'coordinates']
    # The greedy baseline remains the safe fallback for large cases.
    if not coords or len(coords) > 24:
        return baseline, baseline_width
    # A wider search is affordable for short plans that would extend the sheet.
    # Preserve the fixed summaries and keep the regular bound for larger jobs.
    expanded_search = baseline_width > base_width + 1e-7 and len(coords) <= 12
    fixed = [tuple(map(float,r)) for r in obstacles] + [(x,y,w,b['height']) for x,y,w,b in summaries]
    initial_width = max([float(base_width)] + [x+w+right_margin for x,y,w,b in summaries])
    configs = ((64,8),(512,128)) if expanded_search else ((64,8),)
    original_limit=baseline_width
    for state_limit,column_limit in configs:
        search_boxes=fixed if state_limit==64 else [r for r in fixed if r[0]+r[2]+TABLE_CLEARANCE>left]
        candidate = _ordered_plan(coords,search_boxes,left,right_margin,initial_width,original_limit,state_limit,column_limit)
        if candidate is None:
            continue
        width,plan = candidate
        eps=1e-7
        if (width<baseline_width-eps or
                (width<=baseline_width+eps and
                 len({round(r[0],3) for r in plan})<
                 len({round(p[0],3) for p in baseline if p[3]['kind']=='coordinates'}))):
            baseline=summaries+[(x,y,w,b) for (x,y,w,h),b in zip(plan,coords)]
            baseline_width=width
    return baseline,baseline_width


def _ordered_plan(coords, fixed, left, right_margin, initial_width, width_limit,
                  state_limit, column_limit):
    gap=TABLE_CLEARANCE; eps=1e-7
    # State: width, ordered rectangles. Fixed obstacles never move.
    states=[(initial_width, ())]
    for block in coords:
        w=float(block['width']);h=float(block['height']); candidates={}
        for extent, placed in states:
            occupied=fixed+list(placed)
            px,py,pw,ph=placed[-1] if placed else (left,TOP,0.,0.)
            xs=sorted({left, px, *(a+c+gap for a,b,c,d in occupied),
                       *(a-gap-w for a,b,c,d in occupied),extent+gap})
            ys=sorted({TOP, *(b+d+gap for a,b,c,d in occupied),
                       *(b-gap-h for a,b,c,d in occupied if b-gap-h>=TOP)})
            for x in xs:
                if x < max(left,px)-eps or x+w+right_margin > width_limit+eps:continue
                for y in ys:
                    if y+h>BOTTOM+eps:break
                    if placed and x<px+pw+gap-eps and y<py+ph+gap-eps:continue
                    if any(not (x+w+gap<=a+eps or a+c+gap<=x+eps or y+h+gap<=b+eps or b+d+gap<=y+eps) for a,b,c,d in occupied):continue
                    plan=placed+((x,y,w,h),)
                    extent2=max(extent,x+w+right_margin)
                    # Keep alternative vertical placements, not just first fit.
                    candidates[plan]=(extent2,plan)
        if not candidates:return None
        def rank(state):
            extent,plan=state
            x,y,w,h=plan[-1]
            return (extent,x,y+h,sum(r[0] for r in plan),sum(r[1] for r in plan))
        states=[]
        per_column=defaultdict(int)
        for state in sorted(candidates.values(),key=rank):
            column=round(state[1][-1][0],3)
            if per_column[column]>=column_limit:
                continue
            per_column[column]+=1
            states.append(state)
            if len(states)==state_limit:
                break
    def columns(rectangles):
        return len({round(r[0],3) for r in rectangles})
    return min(states,key=lambda s:(s[0],columns(s[1]),sum(r[0] for r in s[1]),sum(r[1] for r in s[1])))


def reference_a2_positions(blocks, obstacles, base_width, left):
    """Compact table groups in the order and columns of the approved A2 QPT.

    Correction above balance; forest allocation and diagnostics to the right
    of balance; coordinate tables in consecutive columns to their right.
    Block dimensions remain those measured from live data, never old QPT HTML.
    """
    from math import isfinite
    gap=4.
    occupied=[tuple(map(float,r)) for r in obstacles]
    result=[];previous={};extent=float(base_width)
    summaries=[b for b in blocks if b['kind']!='coordinates']
    coordinates=[b for b in blocks if b['kind']=='coordinates']

    def group(b):
        title=str(b.get('title',''))
        if title.startswith('ΠΙΝΑΚΑΣ ΓΙΑ ΤΗ ΔΙΟΡΘΩΣΗ'):return 'correction'
        if title.startswith('ΠΙΝΑΚΑΣ ΓΕΩΜΕΤΡΙΚΩΝ ΜΕΤΑΒΟΛΩΝ'):return 'balance'
        if title.startswith('ΚΑΤΑΝΟΜΗ ΔΑΣΙΚΩΝ ΜΟΡΦΩΝ'):return 'allocation'
        if title.startswith('ΙΣΟΖΥΓΙΑ ΚΑΙ ΔΙΑΓΝΩΣΤΙΚΑ'):return 'diagnostic'
        return 'other'

    def clear(x,y,w,h):
        return (x>=left-1e-7 and y>=TOP-1e-7 and y+h<=BOTTOM+1e-7 and
                all(x+w+gap<=a+1e-7 or a+c+gap<=x+1e-7 or
                    y+h+gap<=b+1e-7 or b+d+gap<=y+1e-7
                    for a,b,c,d in occupied))

    def preferred(kind):
        if kind in previous:
            x,y,w,h=previous[kind]
            return x,y+h+gap
        first=previous.get('correction')
        bal=previous.get('balance')
        alloc=previous.get('allocation')
        if kind=='correction':
            return left+14.59,TOP+2.
        if kind=='balance':
            return left,first[1]+first[3]+gap if first else TOP+2.
        if kind=='allocation' and bal:
            return bal[0]+bal[2]+gap,bal[1]
        if kind=='diagnostic' and alloc:
            return alloc[0],alloc[1]+alloc[3]+gap
        if kind=='diagnostic' and bal:
            return bal[0]+bal[2]+gap,bal[1]
        return left,TOP+2.

    for block in summaries:
        w,h=float(block['width']),float(block['height'])
        if not (isfinite(w) and isfinite(h) and w>0 and 0<h<=BOTTOM-TOP+1e-7):
            raise ValueError('Μη έγκυρες διαστάσεις συγκεντρωτικού πίνακα.')
        kind=group(block);px,py=preferred(kind)
        if clear(px,py,w,h):
            x,y=px,py
        else:
            # Compact fallback when a different case needs larger tables.
            xs=sorted({left,px,*(a+c+gap for a,b,c,d in occupied if a+c+gap>=left),
                       *(a-w-gap for a,b,c,d in occupied if a-w-gap>=left)})
            ys=sorted({TOP,py,*(b+d+gap for a,b,c,d in occupied if b+d+gap>=TOP),
                       *(b-h-gap for a,b,c,d in occupied if b-h-gap>=TOP)})
            candidates=[(max(extent,x+w+12.),abs(x-px)+abs(y-py),x,y)
                        for x in xs for y in ys if clear(x,y,w,h)]
            if not candidates:raise ValueError('Αδυναμία ασφαλούς τοποθέτησης πίνακα Α2.')
            _,_,x,y=min(candidates)
        rect=(x,y,w,h);occupied.append(rect);previous[kind]=rect
        result.append((x,y,w,block));extent=max(extent,x+w+12.)
    # Start coordinates just after the rightmost occupied content, including
    # the protected declaration. Do not scatter summaries in coordinate columns.
    right=max([left]+[a+c for a,b,c,d in occupied if a+c>left and b+d>TOP])
    if coordinates:
        coord_start=right+TABLE_CLEARANCE
        tail,extent=adaptive_positions(coordinates,occupied,extent,coord_start)
        result.extend(tail)
    return result,extent
