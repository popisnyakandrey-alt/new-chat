"""Штатный поиск по физлицу: что приложение отдаёт по конкретному человеку."""
import sys, json, time
sys.path.insert(0, '/vercel/share/v0-project/tools/grp')
from rpc import build_frame, request

PEOPLE = [
    ('100682474', 'Лесковская Тамара Афанасьевна'),
    ('290422344', 'Веремчук Игорь Анатольевич'),
]

for unp, fio in PEOPLE:
    st, data, el = request(build_frame(fio, unp))
    text = data.decode('utf8', 'replace')
    print('=== УНП %s  %s' % (unp, fio))
    print('status=%s bytes=%d %.2fs' % (st, len(data), el))
    print(text[:1500])
    print()

# Без ФИО: только УНП
st, data, el = request(build_frame('', '100682474'))
print('=== только УНП, пустое ФИО')
print('status=%s bytes=%d %.2fs' % (st, len(data), el))
print(data.decode('utf8', 'replace')[:1500])
