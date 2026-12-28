"""Read-only inventory. Emit TSV to stdout. Never opens a database connection."""
from hashlib import sha256
from pathlib import Path
import zlib

def inventory():
    files = sorted(p for p in Path("work").rglob("*.knotrail") if p.is_file() and not p.is_symlink())
    pages=set()
    whole=set()
    print("path\tbytes\tallocated\tzlib1\tpage_payload\tnew_pages\twhole_duplicate\tsha256")
    for path in files:
        meta=path.stat()
        original=sha256()
        restored=sha256()
        enc=zlib.compressobj(1)
        dec=zlib.decompressobj()
        payload=unique=compressed=0
        with path.open('rb') as src:
            while chunk:=src.read(1<<20):
                original.update(chunk)
                data=enc.compress(chunk)
                compressed+=len(data)
                restored.update(dec.decompress(data))
                for i in range(0,len(chunk),4096):
                    block=chunk[i:i+4096]
                    key=sha256(block).digest()
                    if key not in pages:
                        pages.add(key)
                        payload+=len(block)
                        unique+=1
        tail=enc.flush()
        compressed+=len(tail)
        restored.update(dec.decompress(tail))
        restored.update(dec.flush())
        assert dec.eof and restored.digest()==original.digest(),path
        after=path.stat()
        assert (meta.st_size,meta.st_mtime_ns,meta.st_ino)==(after.st_size,after.st_mtime_ns,after.st_ino),path
        digest=original.hexdigest()
        print(path,meta.st_size,meta.st_blocks*512,compressed,payload,unique,int(digest in whole),digest,sep='\t',flush=True)
        whole.add(digest)
if __name__=="__main__":
    inventory()
