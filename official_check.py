"""Store a user-associated portal check separately from submission evidence."""
from datetime import datetime
from pathlib import Path
import json
import re
import shutil
from tempfile import NamedTemporaryFile

from .case_archive import digest
from .release_support import atomic_json


def _record(root, case, dxf):
    if not re.fullmatch(r'[A-Za-z0-9_-]+',case):
        raise ValueError('Επιλέξτε έγκυρη ενεργή υπόθεση.')
    if not re.fullmatch(r'd[0-9]{6}(?:_n[0-9]{2}|_)v[0-9]{3}',dxf.stem,re.I):
        raise ValueError('Μη έγκυρη ενεργή έκδοση DXF.')
    identity=digest(dxf)
    folder=Path(root)/'10_app_logs'/'cases'/case/'OFFICIAL_CHECKS'
    return folder/f'{dxf.stem}_{identity[:16]}.json',identity


def store_official_check(root, case, dxf, source, expected_sha256):
    record,identity=_record(root,case,dxf)
    if identity!=expected_sha256:
        raise ValueError('Το ενεργό DXF άλλαξε πριν από την καταχώριση.')
    if record.is_file() and json.loads(record.read_text(encoding='utf8')).get('dxf_sha256')!=identity:
        raise ValueError('Σύγκρουση ταυτότητας αρχείου επίσημου ελέγχου.')
    record.parent.mkdir(parents=True,exist_ok=True)
    temporary=None
    try:
        with Path(source).open('rb') as pdf, NamedTemporaryFile(dir=record.parent,delete=False) as copy:
            temporary=Path(copy.name)
            if pdf.read(5)!=b'%PDF-':
                raise ValueError('Το αρχείο του επίσημου ελέγχου πρέπει να είναι PDF.')
            pdf.seek(0)
            shutil.copyfileobj(pdf,copy)
        pdf_hash=digest(temporary)
        target=record.parent/f'{record.stem}_{pdf_hash[:16]}.pdf'
        if digest(dxf)!=identity:
            raise ValueError('Το ενεργό DXF άλλαξε κατά την αντιγραφή.')
        if not target.exists():
            temporary.replace(target)
        if digest(target)!=pdf_hash:
            raise ValueError('Το αποθηκευμένο PDF επίσημου ελέγχου έχει αλλοιωθεί.')
        atomic_json(record,dict(case=case,version=dxf.stem,dxf_sha256=identity,
                                pdf_sha256=pdf_hash,pdf=target.name,kind='PORTAL_CHECK',
                                association='USER_CONFIRMED',recorded_at=datetime.now().isoformat()))
        return record
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def official_check_sources(root,case,dxf):
    record,identity=_record(root,case,dxf)
    if not record.is_file():
        return {}
    data=json.loads(record.read_text(encoding='utf8'))
    name=data.get('pdf','')
    if (data.get('kind')!='PORTAL_CHECK' or data.get('association')!='USER_CONFIRMED'
            or data.get('case')!=case or data.get('version')!=dxf.stem
            or data.get('dxf_sha256')!=identity or Path(name).name!=name
            or not re.fullmatch(re.escape(record.stem)+r'_[0-9a-f]{16}\.pdf',name)):
        raise ValueError('Η καταχώριση επίσημου ελέγχου δεν συμφωνεί με το ενεργό DXF.')
    pdf=record.parent/name
    if not pdf.is_file() or digest(pdf)!=data.get('pdf_sha256'):
        raise ValueError('Λείπει ή έχει αλλοιωθεί το PDF επίσημου ελέγχου.')
    label=dxf.stem+'_OFFICIAL_CHECK'
    return {label+'.pdf':pdf,label+'.json':record}
