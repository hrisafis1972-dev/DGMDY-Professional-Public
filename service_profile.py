"""Portable service presets: explicitly selected, never imported implicitly."""
from pathlib import Path
import json
from .release_support import SERVICE_KEYS, atomic_json, validate_service

IDENTITY = ('inspection','service','seat','department','author','director','recipient')

def path(root):
    return Path(root)/'01_project'/'DGMDY_LOCAL_PROFILES.json'

def fields(values):
    return {k:str(values[k]).strip() if values[k] is not None else ''
            for k in SERVICE_KEYS if k in values}

def identity(values):
    return tuple(str(values.get(k,'')).strip().casefold() for k in IDENTITY)

def load(root):
    p=path(root)
    if not p.exists(): return []
    obj=json.loads(p.read_text(encoding='utf-8'))
    if not isinstance(obj,dict) or obj.get('schema')!=1 or not isinstance(obj.get('profiles'),list):
        raise ValueError('Μη έγκυρο αρχείο φορητών προφίλ. Δεν αντικαταστάθηκε.')
    out=[]
    for entry in obj['profiles']:
        if not isinstance(entry,dict):raise ValueError('Μη έγκυρη εγγραφή προφίλ.')
        values=fields(entry)
        validate_service(values,True,require_ratification=False)
        out.append(values)
    if len({identity(v) for v in out})!=len(out):raise ValueError('Διπλότυπα προφίλ.')
    return out

def save(root, values):
    values=fields(values)
    validate_service(values,True,require_ratification=False)
    profiles=[p for p in load(root) if identity(p)!=identity(values)]
    profiles.append(values)
    atomic_json(path(root),{'schema':1,'profiles':profiles})

def import_case(source):
    obj=json.loads(Path(source).read_text(encoding='utf-8'))
    if not isinstance(obj,dict):raise ValueError('Μη έγκυρα στοιχεία υπόθεσης.')
    return fields(obj)

def label(values):
    return ' | '.join(str(values.get(k,'') or '—') for k in IDENTITY)
