"""Presentation only: grouped balance from already validated RC20 rows."""
from decimal import Decimal
from html import escape
import re

TITLE='ΠΙΝΑΚΑΣ ΓΕΩΜΕΤΡΙΚΩΝ ΜΕΤΑΒΟΛΩΝ / ΙΣΟΖΥΓΙΟ'
WIDTHS=(39,35,57,36,35,45)
WIDTH=sum(WIDTHS)
CENT=Decimal('0.01')

def fmt(value):
    return format(Decimal(str(value)),',.2f').replace(',','@').replace('.',',').replace('@','.')

def grouped_balance(parts,balance,mapping):
    originals={};new={};total=None
    for r in balance:
        owner=r['KAEK_REF'].strip();label=r['PERIGRAFH'].strip()
        m=re.fullmatch(r'ΝΕΟ\s+ΚΑΕΚ\s+(\d+)',label.upper())
        if m:new[int(m[1])]=r
        elif owner:originals[owner]=r
        else:total=r
    if total is None:raise ValueError('Λείπει η συνολική εγγραφή ισοζυγίου')
    by_new={}
    for r in parts:by_new.setdefault(mapping[r['TMHMA']],[]).append(r)
    groups=[]
    for owner,r in originals.items():
        sub=[]
        for n,nr in sorted(new.items()):
            if nr['KAEK_REF'].strip()!=owner:continue
            pp=sorted(by_new[n],key=lambda v:int(v['TMHMA'][1:]))
            if any(v['APO_KAEK']!=owner for v in pp):raise ValueError('Ασυμφωνία ΚΑΕΚ αναφοράς')
            sub.append((n,[v['TMHMA'] for v in pp],Decimal(nr['EMVADON_META'])))
        groups.append((owner,Decimal(r['EMVADON_PRIN']),Decimal(r['EMVADON_META']),sub))
    if sum(len(g[3]) for g in groups)!=len(new):raise ValueError('Ελλιπής παρουσίαση νέων ΚΑΕΚ')
    before=sum((g[1] for g in groups),Decimal(0));after=sum((g[2] for g in groups),Decimal(0))
    created=sum((a for g in groups for _,_,a in g[3]),Decimal(0))
    claimed=Decimal(total['METAVOLI']);final=after+created
    stats=dict(before=before,after=after,created=created,claimed=claimed,final=final,difference=before-final,parts=len(parts),new=len(new))
    return groups,stats

def compact_parts(ids):
    # Compress only genuinely consecutive IDs, preserving Greek display labels.
    nums=[int(v[1:]) for v in ids];runs=[]
    for n in nums:
        if runs and n==runs[-1][-1]+1:runs[-1].append(n)
        else:runs.append([n])
    return ', '.join('Α'+str(r[0])+('–Α'+str(r[-1]) if len(r)>1 else '') for r in runs)

def _html(groups,stats=None,title=TITLE):
    def td(v,span=1,num=False,bold=False):
        return '<td'+(f' rowspan="{span}"' if span>1 else '')+(' class="num"' if num else '')+'>'+('<b>' if bold else '')+escape(str(v))+('</b>' if bold else '')+'</td>'
    def th(v,w,span=''):return f'<th width="{100*w/WIDTH:.4f}%"{span}>{v}</th>'
    header='<tr>'+th('Αρχικό ΚΑΕΚ',WIDTHS[0],' rowspan="2"')+th('Εμβαδόν πριν<br>(τ.μ.)',WIDTHS[1],' rowspan="2"')+th('Διεκδικούμενη έκταση',sum(WIDTHS[2:5]),' colspan="3"')+th('Εμβαδόν αρχικού ΚΑΕΚ μετά<br>(τ.μ.)',WIDTHS[5],' rowspan="2"')+'</tr><tr>'+th('Τμήματα',WIDTHS[2])+th('Νέο γεωτεμάχιο',WIDTHS[3])+th('Εμβαδόν<br>(τ.μ.)',WIDTHS[4])+'</tr>'
    rows=[];height=36.
    import textwrap
    for owner,before,after,sub in groups:
        count=max(1,len(sub));entries=sub or [(None,[],None)]
        for i,(n,ids,a) in enumerate(entries):
            part_text=compact_parts(ids) or '—'
            # Break only at whitespace; explicit breaks also inform the height estimate.
            lines=textwrap.wrap(part_text,width=24,break_long_words=False,break_on_hyphens=False) or ['—']
            start=td(owner,count)+td(fmt(before) if before is not None else '—',count,True) if i==0 else ''
            end=td(fmt(after) if after is not None else '—',count,True) if i==0 else ''
            parts_cell='<td>'+'<br/>'.join(escape(v) for v in lines)+'</td>'
            rows.append('<tr>'+start+parts_cell+td('ΝΕΟ '+str(n)+(' (συν.)' if a is None else '') if n is not None else '—')+td(fmt(a) if a is not None else '—',num=True)+end+'</tr>')
            height+=5.+4.5*len(lines)
    foot=''
    if stats is not None:
        rows.append('<tr>'+td('ΣΥΝΟΛΟ',bold=True)+td(fmt(stats['before']),num=True,bold=True)+td(str(stats['parts'])+' τμήματα',bold=True)+td(str(stats['new'])+' γεωτεμάχια',bold=True)+td(fmt(stats['created']),num=True,bold=True)+td(fmt(stats['after']),num=True,bold=True)+'</tr>')
        entries=[('Συνολικό εμβαδόν πριν',stats['before']),('Συνολική διεκδικούμενη έκταση',stats['claimed']),('Εναπομένον εμβαδόν αρχικών ΚΑΕΚ',stats['after']),('Συνολικό εμβαδόν νέων γεωτεμαχίων',stats['created']),('Συνολικό εμβαδόν μετά',stats['final']),('Διαφορά ισοζυγίου (πριν − μετά)',stats['difference'])]
        foot='<div class="heading">ΣΥΝΟΛΙΚΟ ΙΣΟΖΥΓΙΟ ΕΜΒΑΔΩΝ (τ.μ.)</div><table><tbody>'+''.join('<tr>'+td(k,bold=i==5)+td(fmt(v),num=True,bold=i==5)+'</tr>' for i,(k,v) in enumerate(entries))+'</tbody></table>'
        foot+='<p>Τα σύνολα υπολογίζονται από τις τιμές πλήρους ακρίβειας. Μικρές αποκλίσεις από το άθροισμα των εμφανιζόμενων τιμών μπορεί να οφείλονται στη στρογγυλοποίηση.</p>'
        height+=82.
    col=''.join(f'<col width="{100*w/WIDTH:.4f}%"/>' for w in WIDTHS)
    html='''<html><head><meta charset="UTF-8"/><style>body{font-family:Arial,sans-serif;margin:0;padding:0;color:#111;font-size:8pt;} .heading{font-size:10pt;font-weight:bold;margin:0 0 6px;} table{border-collapse:collapse;width:100%;table-layout:fixed;font-size:8pt;} th,td{border:0.5px solid #555;padding:2px 3px;vertical-align:middle;line-height:1.2;} th{background:#ececec;} .num{text-align:right;} p{font-size:8pt;}</style></head><body>'''+ '<div class="heading">'+escape(title)+'</div><table>'+col+'<thead>'+header+'</thead><tbody>'+''.join(rows)+'</tbody></table>'+foot+'</body></html>'
    return html,height

def balance_blocks(parts,balance,mapping,available):
    groups,stats=grouped_balance(parts,balance,mapping)
    display=[]
    for owner,before,after,sub in groups:
        g=(owner,before,after,sub)
        if _html([g],stats)[1]<=available:
            display.append(g);continue
        entries=[]
        for n,ids,a in sub:
            one=(owner,before,after,[(n,ids,a)])
            if _html([one],stats)[1]<=available:entries.append((n,ids,a));continue
            # Only for a single very large destination: split its part list without
            # repeating its area. All IDs are retained exactly once.
            chunk=[];first=True
            for ident in ids:
                test=(owner,before,after,[(n,chunk+[ident],a if first else None)])
                if _html([test],stats)[1]>available:
                    if not chunk:raise ValueError('Ανεπαρκές ύψος για το ισοζύγιο')
                    entries.append((n,chunk,a if first else None));first=False;chunk=[ident]
                else:chunk.append(ident)
            if chunk:entries.append((n,chunk,a if first else None))
        partial=[];first=True
        for entry in entries:
            candidate=(owner if first else owner+' (συν.)',before if first else None,after if first else None,partial+[entry])
            if _html([candidate],stats)[1]>available:
                if not partial:raise ValueError('Ανεπαρκές ύψος για το ισοζύγιο')
                display.append((owner if first else owner+' (συν.)',before if first else None,after if first else None,partial))
                first=False;partial=[entry]
            else:partial.append(entry)
        if partial:display.append((owner if first else owner+' (συν.)',before if first else None,after if first else None,partial))
    batches=[];batch=[]
    for g in display:
        if _html(batch+[g],stats)[1]>available:
            if not batch:raise ValueError('Η ομάδα ισοζυγίου υπερβαίνει το διαθέσιμο ύψος')
            batches.append(batch);batch=[g]
            if _html(batch,stats)[1]>available:raise ValueError('Η ομάδα ισοζυγίου υπερβαίνει το διαθέσιμο ύψος')
        else:batch.append(g)
    if batch:batches.append(batch)
    result=[]
    for i,b in enumerate(batches,1):
        html,height=_html(b,stats if i==len(batches) else None,TITLE+(f' — ΣΥΝΕΧΕΙΑ {i}/{len(batches)}' if len(batches)>1 else ''))
        result.append(dict(kind='summary',title=TITLE,html=html,height=height,width=WIDTH))
    return result
