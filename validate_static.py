from pathlib import Path
import ast
import csv
import xml.etree.ElementTree as ET
root = Path(__file__).resolve().parent
py = list(root.rglob('*.py')); xml = list(root.rglob('*.xml'))
for p in py: ast.parse(p.read_text(encoding='utf-8'), filename=str(p))
for p in xml: ET.parse(p)
mod = root/'addons/flores_transport'
manifest = ast.literal_eval((mod/'__manifest__.py').read_text())
for path in manifest['data'] + manifest['demo']: assert (mod/path).is_file(), path
with (mod/'security/ir.model.access.csv').open() as f: rows = list(csv.DictReader(f))
assert len(rows)==9 and len({r['id'] for r in rows})==9
assert all(r['perm_unlink']=='0' for r in rows if r['group_id:id'] in ('group_operator','group_gerencia'))
assert all(r['perm_write']==r['perm_create']=='0' for r in rows if r['group_id:id']=='group_gerencia')
assert set(r['model_id:id'] for r in rows)=={'model_flores_route','model_flores_trip','model_flores_booking'}
print(f'OK: {len(py)} Python, {len(xml)} XML, manifest y 9 ACL; sin ejecución Odoo.')
