"""Offline allowlisted source release. No traversal of the local workspace."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo
ROOT=Path(__file__).resolve().parents[1]
FILES=["POCP Mainnet.command"]+"""
mainnet/__init__.py mainnet/registry.py mainnet/checks.py mainnet/README.md
README.md LICENSE mainnet/ANNONCE.md mainnet/pocp.conf mainnet/LICENSE-2.0.txt
indexer/store.py indexer/canonical.py indexer/core_regtest.py indexer/prototype.py
protocol/local_markers.py protocol/initialization_reference.py protocol/rarity_reference.py
protocol/regle-bip39-5plus-o0-v3.json protocol/SPECIFICATION.md protocol/RARITY.md
tests/test_rarity_reference.py tests/test_initialization_reference.py
scripts/package_mainnet.py
""".split()

def build():
    files={}
    for name in FILES:
        path=ROOT/name
        if path.resolve()!=path or not path.is_file():raise ValueError(name)
        files[name]=path.read_bytes()
    for folder in ("tests","indexer","protocol","scripts"):
        files[folder+"/__init__.py"]=b""
    files["SHA256SUMS"]="".join(f"{hashlib.sha256(v).hexdigest()}  {k}\n" for k,v in files.items()).encode()
    dest=ROOT/"POCP-mainnet-981612-RC.zip"
    with TemporaryDirectory(dir=ROOT) as folder:
        p=Path(folder)/dest.name
        with ZipFile(p,"w") as z:
            for name,data in files.items():
                item=ZipInfo(name)
                item.external_attr=(0o100755 if name.endswith(".command") else 0o100644)<<16
                z.writestr(item,data,compress_type=ZIP_DEFLATED)
        with ZipFile(p) as z:
            if z.namelist()!=list(files) or any(z.read(k)!=v for k,v in files.items()):
                raise ValueError("Invalid package")
        p.replace(dest)
    print(len(files),hashlib.sha256(dest.read_bytes()).hexdigest())
if __name__=="__main__":build()
