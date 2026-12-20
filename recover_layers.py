"""Read-only inspection of a user-selected RC20 GeoPackage for explicit resume."""
from pathlib import Path
import re, sqlite3
from contextlib import closing

REQUIRED=('WORK_SELECTED','FOREST_DD_IN_KAEK','FOREST_FINAL_SRC','DGM_PROP_FINAL_SRC','DGMDY_PARTS_CORRECTION','KORYFES_ARXIKOU_KAEK','KORYFES_DIEKDIKOUMENON','KORYFES_NEON_KAEK','DGMDY_AREA_BALANCE')
OPTIONAL=('DGMDY_VERTICES_DD','KORYFES_YPOD2','KORYFES_TELIKOU_KAEK','DGMDY_VERTEX_REGISTRY','DGMDY_VERTEX_MAP')

def inspect_gpkg(path,root,expected):
    p=Path(path).resolve();base=(Path(root)/'05_exports').resolve()
    m=re.fullmatch(r'(d[0-9]{6}(?:_n[0-9]{2}|_)v[0-9]{3})_TABLES\.gpkg',p.name,re.I)
    if not m or not p.is_file() or base not in p.parents:raise ValueError('Επιλέξτε το TABLES.gpkg της υπόθεσης μέσα στο 05_exports.')
    if not expected:raise ValueError('Επιλέξτε πρώτα τα ΚΑΕΚ στο WORK_KAEK.')
    with closing(sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)) as conn:
        names={r[0] for r in conn.execute('SELECT table_name FROM gpkg_contents')}
        missing=set(REQUIRED)-names
        if missing:raise ValueError('Λείπουν πίνακες της υπόθεσης: '+', '.join(sorted(missing)))
        selected_fields={r[1] for r in conn.execute('PRAGMA table_info("WORK_SELECTED")')}
        identity=next((x for x in ('KAEK','kaek','ΚΑΕΚ') if x in selected_fields),None)
        if identity is None:raise ValueError('Λείπει πεδίο ΚΑΕΚ από το WORK_SELECTED.')
        queries = {
            'KAEK': 'SELECT "KAEK" FROM "WORK_SELECTED"',
            'kaek': 'SELECT "kaek" FROM "WORK_SELECTED"',
            'ΚΑΕΚ': 'SELECT "ΚΑΕΚ" FROM "WORK_SELECTED"',
        }
        rows=[str(r[0]).strip() for r in conn.execute(queries[identity])]
        if set(rows)!=set(expected) or len(rows)!=len(set(expected)):raise ValueError('Τα ΚΑΕΚ του GeoPackage δεν συμφωνούν με την ενεργή επιλογή.')
        fields={r[1].upper() for r in conn.execute('PRAGMA table_info("KORYFES_DIEKDIKOUMENON")')}
        if 'REG_ID' in fields and not {'DGMDY_VERTEX_REGISTRY','DGMDY_VERTEX_MAP'}<=names:raise ValueError('Λείπει το ενιαίο μητρώο κορυφών.')
    order=list(REQUIRED)+[n for n in OPTIONAL if n in names]+sorted(n for n in names if re.fullmatch(r'KORYFES_KAEK_[A-Za-z0-9_]+',n))
    return p,m[1],order

def same_source_table(source,path):
    items=str(source).split('|')
    if Path(items[0]).resolve()!=Path(path).resolve():return None
    return next((x.split('=',1)[1] for x in items[1:] if x.startswith('layername=')),None)
