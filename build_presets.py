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
THUMB_DIR = Path(__file__).parent / 'thumbs'      # 缩略图目录（悬停预览用）
THUMB_MAX = 200                                    # 缩略图长边像素

try:
    from PIL import Image
    _HAS_PIL = True
except ImportError:
    _HAS_PIL = False


def make_thumb(frs_path: Path, seq: int):
    """为 FRS 找同名 JPG，生成缩略图，返回相对路径（无则 None）。优先小图，跳过巨图。"""
    if not _HAS_PIL:
        return None
    jpg = next((frs_path.with_suffix(e) for e in ('.jpg', '.JPG', '.jpeg', '.JPEG')
                if frs_path.with_suffix(e).exists()), None)
    if not jpg:
        return None
    try:
        THUMB_DIR.mkdir(exist_ok=True)
        im = Image.open(jpg)
        im.thumbnail((THUMB_MAX, THUMB_MAX), Image.LANCZOS)
        out = THUMB_DIR / f'{seq:04d}.jpg'
        im.convert('RGB').save(out, 'JPEG', quality=62)
        return f'thumbs/{seq:04d}.jpg'
    except Exception:
        return None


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
seq = 0
thumbs = 0
for p in sorted(SRC.rglob('*')):
    if p.suffix.lower() != '.frs' or not p.is_file():
        continue
    rel = p.relative_to(SRC)
    if any(part.lower() in EXCLUDE_DIRS for part in rel.parts):
        continue
    folder = rel.parts[0] if len(rel.parts) > 1 else '（根目录）'
    text = p.read_bytes().decode('cp1252', errors='replace')
    seq += 1
    thumb = make_thumb(p, seq)
    if thumb:
        thumbs += 1
    entry = {'name': p.name, 'tier': classify(text), 'frs': text}
    if thumb:
        entry['thumb'] = thumb
    folders.setdefault(folder, []).append(entry)
    count += 1

data = [{'folder': k, 'files': sorted(v, key=lambda f: natkey(f['name']))}
        for k, v in sorted(folders.items(), key=lambda kv: natkey(kv[0]))]

js = 'const PRESETS = ' + json.dumps(data, ensure_ascii=False) + ';\n'
OUT.write_text(js, encoding='utf-8')
tiers = [f['tier'] for d in data for f in d['files']]
print(f'{count} 个 FRS，{len(data)} 个文件夹 → {OUT} ({OUT.stat().st_size//1024} KB)')
print(f'精确 {tiers.count(0)} / 近似 {tiers.count(1)} / 内置兜底 {tiers.count(2)}')
print(f'缩略图 {thumbs} 个 → {THUMB_DIR}' + ('' if _HAS_PIL else ' （未装 PIL，跳过）'))
