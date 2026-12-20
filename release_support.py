"""Non-destructive local installation and per-case service confirmation."""
from pathlib import Path
import json, shutil, os, re, tempfile
SERVICE_KEYS=('service','inspection','department','seat','author','capacity','tee_number','supervisor','supervisor_role','director','director_role','address','phone','email','recipient')
# Optional central profile fields, backward-compatible with schema-1 presets.
# The same names are used by the scoped letter form.
LETTER_SERVICE_LABELS = {
    'coordination':'Διεύθυνση Συντονισμού (πλήρης τίτλος)',
    'post_city':'Ταχυδρομικός κώδικας και πόλη υπηρεσίας',
    'body_service':'Τίτλος υπηρεσίας στο κυρίως κείμενο',
    'directorate_genitive':'Διεύθυνση υπογράφοντος (γενική, με άρθρο)',
    'contact':'Πληροφορίες / υπεύθυνος επικοινωνίας',
    'author_acc':'Ονοματεπώνυμο συντάκτη (αιτιατική, με άρθρο εφόσον επιθυμείτε)',
    'director_qualification':'Πρόσθετος τίτλος υπογράφοντος',
    'rec_address':'Ταχυδρομική διεύθυνση παραλήπτη',
    'rec_post_city':'ΤΚ και πόλη παραλήπτη',
    'rec_phone':'Τηλέφωνο παραλήπτη',
    'rec_email':'Email παραλήπτη',
}
SERVICE_KEYS += tuple(LETTER_SERVICE_LABELS)

REQUIRED=('service','inspection','seat','author','capacity','ratification')

def compiler_lines(values):
    lines=[str(values.get(key,'')).strip() for key in ('author','capacity')]
    tee=str(values.get('tee_number','')).strip()
    if tee:
        lines.append('ΑΜ ΤΕΕ: '+tee)
    return '\n'.join(filter(None,lines))

def case_identifiers(kaeks, kahy='', columns=8):
    lines = [', '.join(kaeks[i:i+columns]) for i in range(0,len(kaeks),columns)]
    return 'ΚΑΕΚ: ' + ',\n'.join(lines) + '\nΚΑΗΥ: ' + (kahy or '—')

def rc20_lawsuit(layouts, group):
    from qgis.core import QgsLayoutItemLabel
    candidates=set()
    for layout in layouts:
        if not layout.name().lower().endswith(group.lower()) or layout.customProperty('dgmdy_case',''):
            continue
        for item in layout.items():
            if isinstance(item,QgsLayoutItemLabel):
                matches=re.findall(r'(?mi)^\s*(?:Σχετ\.?\s*)?Αγωγή\s*:?\s*([0-9]+/[0-9][0-9./-]*)\s*$',item.text())
                candidates.update(matches)
    return next(iter(candidates)) if len(candidates)==1 else ''

def validate_service(values, confirmed, *, require_ratification=True):
    if not confirmed:raise ValueError('Απαιτείται επιβεβαίωση υπηρεσιακών στοιχείων στο Βήμα 01 ή 06.')
    missing=[k for k in REQUIRED if (k!='ratification' or require_ratification)
             and not str(values.get(k,'')).strip()]
    labels=dict(service='Διεύθυνση Δασών',inspection='Επιθεώρηση',seat='Έδρα',
                author='Συντάκτης',capacity='Ιδιότητα',ratification='Απόφαση κύρωσης')
    if missing:raise ValueError('Συμπληρώστε στο Βήμα 06: '+', '.join(labels[k] for k in missing))
    if bool(values.get('supervisor')) != bool(values.get('supervisor_role')):raise ValueError('Συμπληρώστε όνομα και ιδιότητα προϊσταμένου μαζί, εφόσον απαιτούνται.')
    if bool(values.get('director')) != bool(values.get('director_role')):raise ValueError('Συμπληρώστε όνομα και ιδιότητα προϊσταμένου Διεύθυνσης μαζί.')
def atomic_json(path,values):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.'+path.name)
    try:
        with os.fdopen(fd,'w',encoding='utf8') as f:json.dump(values,f,ensure_ascii=False,indent=2)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def provision(root,plugin):
    root=Path(root);plugin=Path(plugin)
    if root.name.lower()!='dgmdy_portable':raise ValueError('Ο φάκελος πρέπει να ονομάζεται DGMDY_PORTABLE.')
    for d in ('01_project','02_data','03_scripts','04_layouts','05_exports','06_docs','08_icons_logo','09_instructions','10_app_logs'):(root/d).mkdir(parents=True,exist_ok=True)
    preview=plugin/'a2_rc20_preview'
    sources={plugin/'engine'/'DGM_SCRIPT_NX_QGIS344_COMPAT_TEST.py':root/'03_scripts'/'DGM_SCRIPT_NX_QGIS344_COMPAT_TEST.py',preview/'A1_ORIGINAL_UNCHANGED.qpt':root/'04_layouts'/'YPODEIGMA_1_A1_BASE.qpt'}
    added=[]
    for src,dst in sources.items():
        if not dst.exists():
            with src.open('rb') as a,dst.open('xb') as b:shutil.copyfileobj(a,b)
            added.append(str(dst))
    from .service_resources import PATHS, resolve_resource
    for kind,(relative,bundled) in PATHS.items():
        if not (root/relative).exists() and bundled.is_file():
            added.append(str(resolve_resource(root,kind)))
    from .official_dxf import TEMPLATE, install_workspace_template
    if not (root/'04_layouts'/TEMPLATE.name).exists() and TEMPLATE.is_file():
        added.append(str(install_workspace_template(root,TEMPLATE)))
    return added

def update_service_labels(root, values, model):
    """Replace known old administrative labels in a COPY, never certify a draft."""
    head='\n'.join(x for x in ['ΥΠΟΥΡΓΕΙΟ ΠΕΡΙΒΑΛΛΟΝΤΟΣ ΚΑΙ ΕΝΕΡΓΕΙΑΣ','ΓΕΝΙΚΗ ΓΡΑΜΜΑΤΕΙΑ ΔΑΣΩΝ',values['inspection'],values['service'],values.get('department','')] if x)
    for item in root.iter('LayoutItem'):
        old=item.get('labelText',''); new=old
        if old.startswith('ΥΠΟΥΡΓΕΙΟ ΠΕΡΙΒΑΛΛΟΝΤΟΣ'):
            new=head+'\nΑΓΩΓΗ '+values.get('lawsuit','')+'\nΚΩΔΙΚΗ ΟΝΟΜΑΣΙΑ '+values.get('dossier','')
        elif old.startswith('ΠΡΟΣΑΡΤΑΤΑΙ ΣΤΟ ΜΕ ΑΡ.ΠΡΩΤ'):
            new=values['service']+'\nΑγωγή: '+values.get('lawsuit','')+'\nΑπόφαση κύρωσης: '+values['ratification']+'\nΘέση: '+values.get('location','')+' | '+values.get('tk','')+' | '+values.get('de','')+('\nΔήμος: '+values.get('municipality','') if values.get('municipality') else '')+'\n'+values['seat']+' '+values.get('date','')
        elif old.startswith(('ΘΕΩΡΗΘΗΚΕ','ΕΛΕΓΧΘΗΚΕ')):
            new=('Ο ΠΡΟΪΣΤΑΜΕΝΟΣ ΤΜΗΜΑΤΟΣ' if old.startswith('ΕΛΕΓΧΘΗΚΕ') else 'Ο ΔΙΕΥΘΥΝΤΗΣ')+'\n\n'+(values.get('supervisor','')+'\n'+values.get('supervisor_role','') if old.startswith('ΕΛΕΓΧΘΗΚΕ') else values.get('director','')+'\n'+values.get('director_role','')) 
        elif model==1 and old.strip().startswith('Ο ΣΥΝΤΑΚΤΗΣ'):
            new='Ο/Η ΣΥΝΤΑΚΤΗΣ\n'+values['author']+'\n'+values['capacity']
        if new!=old:item.set('labelText',new)
