#!/usr/bin/env python3
"""扫描分形作品目录，把所有 .FRS 打包成 presets.js 供 index.html 的文件树使用。

用法: python3 build_presets.py [作品目录] [输出js]
tier: 0=标量公式(精确) 1=FuncDisp(近似) 2=内置公式(z²+c兜底)
"""
import json
import re
import sys
from pathlib import Path

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else
           '/Users/zhouningyi/git/【数学的美学世界】/0-works/1-original')
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else
           Path(__file__).parent / 'presets.js')
EXCLUDE_DIRS = {'fe 202', 'fe202'}


def natkey(s: str):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', s)]


def classify(text: str) -> int:
    m = re.search(r'\[UserFrm\](.*?)(?=\n\[|\Z)', text, re.S | re.I)
    if not m:
        return 2
    body = m.group(1)
    return 1 if re.search(r'funcdisp', body, re.I) else 0


folders = {}
count = 0
for p in sorted(SRC.rglob('*')):
    if p.suffix.lower() != '.frs' or not p.is_file():
        continue
    rel = p.relative_to(SRC)
    if any(part.lower() in EXCLUDE_DIRS for part in rel.parts):
        continue
    folder = rel.parts[0] if len(rel.parts) > 1 else '（根目录）'
    text = p.read_bytes().decode('cp1252', errors='replace')
    folders.setdefault(folder, []).append({
        'name': p.name,
        'tier': classify(text),
        'frs': text,
    })
    count += 1

data = [{'folder': k, 'files': sorted(v, key=lambda f: natkey(f['name']))}
        for k, v in sorted(folders.items(), key=lambda kv: natkey(kv[0]))]

js = 'const PRESETS = ' + json.dumps(data, ensure_ascii=False) + ';\n'
OUT.write_text(js, encoding='utf-8')
tiers = [f['tier'] for d in data for f in d['files']]
print(f'{count} 个 FRS，{len(data)} 个文件夹 → {OUT} ({OUT.stat().st_size//1024} KB)')
print(f'精确 {tiers.count(0)} / 近似 {tiers.count(1)} / 内置兜底 {tiers.count(2)}')
