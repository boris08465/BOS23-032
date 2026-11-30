"""Optional verification of memory files supplied separately; does not extract or publish them."""
import argparse,pathlib,json,hashlib
p=argparse.ArgumentParser();p.add_argument('images_directory',type=pathlib.Path,help='Contains S1/memory.elf, S2/memory.elf, S3/memory.elf; optional C0 and S0');args=p.parse_args()
root=pathlib.Path(__file__).resolve().parents[1];registry=json.loads((root/'verification/memory-images.json').read_text())
for row in registry['images']:
 f=args.images_directory/row['case']/'memory.elf'
 if not f.exists():
  if row['role']=='independent_incident':raise SystemExit('Missing main image: '+str(f))
  print('Optional image absent:',row['case']);continue
 assert f.stat().st_size==row['bytes'],row['case']+' size mismatch'
 with f.open('rb') as stream:h=hashlib.file_digest(stream,'sha256').hexdigest()
 assert h.lower()==row['sha256'].lower(),row['case']+' SHA-256 mismatch'
 print('PASS',row['case'],row['bytes'],h)
