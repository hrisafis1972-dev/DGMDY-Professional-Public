# -*- coding: utf-8 -*-
"""Table A registry, January 2024; display policy only, not DXF exporter."""
from collections import Counter, defaultdict
from pathlib import Path
# number, official name, concise description, entity types, display color, text example
REGISTRY = (
(1,'DBOUND_FOR','Πολύγωνα κυρωμένου δασικού χάρτη',('CLOSED','TEXT'),'#819d79','ΧΧ_0'),
(2,'BOUND_UNIMPL','Αντίγραφο ορίων DBOUND_FOR',('CLOSED',),'#819d79',''),
(3,'FOREST_FINAL','Όρια διεκδικούμενης έκτασης',('CLOSED',),'#d47777',''),
(4,'TOPO_PROP','Αντίγραφο ορίων FOREST_FINAL',('CLOSED',),'#d47777',''),
(5,'PST_KAEK','Όρια και ΚΑΕΚ επίδικων γεωτεμαχίων',('CLOSED','TEXT'),'#668bc5','ΚΑΕΚ'),
(6,'KORYFES','Αρίθμηση κορυφών και τομών',('TEXT',),'#c65e5e','ΔΔ12'),
(7,'VST','Υφιστάμενοι χώροι αποκλειστικής χρήσης',('CLOSED','TEXT'),'#a39274','κωδικός'),
(8,'EAS','Υφιστάμενες δουλείες',('CLOSED','TEXT'),'#779ca0','κωδικός'),
(9,'EI_PNT','Σημειακά αντικείμενα εγγραπτέων δικαιωμάτων',('POINT',),'#969696',''),
(10,'EIA','Πολυγωνικά αντικείμενα εγγραπτέων δικαιωμάτων',('CLOSED',),'#969696',''),
(11,'VST_FINAL','Τροποποιημένοι χώροι αποκλειστικής χρήσης',('CLOSED',),'#a39274',''),
(12,'EAS_FINAL','Τροποποιημένες δουλείες',('CLOSED',),'#779ca0',''),
(13,'AREA_D','Αποσπώμενα τμήματα όμορων γεωτεμαχίων',('CLOSED','TEXT'),'#d47777','Δ1'),
(14,'AREA_A','Αποσπώμενα τμήματα αρχικού γεωτεμαχίου',('CLOSED','TEXT'),'#d47777','A1'),
(15,'DGM_PROP_FINAL','Τελικά προτεινόμενα γεωτεμάχια',('CLOSED',),'#9874ad',''),
(16,'KYROSH','Κείμενο απόφασης κύρωσης',('TEXT',),'#666666','Απόφαση'),
(17,'LINE_XM_VST','Γραμμή χωρικής μεταβολής χώρων αποκλειστικής χρήσης',('LWPOLYLINE',),'#a39274',''),
)
BY_NAME={r[1]:r for r in REGISTRY}
SPECIAL={'VST','EAS','EI_PNT','EIA','VST_FINAL','EAS_FINAL','LINE_XM_VST'}
PAIRS=(('VST','VST_FINAL'),('EAS','EAS_FINAL'),('VST_FINAL','LINE_XM_VST'))
BASE={'DBOUND_FOR','BOUND_UNIMPL','FOREST_FINAL','TOPO_PROP','PST_KAEK','KORYFES','DGM_PROP_FINAL'}
# Palette is a design choice, not a statutory color specification. All fills on white.
FOREST={
'ΑΑ':('#faf8ee','Άλλη / άλλη'), 'ΑΔ':('#e2f0e9','Άλλη / δασική'),
'ΔΑ':('#fff4d6','Δασική / άλλη'), 'ΔΔ':('#e3eedb','Δασική / δασική'),
'ΠΑ':('#f0e9dc','Πράξη χαρακτηρισμού – μη δασική'), 'ΠΔ':('#d5e5cf','Πράξη χαρακτηρισμού – δασική'),
'ΠΧ':('#ece8d9','Πράξη χαρακτηρισμού – χορτολιβαδική'), 'ΑΝ':('#f5dfdf','Αναδασωτέα ή δασωτέα'),
'ΧΧ':('#f0eedc','Χορτολιβαδική / χορτολιβαδική'), 'ΧΑ':('#f7efdf','Χορτολιβαδική / άλλη'),
'ΑΧ':('#edf0dc','Άλλη / χορτολιβαδική'),
}
DEFAULTS={'blue':'#456FAE','blue_text':'#3563A2','red':'#BC5050','red_text':'#AD4242','kaek_width':0.15,'claim_width':0.10,'forest_intensity':12,'scale_a1':0,'scale_a2':0}

def inventory(path):
    try: from .dgmdy_dxf_validator import _read_pairs,_entities,_single
    except ImportError: from dgmdy_dxf_validator import _read_pairs,_entities,_single
    grouped=defaultdict(Counter)
    for e in _entities(_read_pairs(path)):
        name=_single(e,8,'0'); t=e['type']
        if t=='LWPOLYLINE' and int(_single(e,70,0))&1 and name!='LINE_XM_VST':t='CLOSED'
        grouped[name][t]+=1
    issues=[]
    for n in sorted(BASE-set(grouped)):issues.append('Απουσιάζει '+n)
    if not {'AREA_A','AREA_D'}&set(grouped):issues.append('Απουσιάζει AREA_A ή AREA_D')
    if 'KYROSH' not in grouped:issues.append('Απουσιάζει KYROSH — έλεγχος απόφασης κύρωσης')
    for name,types in grouped.items():
        if name not in BY_NAME:continue
        expected=set(BY_NAME[name][3]);actual=set(types)
        if actual-expected:issues.append(name+': μη προβλεπόμενοι τύποι '+', '.join(sorted(actual-expected)))
        missing=expected-actual
        if name=='AREA_A':
            if 'TEXT' in actual:
                issues.append('AREA_A: υπάρχει TEXT — στη συγκεκριμένη συγκριτική δοκιμή 16/12/2026 η παραλλαγή με TEXT απορρίφθηκε· βλ. χωριστό report')
            elif 'CLOSED' in actual and 'AREA_D' not in grouped:
                issues.append('AREA_A χωρίς TEXT — απόκλιση από τη γραπτή προδιαγραφή, συμφωνεί με τη μορφή αποδεκτής δοκιμής 16/12/2026· όχι πιστοποίηση')
                missing=missing-{'TEXT'}
        if missing:issues.append(name+': απουσιάζει '+', '.join(sorted(missing)))
    for a,b in PAIRS:
        if (a in grouped)!=(b in grouped):issues.append(f'Απαιτείται συσχέτιση {a} ↔ {b}')
    return dict(grouped),issues

def is_archive_copy(path):
    p=Path(path)
    if any(part.startswith(('PARADOTEA_DRAFT_','PARADOTEA_REVIEW_','.archive_')) for part in p.parts):return True
    # Active RC20 exports have a DXF-version directory immediately above 01_FINAL_SUBMISSION.
    parts=p.parts
    if 'PARADOTEA' in parts:
        tail=parts[parts.index('PARADOTEA')+1:]
        if len(tail)>=4 and not tail[0].startswith('KAEK_') and tail[1].startswith('KAEK_'):return True
    return False

def find_case_dxf(root,stem):
    base=Path(root)/'05_exports'/'PARADOTEA'
    matches=[p for p in base.rglob('*.dxf') if p.stem.lower()==stem.lower() and not is_archive_copy(p)] if base.is_dir() else []
    return matches[0] if len(matches)==1 else None

def entity_caption(types):
    return ' + '.join('PL κλειστή' if t=='CLOSED' else 'PL' if t=='LWPOLYLINE' else t for t in types)
