#!/usr/bin/env python3
"""Extract Delphi DFM form resources from fe.exe and dump string-list items in order."""
import sys, struct, json
import pefile

EXE = '/tmp/fe202/fe.exe'

class R:
    def __init__(self, data):
        self.d = data; self.p = 0
    def byte(self):
        b = self.d[self.p]; self.p += 1; return b
    def read(self, n):
        v = self.d[self.p:self.p+n]; self.p += n; return v
    def shortstr(self):
        n = self.byte(); return self.read(n).decode('latin-1')
    def int_of(self, n, signed=True):
        return int.from_bytes(self.read(n), 'little', signed=signed)

def read_extended(r):
    # 10-byte 80-bit extended float
    b = r.read(10)
    frac = int.from_bytes(b[0:8], 'little')
    se = int.from_bytes(b[8:10], 'little')
    sign = -1 if (se >> 15) else 1
    exp = se & 0x7FFF
    if exp == 0 and frac == 0: return 0.0
    try:
        return sign * frac * 2.0 ** (exp - 16383 - 63)
    except OverflowError:
        return float('inf') * sign

def read_value(r):
    t = r.byte()
    if t == 0: return ('null', None)
    if t == 1:  # vaList
        vals = []
        while r.d[r.p] != 0:
            vals.append(read_value(r))
        r.byte()
        return ('list', vals)
    if t == 2: return ('int', r.int_of(1))
    if t == 3: return ('int', r.int_of(2))
    if t == 4: return ('int', r.int_of(4))
    if t == 5: return ('float', read_extended(r))
    if t == 6: return ('str', r.shortstr())
    if t == 7: return ('ident', r.shortstr())
    if t == 8: return ('bool', False)
    if t == 9: return ('bool', True)
    if t == 10:  # vaBinary
        n = r.int_of(4, signed=False); r.read(n); return ('binary', n)
    if t == 11:  # vaSet
        items = []
        while True:
            s = r.shortstr()
            if not s: break
            items.append(s)
        return ('set', items)
    if t == 12:  # vaLString
        n = r.int_of(4, signed=False); return ('str', r.read(n).decode('latin-1'))
    if t == 13: return ('nil', None)
    if t == 14:  # vaCollection
        items = []
        while r.d[r.p] != 0:
            if r.d[r.p] in (2,3,4):  # optional item order
                read_value(r)
            assert r.byte() == 1  # each item wrapped in vaList
            props = {}
            while r.d[r.p] != 0:
                name = r.shortstr()
                props[name] = read_value(r)
            r.byte()
            items.append(props)
        r.byte()
        return ('collection', items)
    if t == 15: return ('float', struct.unpack('<f', r.read(4))[0])
    if t == 16: return ('float', r.int_of(8) / 10000.0)
    if t == 17: return ('float', struct.unpack('<d', r.read(8))[0])
    if t == 18 or t == 20:  # vaWString / vaUTF8String
        n = r.int_of(4, signed=False)
        if t == 18: return ('str', r.read(n*2).decode('utf-16-le', 'replace'))
        return ('str', r.read(n).decode('utf-8', 'replace'))
    if t == 19: return ('int', r.int_of(8))
    raise ValueError(f'unknown value type {t} at {r.p}')

def read_object(r):
    # flags byte for inherited/child pos not handled (classic TPF0 rarely uses)
    cls = r.shortstr()
    name = r.shortstr()
    obj = {'class': cls, 'name': name, 'props': {}, 'children': []}
    while r.d[r.p] != 0:
        pname = r.shortstr()
        obj['props'][pname] = read_value(r)
    r.byte()
    while r.d[r.p] != 0:
        obj['children'].append(read_object(r))
    r.byte()
    return obj

def walk(obj, path, out):
    p = f"{path}/{obj['class']}:{obj['name']}"
    for k, v in obj['props'].items():
        if v[0] == 'list' and v[1] and all(x[0] == 'str' for x in v[1]):
            out.append((p, k, [x[1] for x in v[1]]))
    for ch in obj['children']:
        walk(ch, p, out)

pe = pefile.PE(EXE)
found = []
for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries:
    if entry.id != pefile.RESOURCE_TYPE['RT_RCDATA']:
        continue
    for res in entry.directory.entries:
        rname = str(res.name) if res.name else str(res.id)
        data_rva = res.directory.entries[0].data.struct.OffsetToData
        size = res.directory.entries[0].data.struct.Size
        data = pe.get_memory_mapped_image()[data_rva:data_rva+size]
        if data[:4] != b'TPF0':
            continue
        r = R(data); r.read(4)
        try:
            obj = read_object(r)
        except Exception as e:
            print(f'!! {rname}: parse failed: {e}', file=sys.stderr)
            continue
        walk(obj, rname, found)

for path, prop, items in found:
    if len(items) >= 8:
        print(f'### {path} .{prop} ({len(items)} items)')
        for i, s in enumerate(items):
            print(f'{i}\t{s}')
        print()
