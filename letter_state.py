"""Portable, case/version-scoped letter fields. No implicit legacy migration."""
from pathlib import Path
import json
from .release_support import atomic_json, LETTER_SERVICE_LABELS

COMMON = {
    'inspection_full':'inspection', 'directorate_full':'service',
    'department_full':'department', 'address':'address', 'phone':'phone',
    'email':'email', 'recipient':'recipient', 'municipality':'municipality',
    'toponym':'location', 'submission_date':'submission_date',
}
GROUPS = {
    'service': ('coordination','post_city','body_service','directorate_genitive','no_coordination','no_department'),
    'author': ('contact','author_acc'),
    'director': ('director_qualification',),
    'recipient': ('rec_address','rec_post_city','rec_phone','rec_email'),
}
PROPOSAL = ('proposal_number','proposal_date','no_proposal')

def _identity(case, keys):
    return [str(case.get(k,'')).strip().casefold() for k in keys]

def scopes(case):
    service = _identity(case, ('inspection','service','seat','department'))
    return {'service':service, 'author':service+_identity(case,('author',)),
            'director':service+_identity(case,('director',)),
            'recipient':_identity(case,('recipient',))}

def usable(group, identity):
    # A missing optional department must not disable an otherwise valid service.
    return bool(identity and (identity[0] if group=='recipient' else
                              identity[1] and identity[2] and
                              (len(identity)==4 or identity[-1])))

def read_object(path):
    path=Path(path)
    if not path.exists(): return {}
    result=json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(result,dict): raise ValueError('Μη έγκυρο αρχείο προεπιλογών διαβιβαστικού.')
    return result

def profile_path(root):
    return Path(root)/'01_project'/'DGMDY_LETTER_PROFILES.json'

def key(identity):
    return json.dumps(identity,ensure_ascii=False,separators=(',',':'))

def defaults(case, case_name, profile, saved, base):
    current=scopes(case)
    out=dict(base)
    out.update(body_service=case.get('service',''), author_acc='',
               contact=case.get('author',''))
    valid_saved=(saved.get('schema')==2 and saved.get('case')==case_name)
    for group, fields in GROUPS.items():
        identity=current[group]
        if usable(group,identity):
            rec=profile.get(group,{}).get(key(identity),{})
            out.update({k:rec[k] for k in fields if k in rec})
        if valid_saved and saved.get('scopes',{}).get(group)==identity:
            old=saved.get('values',{})
            out.update({k:old[k] for k in fields if k in old})
    if valid_saved and saved.get('lawsuit')==case.get('lawsuit') and case.get('lawsuit'):
        old=saved.get('values',{})
        out.update({k:old[k] for k in PROPOSAL if k in old})
    # Explicit case blanks are authoritative, including address, recipient and date.
    out.update({k:str(case.get(src,'') or '') for k,src in COMMON.items()})
    # Central non-empty fields take precedence; old profiles remain usable.
    # Empty optional fields can still be completed in the scoped letter form.
    out.update(central_letter_fields(case))
    if out.get('coordination'):out['no_coordination']=False
    return out

def central_letter_fields(case):
    return {k:str(case[k]).strip() for k in LETTER_SERVICE_LABELS
            if case.get(k) is not None and str(case[k]).strip()}

def save(root, path, case, case_name, extra, remember=False):
    current=scopes(case)
    record={'schema':2,'case':case_name,'scopes':current,
            'lawsuit':case.get('lawsuit',''),'values':dict(extra)}
    atomic_json(path,record)
    if remember:
        target=profile_path(root)
        profile=read_object(target)
        for group,fields in GROUPS.items():
            identity=current[group]
            if usable(group,identity):
                profile.setdefault(group,{})[key(identity)]={k:extra[k] for k in fields if k in extra}
        atomic_json(target,profile)

def bind_submission(case, code, dxf_hash=''):
    """Invalidate submission facts on revision or known byte identity change."""
    result=dict(case)
    prior=str(result.get('submission_dxf_sha256',''))
    same=str(result.get('dossier','')).casefold()==code.casefold()
    if not same or (prior and dxf_hash and prior!=dxf_hash):
        result.update(submit_code='',kahy_date='',submission_date='',submission_dxf_sha256='',state='draft')
    result['dossier']=code
    return result
