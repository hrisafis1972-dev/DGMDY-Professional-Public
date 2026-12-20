"""Case-scoped identity for post-RC20 production versions."""
import json
import logging
import re
from pathlib import Path

from .case_archive import digest
from .release_support import atomic_json

LOGGER = logging.getLogger(__name__)


def resolve(root, case, base):
    record_path = root / '10_app_logs' / 'cases' / case / 'ACTIVE_DXF.json'
    if not record_path.is_file():
        return base
    record = json.loads(record_path.read_text(encoding='utf-8'))
    if record['base_code'].casefold() != base.stem.casefold():
        return base
    expected_folder = (root / '05_exports' / 'PARADOTEA').resolve()
    path = (root / record['path']).resolve()
    if (record['case'] != case or not path.is_relative_to(expected_folder)
            or path.stem != record['version'] or not path.is_file()
            or digest(base) != record['base_sha256'] or digest(path) != record['sha256']):
        raise ValueError('Η ταυτότητα του ενεργού DXF δεν επαληθεύτηκε.')
    return path


def reserve(root, base):
    if not re.fullmatch(r'd\d{6}(?:_n\d{2}|_)v\d{3}', base.stem, re.I):
        raise ValueError('Μη έγκυρος κωδικός βασικού DXF RC20.')
    prefix = base.stem[:-3].lower()
    pattern = re.compile(re.escape(prefix) + r'(\d{3})(?:[_.]|$)', re.I)
    exports = root / '05_exports'
    versions = [int(base.stem[-3:])]
    for path in exports.rglob('*'):
        if match := pattern.match(path.name):
            versions.append(int(match[1]))
    for n in range(max(versions) + 1, 1000):
        code = f'{prefix}{n:03d}'
        if base.parent.name != '01_FINAL_SUBMISSION' or base.parent.parent.name.casefold() != base.stem.casefold():
            raise ValueError('Το βασικό DXF βρίσκεται εκτός της αριθμημένης δομής RC20.')
        folder = base.parent.parent.parent / code
        try:
            folder.mkdir()
        except FileExistsError:
            LOGGER.debug("DXF version reservation already exists; trying the next version.")
            continue
        (folder / (code + '_RUN.txt')).write_text('DRAFT — KYROSH', encoding='utf-8')
        submission = folder / '01_FINAL_SUBMISSION'
        submission.mkdir()
        return submission / (code + '.dxf')
    raise ValueError('Εξαντλήθηκαν οι διαθέσιμες εκδόσεις DXF.')


def activate(root, case, base, destination, result):
    record = dict(case=case, base_code=base.stem, base_sha256=result['source_sha256'],
                  version=destination.stem, path=destination.relative_to(root).as_posix(),
                  sha256=result['candidate_sha256'], official_acceptance=None)
    if digest(base) != record['base_sha256'] or digest(destination) != record['sha256']:
        raise ValueError('Το DXF άλλαξε κατά την παραγωγή της νέας έκδοσης.')
    if destination != base:
        atomic_json(destination.parent / (destination.stem + '_VERSION.json'), record)
    atomic_json(root / '10_app_logs' / 'cases' / case / 'ACTIVE_DXF.json', record)


def verify_draft_rebind(root, case, base, active, values, recorded, kaeks):
    """Allow only verified siblings of one RC20 source, with no submission evidence."""
    from .eco_registry import find_case_dxf
    from .dgmdy_dxf_validator import _entities, _read_pairs, _single
    if (values.get('case') != case or values.get('state') != 'draft'
            or str(values.get('submit_code','')).strip()
            or str(values.get('dossier','')).strip().casefold() != recorded.casefold()):
        raise ValueError('Δεν επιτρέπεται αυτόματος συγχρονισμός. Ελέγξτε τα στοιχεία, το στάδιο και τον ΚΑΗΥ της υπόθεσης.')
    saved = [k for k in re.split(r'[,;\s]+',str(values.get('kaek','')).strip()) if k]
    if not saved or len(set(saved)) != len(saved) or set(saved) != set(kaeks):
        raise ValueError('Τα αποθηκευμένα ΚΑΕΚ δεν συμφωνούν με την ενεργή υπόθεση.')
    if resolve(root,case,base).resolve() != active.resolve():
        raise ValueError('Η ενεργή έκδοση δεν επαληθεύτηκε.')
    if recorded.casefold() == base.stem.casefold():
        prior = base
    else:
        if not re.fullmatch(re.escape(base.stem[:-3])+r'\d{3}',recorded,re.I):
            raise ValueError('Ο προηγούμενος κωδικός δεν ανήκει στην ίδια γεωμετρική πηγή.')
        prior = find_case_dxf(root,recorded)
        if prior is None:
            raise ValueError('Δεν βρέθηκε μοναδικό προηγούμενο DXF.')
        record = json.loads((prior.parent/(prior.stem+'_VERSION.json')).read_text(encoding='utf8'))
        if (record.get('case') != case or record.get('base_code') != base.stem
                or record.get('version') != prior.stem
                or (root/record.get('path','')).resolve() != prior.resolve()
                or record.get('base_sha256') != digest(base)
                or record.get('sha256') != digest(prior)
                or record.get('official_acceptance') is not None):
            raise ValueError('Η ταυτότητα του προηγούμενου DXF δεν επαληθεύτηκε.')
    for path in {base,active,prior}:
        actual = {_single(e,1,'') for e in _entities(_read_pairs(path))
                  if e['type']=='TEXT' and _single(e,8)=='PST_KAEK'}
        if actual != set(kaeks):
            raise ValueError('Τα ΚΑΕΚ του DXF '+path.stem+' δεν συμφωνούν.')
