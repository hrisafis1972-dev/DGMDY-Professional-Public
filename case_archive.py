"""Non-destructive case archive. Never edits an input or overwrites an archive."""
from pathlib import Path
import base64
import os
import hashlib, json, re, shutil, tempfile, sqlite3, unicodedata
from datetime import datetime
from contextlib import closing
import xml.etree.ElementTree as ET
import zipfile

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


def ordered_group(raw, expected):
    ids=[v for v in re.split(r'[,;\s]+',str(raw).strip()) if v]
    if not 1<=len(ids)<=20 or any(not re.fullmatch(r'[0-9]{12}',v) for v in ids) or len(set(ids))!=len(ids) or set(ids)!=set(expected):
        raise ValueError('Στο Βήμα 03 καταχωρίστε όλα τα ενεργά ΚΑΕΚ. Δεν απαιτείται νέα εκτέλεση RC20.')
    return ('KAEK_'+ids[0] if len(ids)==1 else 'KAEK_MULTI_'+min(ids)+f'_N{len(ids):02d}'),ids

def geographic_base(root, community, group, code=None):
    raw=str(community).strip()
    if not raw or len(raw)>100 or not re.fullmatch(r"[\w .’'()-]+",raw) or not community_key(raw):
        raise ValueError('Συμπληρώστε έγκυρη Τοπική Κοινότητα στα στοιχεία υπόθεσης.')
    if not re.fullmatch(r'KAEK_(?:[0-9]{12}|MULTI_[0-9]{12}_N(?:0[2-9]|1[0-9]|20))',group):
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
            if data.get('case')==case:result.append((p,data))
        except (OSError,ValueError):continue
    return sorted(result,key=lambda x:(x[1].get('created',''),str(x[0])))

def manifest_folder(path):
    return path.parent.parent if path.parent.name=='03_CHECKS' else path.parent


def existing_archive_group(root,case,community,group,kaeks):
    """Keep the established group of an existing case when it is unambiguous."""
    base=geographic_base(root,community,group)
    if base.is_dir():
        return group
    alternatives=set()
    for path,metadata in case_manifests(root,case):
        folder=manifest_folder(path)
        name=metadata.get('kaek_group','')
        if (folder.parent.resolve()==base.parent.resolve() and folder.name==name
                and set(metadata.get('context',{}).get('kaeks',()))==set(kaeks)
                and re.fullmatch(r'KAEK_(?:[0-9]{12}|MULTI_[0-9]{12}_N[0-9]{2})',name)):
            alternatives.add(name)
    if len(alternatives)>1:
        raise ValueError('Υπάρχουν πολλοί παλαιοί φάκελοι της ίδιας ομάδας ΚΑΕΚ.')
    return next(iter(alternatives),group)


def verify_manifest(central, manifest):
    central = central.resolve()
    problems = []
    for name, expected in manifest['files'].items():
        path = (central / name).resolve()
        if (not path.is_relative_to(central) or not _file_path(path).is_file()
                or _file_path(path).stat().st_size != expected['bytes'] or digest(path) != expected['sha256']):
            problems.append(name)
    return problems

def _finalize_qgz(qgz, destination, central, archived_sources):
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
                from .xml_input import MAX_XML_BYTES, validate_xml
                with source.open(info) as member:
                    data=member.read(MAX_XML_BYTES+1)
                validate_xml(data)
                project=ET.fromstring(data)
                properties=project.find('properties')
                if properties is None:
                    properties=ET.SubElement(project,'properties')
                paths=properties.find('Paths')
                if paths is None:
                    paths=ET.SubElement(properties,'Paths')
                absolute=paths.find('Absolute')
                if absolute is None:
                    absolute=ET.SubElement(paths,'Absolute',type='bool')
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
                data=ET.tostring(project,encoding='utf-8',xml_declaration=True)
            else:
                data=source.read(info)
            output.writestr(info,data)
    patched.replace(qgz)
    return dependencies


def archive_case(root,case,code,sources,render,metadata=None,submitted=False,*,community,group,available_layouts=(1,2)):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',case) or not re.fullmatch(r'd[0-9]{6}(?:_n[0-9]{2}|_)v[0-9]{3}',code,re.I):
        raise ValueError('Μη έγκυρος κωδικός υπόθεσης/έκδοσης.')
    base=geographic_base(root,community,group,code)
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
        for d in ('01_FINAL_SUBMISSION','02_TABLES','03_CHECKS','ΥΠΟΓΕΓΡ'):
            target=base/d
            if not target.resolve().is_relative_to(central.resolve()):raise ValueError('Μη ασφαλής υποφάκελος')
            target.mkdir(parents=True,exist_ok=True)
        # The exact official basenames are preserved even on repeated export.
        # Only a conflicting draft pair creates a numbered folder INSIDE 01_FINAL_SUBMISSION.
        # No signed PDF or AHY is published automatically; they remain user-managed.
        final=base/'01_FINAL_SUBMISSION'
        pair=(code+'.dxf',) if submitted or 2 not in available_layouts else (code+'.dxf',code+'.pdf')
        if any((final/n).exists() and digest(final/n)!=digest(stage/n) for n in pair):
            for i in range(2,10000):
                revision=final/(code+f'_REV_{i:03d}')
                try:revision.mkdir(exist_ok=False)
                except FileExistsError:continue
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
            elif n==code+'_OFFICIAL_CHECK.pdf' or src.suffix.lower() in ('.json','.txt'):dest=unique(base/'03_CHECKS'/n)
            else:dest=unique(base/n)
            mapping[n]=dest
        # Copy A2 for the familiar map name as well as the exact submission pair.
        if not submitted and 2 in available_layouts:
            mapping['ΧΑΡΤΗΣ Α2_'+code+'.pdf']=unique(base/('ΧΑΡΤΗΣ Α2_'+code+'.pdf'))
            shutil.copy2(stage/(code+'.pdf'),stage/('ΧΑΡΤΗΣ Α2_'+code+'.pdf'))
        qgz_name=code+'.qgz'
        archived_sources={Path(source).resolve():mapping[name].resolve()
                          for name,source in sources.items() if name.lower().endswith('.gpkg') and name in mapping}
        dependencies=_finalize_qgz(stage/qgz_name,mapping[qgz_name],central,archived_sources)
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
        files={str(dest.relative_to(central)):{'bytes':_file_path(dest).stat().st_size,'sha256':digest(dest)}
               for dest in mapping.values()}
        pair_size=sum((stage/n).stat().st_size for n in (code+'.dxf',code+'.pdf') if (stage/n).is_file())
        manifest={'case':case,'community':str(community),'kaek_group':group,'version':code,'status':'REVIEW_AFTER_SUBMISSION' if submitted else 'DRAFT_REVIEW_ONLY','created':datetime.now().isoformat(),'files':files,'sources':{n:str(p) for n,p in sources.items()},'dxf_pdf_bytes':pair_size,'context':metadata or {},'source_modes':modes,'signed_and_ahy_manual':True,'submission_pair_folder':str(final.relative_to(central))}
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
