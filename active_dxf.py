"""Case-scoped identity for post-RC20 production versions."""
import json
import re
from pathlib import Path

from .case_archive import digest
from .release_support import atomic_json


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
