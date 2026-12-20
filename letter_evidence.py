"""PDF structural evidence check; not signature/official verification."""
import re
from .case_archive import digest

def inspect_pdf(path, signed=False):
    # Structural checks only. No rendering, embedded actions or trust validation.
    size=path.stat().st_size
    with path.open('rb') as stream:
        if size<128 or not re.match(rb'%PDF-[12]\.[0-9]',stream.read(8)):
            raise ValueError('Μη αναγνώσιμο PDF '+path.name)
        stream.seek(max(0,size-8192))
        tail=stream.read(8192)
        ref=re.search(rb'startxref\s+([0-9]{1,16})\s+%%EOF\s*$',tail)
        if not ref or int(ref[1])>=size:
            raise ValueError('Ελλιπές PDF '+path.name)
        stream.seek(int(ref[1]))
        header=stream.read(2048).lstrip()
        if not (header.startswith(b'xref') or
                (re.match(rb'[0-9]+\s+[0-9]+\s+obj',header) and re.search(rb'/Type\s*/XRef\b',header))):
            raise ValueError('Ασυμφωνία παραπομπών PDF '+path.name)
        if signed:
            stream.seek(0)
            buf=b''
            while True:
                block=stream.read(1024*1024)
                if not block:
                    raise ValueError('Δεν βρέθηκε ενσωματωμένο ByteRange υπογραφής.')
                buf=buf[-512:]+block
                if re.search(rb'/ByteRange\s*\[\s*0\s+\d+\s+\d+\s+\d+\s*\]',buf):
                    break
    return digest(path)


