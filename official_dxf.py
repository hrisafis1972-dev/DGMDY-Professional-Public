"""Use the supplied original R2000 template without recreating its symbol tables.
Only model entities, handle seed, optional auxiliary layer and two path metadata values are changed.
No QGIS or third-party dependencies. No coordinate conversions.
"""
from pathlib import Path
from tempfile import NamedTemporaryFile
import re, hashlib
TEMPLATE=Path(__file__).parent/'templates'/'KTHMATOLOGIO_TABLE_A.dxf'
TEMPLATE_URL='https://ktimatologio.gr/pliroforiako-yliko/dasi-kalypsi-prostasia/44'
TEMPLATE_SHA256='400dd4ef38f44ba344d9e0c749d1c19456ed10b185d31fc395bc5914d0023ef8'

def _verified_template_bytes(path):
    with Path(path).open('rb') as stream:
        data=stream.read(403842)
    if hashlib.sha256(data).hexdigest()!=TEMPLATE_SHA256:
        raise ValueError('Το αρχείο δεν ταυτίζεται με την επαληθευμένη έκδοση του επίσημου DXF Πίνακα Α.')
    return data

def workspace_template(root):
    cached=Path(root)/'04_layouts'/TEMPLATE.name
    for path in (cached,TEMPLATE):
        if path.exists():
            _verified_template_bytes(path)
            return path
    raise FileNotFoundError('Χρησιμοποιήστε «Επιλογή επίσημου DXF Πίνακα Α» στο Βήμα 05. Πηγή: '+TEMPLATE_URL)

def install_workspace_template(root,source):
    data=_verified_template_bytes(source)
    target=Path(root)/'04_layouts'/TEMPLATE.name
    target.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(dir=target.parent,delete=False) as stream:
        temporary=Path(stream.name)
    try:
        temporary.write_bytes(data)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return target

OFFICIAL=('DBOUND_FOR','BOUND_UNIMPL','FOREST_FINAL','TOPO_PROP','PST_KAEK','KORYFES','VST','EAS','EI_PNT','EIA','VST_FINAL','EAS_FINAL','AREA_D','AREA_A','DGM_PROP_FINAL','KYROSH','LINE_XM_VST')
AUX='AUX_AREA_LABELS'
def read(path):
    lines=Path(path).read_bytes().decode('cp1253',errors='strict').splitlines()
    if len(lines)%2:raise ValueError('Invalid ASCII DXF pair count')
    return [(int(lines[i].strip()),lines[i+1]) for i in range(0,len(lines),2)]
def eq(p,k,v):return p[0]==k and p[1].strip()==v
def section(p,name):
    a=next(i+2 for i in range(len(p)-1) if eq(p[i],0,'SECTION') and eq(p[i+1],2,name))
    b=next(i for i in range(a,len(p)) if eq(p[i],0,'ENDSEC'))
    return a,b
def records(p,a,b):
    indices=[i for i in range(a,b) if p[i][0]==0]+[b]
    return [p[x:y] for x,y in zip(indices,indices[1:])]
def val(r,k,default=None):return next((v.strip() for c,v in r if c==k),default)
def table(p,name):
    a,b=section(p,'TABLES'); start=next(i for i in range(a,b-1) if eq(p[i],0,'TABLE') and eq(p[i+1],2,name)); end=next(i for i in range(start+2,b) if eq(p[i],0,'ENDTAB'));return start,end
def layer_records(p):
    a,b=table(p,'LAYER');return {val(r,2):r for r in records(p,a+2,b) if eq(r[0],0,'LAYER')}
def layer_signature(r):
    # Exclude only record identity; preserve all design attributes and flags.
    return tuple((k,v.strip()) for k,v in r if k not in (5,330))
def compare_template(path,template=TEMPLATE):
    ref=read(template); actual=read(path); r=layer_records(ref); a=layer_records(actual)
    differences=[n for n in OFFICIAL if n not in a or layer_signature(a[n])!=layer_signature(r[n])]
    for name in ('STYLE','LTYPE'):
        x,y=table(ref,name);u,v=table(actual,name)
        if ref[x:y]!=actual[u:v]:differences.append(name+' table')
    for key in ('$ACADVER','$DWGCODEPAGE','$INSUNITS'):
        def header(p):return p[next(i for i,x in enumerate(p) if eq(x,9,key))+1][1].strip()
        if header(ref)!=header(actual):differences.append(key)
    return differences

def path_metadata_indices(p):
    """Recognize the two categories of known path metadata in OBJECTS only."""
    try:a_obj,b_obj=section(p,'OBJECTS')
    except StopIteration:return []
    matches=[]
    for i in range(a_obj,b_obj):
        k,v=p[i]
        if (k==303 and v.lstrip().startswith(chr(92)*2)) or (
                k==1000 and re.match(r'^[A-Za-z]:[\\/]',v.lstrip()) and 'mapcache' in v.lower()):
            matches.append(i)
    return matches

def apply_template(source,destination,template=TEMPLATE):
    source=Path(source);destination=Path(destination)
    if source.resolve()==destination.resolve():raise ValueError('Separate destination required')
    # The original verified template remains unchanged. Clear only the two
    # known path-bearing OBJECTS values, never model entities or symbol tables.
    p=read(template)
    for i in path_metadata_indices(p):p[i]=(p[i][0],'')
    s=read(source); a,b=section(p,'ENTITIES'); x,y=section(s,'ENTITIES')
    if any(val(r,67,'0')!='1' for r in records(p,a,b)):raise ValueError('Official template model space is not empty')
    original=[r for r in records(s,x,y) if val(r,67,'0')!='1']
    if not original:raise ValueError('Empty source model')
    layers=layer_records(p); missing=set(OFFICIAL)-set(layers)
    if missing:raise ValueError('Missing template layers: '+str(missing))
    seed=next(i+1 for i,t in enumerate(p) if eq(t,9,'$HANDSEED'))
    h=max([int(p[seed][1].strip(),16)]+[int(v.strip(),16) for k,v in p if k in (5,105) and re.fullmatch('[0-9A-Fa-f]+',v.strip())])+1
    def handle():
        nonlocal h
        r=f'{h:X}';h+=1;return r
    u,v=table(p,'BLOCK_RECORD'); owner=next(val(r,5) for r in records(p,u+2,v) if val(r,2,'').lower()=='*model_space')
    unknown={val(r,8,'0') for r in original}-set(layers)
    if unknown-{AUX}:raise ValueError('Unmapped additional layers: '+str(unknown))
    if AUX in unknown:
        # Same visual convention as the actual AREA layer, separate nonofficial name.
        area='AREA_D' if any(val(r,8)=='AREA_D' for r in original) else 'AREA_A'
        new=[(k,handle() if k==5 else AUX if k==2 else v) for k,v in layers[area]]
        u,v=table(p,'LAYER'); first=next(i for i in range(u+2,v) if eq(p[i],0,'LAYER')); count=next(i for i in range(u+2,first) if p[i][0]==70)
        p[count]=(70,str(int(p[count][1])+1));p[v:v]=new
    entities=[]
    for r in original:
        kind=val(r,0)
        if kind not in ('TEXT','LWPOLYLINE','POINT'):raise ValueError('Unsupported model entity: '+str(kind))
        if val(r,5) is None or val(r,330) is None:raise ValueError('Missing entity identity')
        newhandle=handle()
        entities.extend((k,newhandle if k==5 else owner if k==330 else 'Standard' if kind=='TEXT' and k==7 else v) for k,v in r)
    a,b=section(p,'ENTITIES');p[a:a]=entities;p[seed]=(5,f'{h:X}')
    raw=''.join(f'{k:>3}\r\n{v}\r\n' for k,v in p).encode('cp1253',errors='strict')
    # Check every serialized geometry and TEXT payload is unchanged, except style/identity.
    def payload(r):return [(k,v.strip()) for k,v in r if k not in (5,330,7)]
    a,b=section(p,'ENTITIES')
    if [payload(r) for r in original] != [payload(r) for r in records(p,a,b) if val(r,67,'0')!='1']:
        raise ValueError('DXF model entity payload mismatch')
    with destination.open('xb') as f:f.write(raw)
    differences=compare_template(destination,template)
    if differences:
        destination.unlink();raise ValueError('Template mismatch: '+str(differences))
    return {'entities':len(original),'template_sha256':hashlib.sha256(Path(template).read_bytes()).hexdigest(),'layer_differences':differences}
