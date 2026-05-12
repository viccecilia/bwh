import json, hashlib, sys
import sys
m = sys.argv[1] if len(sys.argv) > 1 else 'runtime/results/DISK_DISK-REC_manifest.json'
try:
    with open(m,'r',encoding='utf-8') as f:
        manifest=json.load(f)
except Exception as e:
    print('Failed to load manifest', e)
    sys.exit(2)

ok=True
for r in manifest.get('backup_records', []):
    src=r['source_path']
    tgt=r['target_path']
    def sha(p):
        h=hashlib.sha256()
        with open(p,'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                h.update(chunk)
        return h.hexdigest()
    try:
        src_h=sha(src)
        tgt_h=sha(tgt)
    except Exception as e:
        print('ERROR reading files for', r.get('filename'), e)
        ok=False
        continue
    src_ok = src_h == r['sha256']
    tgt_ok = tgt_h == r['sha256']
    print(f"{r.get('filename')}: src==manifest? {src_ok}  tgt==manifest? {tgt_ok}")
    if not (src_ok and tgt_ok):
        ok=False
print('ALL_OK=', ok)
if not ok:
    sys.exit(1)
else:
    sys.exit(0)
