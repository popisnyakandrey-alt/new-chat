"""Настоящие TABLE_ID таблиц: в USER_OBJECTS OBJECT_ID, в USER_TABLES — TABLE_ID."""
import sys, json
sys.path.insert(0, '/vercel/share/v0-project/tools/grp')
from inventory import count_of

out = {}
for name in ['REESTRFL_RN', 'DECLARATION', 'WNS04001']:
    inner = "(SELECT TABLE_ID FROM USER_TABLES WHERE TABLE_NAME='%s')" % name
    tid = count_of(inner, 0, 999999)
    out[name] = tid
    print('%-14s TABLE_ID=%d' % (name, tid), flush=True)
with open('/tmp/tids.json', 'w') as fh:
    json.dump(out, fh)
