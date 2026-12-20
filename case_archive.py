"""Non-destructive case archive. Never edits an input or overwrites an archive."""
from pathlib import Path
from .case_identity import validate_case_code
import base64
import os
import hashlib, json, re, shutil, tempfile, sqlite3, unicodedata
from datetime import datetime
from contextlib import closing
from .xml_input import SubElement, tostring
import zipfile
import logging

LOGGER = logging.getLogger(__name__)

def _file_path(path):
    path=Path(path)
    if os.name=='nt' and len(str(path.absolute()))>=248:
        absolute=str(path.absolute())
        if not absolute.startswith('\\\\?\\'):
            return Path('\\\\?\\UNC\\'+absolute[2:] if absolute.startswith('\\\\') else '\\\\?\\'+absolute)
    return path


def digest(path):
    h=hashlib.sha256()
    with _file_path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def community_key(value):
    return ''.join(c for c in unicodedata.normalize('NFD', str(value).upper()) if c.isalnum())

# Central archive is separate from the RC20 working root.


def _group_ids(values):
    if not isinstance(values, (tuple, list, set)) or not 1<=len(values)<=20:
        raise ValueError('Μη έγκυρη πλήρης ομάδα ΚΑΕΚ.')
    if any(not isinstance(v,str) or not re.fullmatch(r'[0-9]{12}',v) for v in values) or len(set(values))!=len(values):
        raise ValueError('Μη έγκυρη πλήρης ομάδα ΚΑΕΚ.')
    return sorted(values)


def group_identity(kaeks):
    ids=_group_ids(kaeks)
    if len(ids)==1:return 'KAEK_'+ids[0]
    fingerprint=hashlib.sha256(','.join(ids).encode('ascii')).hexdigest()[:16]
    return 'KAEK_MULTI_'+ids[0]+f'_N{len(ids):02d}_H'+fingerprint


def _group_matches(group,kaeks):
    ids=_group_ids(kaeks)
    if group==group_identity(ids):return True
    # Historic folders may use the first selected KAEK, not the minimum.
    return len(ids)>1 and group in {'KAEK_MULTI_'+v+f'_N{len(ids):02d}' for v in ids}


def ordered_group(raw, expected):
    ids=[v for v in re.split(r'[,;\s]+',str(raw).strip()) if v]
    if set(ids)!=set(expected):
        raise ValueError('Στο Βήμα 03 καταχωρίστε όλα τα ενεργά ΚΑΕΚ. Δεν απαιτείται νέα εκτέλεση RC20.')
    return group_identity(ids),ids

def geographic_base(root, community, group, code=None):
    raw=str(community).strip()
    if not raw or len(raw)>100 or not re.fullmatch(r"[\w .’'()-]+",raw) or not community_key(raw):
        raise ValueError('Συμπληρώστε έγκυρη Τοπική Κοινότητα στα στοιχεία υπόθεσης.')
    if not re.fullmatch(r'KAEK_(?:[0-9]{12}|MULTI_[0-9]{12}_N(?:0[2-9]|1[0-9]|20)(?:_H[0-9a-f]{16})?)',group):
        raise ValueError('Μη έγκυρος φάκελος ΚΑΕΚ: '+group)
    base=Path(root)/'05_exports'/'PARADOTEA'
    if not base.is_dir():raise ValueError('Δεν βρέθηκε το υπάρχον κεντρικό αρχείο: '+str(base))
    key=community_key(raw)
    matches=[p for p in base.iterdir() if p.is_dir() and community_key(p.name)==key]
    if len(matches)>1:raise ValueError('Πολλαπλοί φάκελοι της ίδιας κοινότητας: '+raw)
    target=(matches[0] if matches else base/key)/group
    if not target.resolve().is_relative_to(base.resolve()):raise ValueError('Μη ασφαλής διαδρομή αρχειοθέτησης.')
    return target

def case_manifests(root,case):
    base=Path(root)/'05_exports'
    candidates=list((base/'PARADOTEA').glob('*/*/03_CHECKS/ARCHIVE_MANIFEST*.json'))
    candidates+=list((base/'PARADOTEA').glob('*/*/*/PARADOTEA_*/ARCHIVE_MANIFEST.json'))
    candidates+=list((base/'YPOTHESEIS'/case).glob('*/PARADOTEA_*/ARCHIVE_MANIFEST.json'))
    result=[]
    for p in candidates:
        try:
            data=json.loads(p.read_text(encoding='utf8'))
            if isinstance(data,dict) and data.get('case')==case:result.append((p,data))
        except (OSError,ValueError):
            LOGGER.warning("Unreadable or invalid archive manifest excluded from the recovery listing.")
            continue
    return sorted(result,key=lambda x:(str(x[1].get('created','')),str(x[0])))

def manifest_folder(path):
    return path.parent.parent if path.parent.name=='03_CHECKS' else path.parent


def _check_group_folder(folder,group,kaeks):
    expected=_group_ids(kaeks)
    if not _group_matches(group,expected):
        raise ValueError('Ταυτότητα φακέλου διαφορετική από την πλήρη ομάδα ΚΑΕΚ.')
    if not folder.exists():return
    manifests=list(folder.glob('03_CHECKS/ARCHIVE_MANIFEST*.json'))
    manifests+=list(folder.glob('*/PARADOTEA_*/ARCHIVE_MANIFEST.json'))
    if not manifests and any(p.is_file() for p in folder.rglob('*')):
        raise ValueError('Υπάρχει φάκελος χωρίς επαληθεύσιμη ταυτότητα ΚΑΕΚ. Δεν θα χρησιμοποιηθεί.')
    for path in manifests:
        try:
            data=json.loads(path.read_text(encoding='utf8'))
            if (data.get('kaek_group')!=group or
                    _group_ids(data.get('context',{}).get('kaeks'))!=expected):
                raise ValueError('Άλλη ομάδα')
        except (OSError,ValueError,TypeError,AttributeError) as exc:
            raise ValueError('Ο φάκελος έχει άγνωστη ή διαφορετική ταυτότητα ΚΑΕΚ. Δεν θα χρησιμοποιηθεί.') from exc


def existing_archive_group(root,case,community,group,kaeks):
    """Reuse only an unambiguous historical folder; otherwise isolate the new group."""
    canonical=group_identity(kaeks)
    base=geographic_base(root,community,canonical)
    if base.exists():
        _check_group_folder(base,canonical,kaeks)
        return canonical
    alternatives=[]
    if base.parent.is_dir():
        for folder in base.parent.iterdir():
            if not folder.is_dir() or not _group_matches(folder.name,kaeks):
                continue
            try:
                _check_group_folder(folder,folder.name,kaeks)
                if list(folder.glob('03_CHECKS/ARCHIVE_MANIFEST*.json')):
                    alternatives.append(folder.name)
            except ValueError:
                LOGGER.warning("Archive group identity did not validate; excluded from recovery.")
                continue
    return alternatives[0] if len(alternatives)==1 else canonical


def _required_sources(code,layouts,status,names):
    required={code+'.dxf',code+'.qgz'}
    if 1 in layouts:required.update((code+'_YPOD_1.qpt',code+'_YPOD_1.pdf'))
    if 2 in layouts:
        required.add(code+'_YPOD_2.qpt')
        if status!='REVIEW_AFTER_SUBMISSION':
            required.update((code+'.pdf','ΧΑΡΤΗΣ Α2_'+code+'.pdf'))
    missing=required-set(names)
    if status=='PREPARED_FOR_SIGNATURE':
        if set(layouts)!={1,2}:missing.add('Υποδείγματα 1 και 2')
        for pattern,label in (
            (re.escape(code)+r'_DIAVIVASTIKO_FINAL_v[0-9]+\.odt','FINAL ODT'),
            (re.escape(code)+r'_DIAVIVASTIKO_FINAL_v[0-9]+\.json','FINAL ODT metadata'),
            (r'd[0-9]{6}(?:_n[0-9]{2}|_)v[0-9]{3}_TABLES\.gpkg','RC20 TABLES GPKG'),
        ):
            if not any(re.fullmatch(pattern,n,re.I) for n in names):missing.add(label)
        for name in names:
            if re.fullmatch(re.escape(code)+r'_DIAVIVASTIKO_FINAL_v[0-9]+\.odt',name,re.I) and Path(name).with_suffix('.json').name not in names:
                missing.add('Metadata '+name)
        missing.update({'CASE_VARIABLES.json','KORYFES_ARXIKOU_KAEK.csv',
                        'KORYFES_DIEKDIKOUMENON_TMHMATON.csv','KORYFES_NEON_KAEK.csv'}-set(names))
    return sorted(missing)


def verify_manifest(central, manifest):
    """Validate identities, mandatory roles and every listed file. No empty success."""
    central=Path(central).resolve()
    try:
        if not isinstance(manifest,dict):raise ValueError('Μη έγκυρο manifest')
        validate_case_code(manifest['case'])
        code=manifest['version']
        if not re.fullmatch(r'd[0-9]{6}(?:_n[0-9]{2}|_)v[0-9]{3}',code,re.I):raise ValueError('Έκδοση')
        status=manifest['status']
        if status not in ('PREPARED_FOR_SIGNATURE','DRAFT_REVIEW_ONLY','REVIEW_AFTER_SUBMISSION'):raise ValueError('Κατάσταση')
        context=manifest['context']
        if not _group_matches(manifest['kaek_group'],context['kaeks']):raise ValueError('Ομάδα ΚΑΕΚ')
        files=manifest['files']
        if not isinstance(files,dict) or not files:raise ValueError('Κενός κατάλογος αρχείων')
        roles=manifest.get('roles')
        if manifest.get('schema')=='DGMDY_ARCHIVE_2':
            layouts=manifest['available_layouts']
            if (not isinstance(layouts,list) or len(set(layouts))!=len(layouts) or not set(layouts)<={1,2}
                or not isinstance(roles,dict) or set(roles.values())!=set(files) or len(roles)!=len(files)):
                raise ValueError('Ασυμφωνία ρόλων αρχείων')
        elif 'schema' not in manifest:
            # Infer original roles from pre-0.11.62 filenames without modifying archives.
            roles={}
            for name in files:
                n=Path(name).name
                if Path(name).suffix.lower()=='.qgz':key=code+'.qgz'
                elif n.startswith('ΧΑΡΤΗΣ Α1_'+code):key=code+'_YPOD_1.pdf'
                elif n.startswith('ΧΑΡΤΗΣ Α2_'+code):key='ΧΑΡΤΗΣ Α2_'+code+'.pdf'
                else:key=re.sub(r'_[0-9]{3}(?=\.[^.]+$)','',n)
                if key in roles:raise ValueError('Αμφίσημος ρόλος παλαιού manifest')
                roles[key]=name
            layouts=[no for no in (1,2) if code+'_YPOD_'+str(no)+'.qpt' in roles]
        else:raise ValueError('Άγνωστο σχήμα manifest')
        for role,name in roles.items():
            n=Path(name).name
            if role==code+'.qgz':
                valid=n.lower().endswith('.qgz')
            elif role==code+'_YPOD_1.pdf':
                valid=bool(re.fullmatch(re.escape('ΧΑΡΤΗΣ Α1_'+code)+r'(?:_[0-9]{3})?\.pdf',n))
            else:
                r=Path(role)
                valid=bool(re.fullmatch(re.escape(r.stem)+r'(?:_[0-9]{3})?'+re.escape(r.suffix),n))
            if not valid:raise ValueError('Λανθασμένος ρόλος: '+role)
        # All deliverables belong to this community/group; only the QGZ is at archive root.
        for role,name in roles.items():
            path=Path(name)
            if role==code+'.qgz':
                if len(path.parts)!=1 or not re.fullmatch(re.escape(manifest['kaek_group'])+r'(?:_[0-9]{3})?\.qgz',path.name):
                    raise ValueError('Λανθασμένη θέση QGZ')
            elif len(path.parts)<3 or path.parts[1]!=manifest['kaek_group'] or community_key(path.parts[0])!=community_key(manifest['community']):
                raise ValueError('Αρχείο εκτός της δηλωμένης κοινότητας/ομάδας')
        missing=_required_sources(code,layouts,status,roles)
        if missing:return ['Λείπει '+n for n in missing]
        if status=='PREPARED_FOR_SIGNATURE':
            if (not re.fullmatch(r'[1-9][0-9]*',str(context['kahy']))
                or not re.fullmatch(r'[0-9a-f]{64}',context['dxf_sha256'])
                or files[roles[code+'.dxf']]['sha256']!=context['dxf_sha256']):
                raise ValueError('Ασυμφωνία ΚΑΗΥ ή DXF')
        problems=[]
        for name,expected in files.items():
            path=(central/name).resolve()
            if (not path.is_relative_to(central) or not _file_path(path).is_file()
                    or _file_path(path).stat().st_size!=expected['bytes'] or digest(path)!=expected['sha256']):
                problems.append(name)
        return problems
    except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
        return ['Μη έγκυρο manifest: '+str(exc)]

# Only for the locally generated QGZ snapshot; external QPT/XML limits are unchanged.
MAX_ARCHIVE_XML_BYTES = 1024 * 1024 * 1024


def _read_archive_project(source, info, selected_layout_names):
    from .xml_input import MAX_XML_BYTES, parse_element, iter_elements
    if info.file_size <= MAX_XML_BYTES:
        with source.open(info) as member:
            data = member.read(MAX_XML_BYTES + 1)
        project = parse_element(data)
        if selected_layout_names:
            layouts = project.find('Layouts')
            selected = set(selected_layout_names)
            found = set()
            if layouts is not None:
                for layout in list(layouts):
                    if layout.tag != 'Layout':
                        continue
                    if layout.get('name', '') in selected:
                        found.add(layout.get('name', ''))
                    else:
                        layouts.remove(layout)
            if found != selected:
                raise ValueError('Δεν βρέθηκαν όλες οι επιλεγμένες χαρτοσυνθέσεις στο QGZ.')
        return project
    if info.file_size > MAX_ARCHIVE_XML_BYTES or not selected_layout_names:
        raise ValueError('Το QGZ υπερβαίνει το όριο XML αρχειοθέτησης.')
    # The guarded iterator validates the same immutable ZIP member.
    selected = set(selected_layout_names)
    found = set()
    stack = []
    skipped = None
    with source.open(info) as member:
        for event, elem in iter_elements(member, MAX_ARCHIVE_XML_BYTES):
            if event == 'start':
                if (len(stack) == 2 and stack[-1].tag == 'Layouts'
                        and elem.tag == 'Layout'):
                    name = elem.get('name', '')
                    if name in selected:
                        found.add(name)
                    else:
                        skipped = elem
                stack.append(elem)
            else:
                if skipped is not None:
                    if elem is skipped:
                        stack[-2].remove(elem)
                        skipped = None
                    elif len(stack) > 1:
                        stack[-2].remove(elem)
                    elem.clear()
                stack.pop()
                if not stack:
                    project = elem
    if found != selected:
        raise ValueError('Δεν βρέθηκαν όλες οι επιλεγμένες χαρτοσυνθέσεις στο QGZ.')
    return project


def _prune_unarchived_allocations(project, archived_sources):
    """Remove only unselected auxiliary EX layers from the archived snapshot.

    Fail closed if a retained layout still references a layer not copied to the
    archive. The live QGIS project is never changed.
    """
    sources = {Path(p).resolve() for p in archived_sources}
    registry = project.find('projectlayers')
    if registry is None:
        return
    rejected = set()
    for layer in list(registry.findall('maplayer')):
        uri = layer.findtext('datasource', '')
        path = Path(uri.partition('|')[0])
        if path.name.casefold() != 'dgmdy_exairetea.gpkg' or path.resolve() in sources:
            continue
        layer_id = layer.findtext('id', '')
        if not layer_id:
            raise ValueError('Αδυναμία ταυτοποίησης μη αρχειοθετημένου επιπέδου ΕΞ.')
        for layout in project.findall('./Layouts/Layout'):
            for element in layout.iter():
                if (element.text and element.text.strip() == layer_id) or layer_id in element.attrib.values():
                    raise ValueError('Επιλεγμένη χαρτοσύνθεση αναφέρεται σε μη αρχειοθετημένο επίπεδο ΕΞ.')
        rejected.add(layer_id)
        registry.remove(layer)
    if rejected:
        # QGIS may keep layer references in tree/custom rendering order. Hidden
        # EX layers normally have no tree node; handle both representations.
        for parent in project.iter():
            for child in list(parent):
                if child.tag in ('layer-tree-layer', 'layer', 'item', 'layer-tree-layer-ref', 'layer-setting'):
                    if (child.get('id') in rejected or child.get('layerid') in rejected
                            or child.get('layer') in rejected or (child.text or '').strip() in rejected):
                        parent.remove(child)


def _finalize_qgz(qgz, destination, central, archived_sources, selected_layout_names=()):
    """Rebase snapshot references against the final QGZ location."""
    central=central.resolve()
    project_dir=destination.parent.resolve()
    dependencies=[]

    def rebase(uri):
        filename,separator,options=uri.partition('|')
        path=Path(filename)
        if not path.is_absolute():
            return uri,False
        original=path.resolve()
        archive=archived_sources.get(original,original)
        if archive.is_relative_to(central):
            return './'+archive.relative_to(project_dir).as_posix()+separator+options,True
        return uri,False

    patched=qgz.with_name('project.tmp')
    with zipfile.ZipFile(qgz) as source, zipfile.ZipFile(patched,'w',zipfile.ZIP_DEFLATED) as output:
        for info in source.infolist():
            if info.filename.endswith('.qgs'):
                project=_read_archive_project(source, info, selected_layout_names)
                if selected_layout_names:
                    _prune_unarchived_allocations(project, archived_sources)
                properties=project.find('properties')
                if properties is None:
                    properties=SubElement(project,'properties')
                paths=properties.find('Paths')
                if paths is None:
                    paths=SubElement(properties,'Paths')
                absolute=paths.find('Absolute')
                if absolute is None:
                    absolute=SubElement(paths,'Absolute',type='bool')
                absolute.text='false'
                for layer in project.findall('./projectlayers/maplayer'):
                    datasource=layer.find('datasource')
                    if datasource is None or not datasource.text:
                        continue
                    uri=datasource.text
                    datasource.text,internal=rebase(uri)
                    if not internal:
                        # Provider URIs may contain credentials. Report the layer identity only.
                        dependencies.append({'kind':'layer','name':layer.findtext('layername',''),
                                             'provider':layer.findtext('provider','')})
                for item in project.iter():
                    if item.tag in ('Layer','layer-tree-layer') and item.get('source'):
                        item.set('source',rebase(item.get('source'))[0])
                    if item.tag=='LayoutItem' and item.get('file'):
                        resource=item.get('file')
                        if resource.startswith((':/','base64:')):
                            continue
                        if Path(resource).name == 'Coat_of_Arms_of_Greece_(Ministries).svg':
                            from .service_resources import resolve_resource, validate_resource
                            emblem = Path(resource)
                            if emblem.is_absolute() and emblem.is_file():
                                validate_resource('emblem',emblem)
                            else:
                                emblem = resolve_resource(central.parent.parent,'emblem')
                            item.set('file', 'base64:' + base64.b64encode(emblem.read_bytes()).decode('ascii'))
                            continue
                        target,internal=rebase(resource)
                        item.set('file',target)
                        if not internal:
                            dependencies.append({'kind':'layout_picture','name':item.get('id') or item.get('uuid','')})
                data=tostring(project,encoding='utf-8',xml_declaration=True)
            else:
                data=source.read(info)
            output.writestr(info,data)
    patched.replace(qgz)
    return dependencies


def archive_case(root,case,code,sources,render,metadata=None,submitted=False,*,community,group,available_layouts=(1,2),prepared=False):
    validate_case_code(case,root)
    if not re.fullmatch(r'd[0-9]{6}(?:_n[0-9]{2}|_)v[0-9]{3}',code,re.I):
        raise ValueError('Μη έγκυρος κωδικός υπόθεσης/έκδοσης.')
    if prepared and (submitted or set(available_layouts)!={1,2} or not re.fullmatch(r'[1-9][0-9]*',str((metadata or {}).get('kahy','')))):
        raise ValueError('Ολοκληρωμένος φάκελος απαιτεί δύο υποδείγματα και ΚΑΗΥ.')
    if prepared and (not any(n.endswith('.odt') and '_FINAL_' in n for n in sources)
                     or not re.fullmatch(r'[0-9a-f]{64}',str((metadata or {}).get('dxf_sha256','')))):
        raise ValueError('Ολοκληρωμένος φάκελος απαιτεί FINAL ODT και ταυτότητα DXF.')
    base=geographic_base(root,community,group,code)
    _check_group_folder(base,group,(metadata or {}).get('kaeks'))
    central=Path(root)/'05_exports'/'PARADOTEA'
    stage=Path(tempfile.mkdtemp(prefix='.archive_',dir=central))
    published=[]
    try:
        modes={}
        for name,source in sources.items():
            if Path(name).name!=name:raise ValueError('Μη έγκυρο όνομα αρχείου')
            source=Path(source)
            if not source.is_file():raise ValueError('Λείπει '+str(source))
            if source.suffix.lower()=='.gpkg':
                with closing(sqlite3.connect(source.resolve().as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(stage/name)) as dst:
                    src.backup(dst)
                    if dst.execute('PRAGMA quick_check').fetchone()[0]!='ok':raise ValueError('Μη έγκυρο αντίγραφο GeoPackage')
                modes[name]='sqlite_backup'
            else:
                shutil.copy2(source,stage/name)
                if digest(source)!=digest(stage/name):raise ValueError('Ασυμφωνία αντιγραφής '+name)
                modes[name]='exact_copy'
        render(stage)
        required=[code+'.dxf',code+'.qgz']
        pdfs=[]
        if 1 in available_layouts:
            required.append(code+'_YPOD_1.qpt')
            pdfs.append(code+'_YPOD_1.pdf')
        if 2 in available_layouts:
            required.append(code+'_YPOD_2.qpt')
            pdfs.append(code+'.pdf')
        if any(not (stage/n).is_file() or not (stage/n).stat().st_size for n in required+pdfs):raise ValueError('Ελλιπή παραδοτέα')
        for n in pdfs:
            with (stage/n).open('rb') as f:
                if f.read(5)!=b'%PDF-':raise ValueError('Μη έγκυρο PDF '+n)
        pair_dir='01_READY_FOR_SIGNATURE' if prepared else '01_FINAL_SUBMISSION'
        for d in (pair_dir,'02_TABLES','03_CHECKS','ΥΠΟΓΕΓΡ'):
            target=base/d
            if not target.resolve().is_relative_to(central.resolve()):raise ValueError('Μη ασφαλής υποφάκελος')
            target.mkdir(parents=True,exist_ok=True)
        # The exact official basenames are preserved even on repeated export.
        # Only a conflicting draft pair creates a numbered folder INSIDE 01_FINAL_SUBMISSION.
        # No signed PDF or AHY is published automatically; they remain user-managed.
        final=base/pair_dir
        pair=(code+'.dxf',) if submitted or 2 not in available_layouts else (code+'.dxf',code+'.pdf')
        if any((final/n).exists() and digest(final/n)!=digest(stage/n) for n in pair):
            for i in range(2,10000):
                revision=final/(code+f'_REV_{i:03d}')
                try:revision.mkdir(exist_ok=False)
                except FileExistsError:
                    LOGGER.debug("Archive revision already exists; trying the next revision.")
                    continue
                final=revision;break
            else:raise ValueError('Εξαντλήθηκαν οι εκδόσεις ζεύγους DXF/PDF')
        def unique(dest):
            if not _file_path(dest).exists():return dest
            for i in range(2,10000):
                candidate=dest.with_name(dest.stem+f'_{i:03d}'+dest.suffix)
                if not _file_path(candidate).exists():return candidate
            raise ValueError('Εξαντλήθηκαν οι εκδόσεις αρχείου')
        mapping={}
        for src in sorted(stage.iterdir()):
            n=src.name
            if n==code+'.qgz':dest=unique(central/(group+'.qgz'))
            elif submitted and n in (code+'.pdf',code+'_AHY.pdf'):continue
            elif n in (code+'.dxf',code+'.pdf'):dest=final/n
            elif n==code+'_YPOD_1.pdf':dest=unique(base/('ΧΑΡΤΗΣ Α1_'+code+'.pdf'))
            elif n==code+'_AHY.pdf':continue # αποδεικτικό τοποθετείται από τον χρήστη
            elif src.suffix.lower() in ('.csv','.gpkg'):dest=unique(base/'02_TABLES'/n)
            elif n==code+'_OFFICIAL_CHECK.pdf' or src.suffix.lower() in ('.json','.txt') or n.lower().endswith('.pdf.aux.xml'):dest=unique(base/'03_CHECKS'/n)
            else:dest=unique(base/n)
            mapping[n]=dest
        # Copy A2 for the familiar map name as well as the exact submission pair.
        if not submitted and 2 in available_layouts:
            mapping['ΧΑΡΤΗΣ Α2_'+code+'.pdf']=unique(base/('ΧΑΡΤΗΣ Α2_'+code+'.pdf'))
            shutil.copy2(stage/(code+'.pdf'),stage/('ΧΑΡΤΗΣ Α2_'+code+'.pdf'))
        qgz_name=code+'.qgz'
        archived_sources={Path(source).resolve():mapping[name].resolve()
                          for name,source in sources.items() if name.lower().endswith('.gpkg') and name in mapping}
        # Names from the generated QPTs match the temporarily canonicalized QGZ names.
        from .xml_input import iter_elements
        selected_names=[]
        for no in available_layouts:
            with (stage/(code+'_YPOD_'+str(no)+'.qpt')).open('rb') as stream:
                _,layout_root=next(iter_elements(stream, MAX_ARCHIVE_XML_BYTES, events=('start',)))
                if layout_root.tag=='Layout' and layout_root.get('name'):
                    selected_names.append(layout_root.get('name'))
        dependencies=_finalize_qgz(stage/qgz_name,mapping[qgz_name],central,archived_sources,selected_names)
        def publish(src,dest):
            if not dest.resolve().is_relative_to(central.resolve()):raise ValueError('Μη ασφαλής διαδρομή')
            # Keep manifest and QGIS paths conventional while allowing long Win32 file names.
            dest=_file_path(dest)
            if dest.exists():
                if digest(src)==digest(dest):return
                raise FileExistsError(str(dest))
            with src.open('rb') as a,dest.open('xb') as b:
                published.append(dest);shutil.copyfileobj(a,b)
            if digest(src)!=digest(dest):raise ValueError('Ασυμφωνία αντιγραφής '+str(dest))
        for n,dest in mapping.items():publish(stage/n,dest)
        files={dest.relative_to(central).as_posix():{'bytes':_file_path(dest).stat().st_size,'sha256':digest(dest)}
               for dest in mapping.values()}
        pair_size=sum((stage/n).stat().st_size for n in (code+'.dxf',code+'.pdf') if (stage/n).is_file())
        manifest={'case':case,'community':str(community),'kaek_group':group,'version':code,'status':'PREPARED_FOR_SIGNATURE' if prepared else ('REVIEW_AFTER_SUBMISSION' if submitted else 'DRAFT_REVIEW_ONLY'),'created':datetime.now().isoformat(),'files':files,'sources':{n:str(p) for n,p in sources.items()},'dxf_pdf_bytes':pair_size,'context':metadata or {},'source_modes':modes,'signed_and_ahy_manual':True,'submission_pair_folder':str(final.relative_to(central))}
        manifest['schema']='DGMDY_ARCHIVE_2'
        manifest['available_layouts']=list(available_layouts)
        manifest['roles']={n:dest.relative_to(central).as_posix() for n,dest in mapping.items()}
        manifest['qgz_external_dependencies']=dependencies
        mp=stage/'ARCHIVE_MANIFEST.json';mp.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
        dest=unique(base/'03_CHECKS'/('ARCHIVE_MANIFEST_'+code+'.json'))
        publish(mp,dest)
        problems=verify_manifest(central,json.loads(dest.read_text(encoding='utf8')))
        if problems:
            raise ValueError('Ασυμφωνία αρχείων νέου manifest: '+', '.join(problems))
        return base,manifest
    except Exception:
        for dest in reversed(published):dest.unlink(missing_ok=True)
        raise
    finally:shutil.rmtree(stage,ignore_errors=True)
