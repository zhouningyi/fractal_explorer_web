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
THUMB_DIR = Path(__file__).parent / 'thumbs'      # 缩略图目录（悬停/图片预览用）
THUMB_MAX = 380                                    # 缩略图长边像素（兼顾 hover 小预览与点击大预览）
IMG_EXTS = {'.jpg', '.jpeg'}                       # 收进文件树作对照的图片

try:
    from PIL import Image
    _HAS_PIL = True
except ImportError:
    _HAS_PIL = False


def gen_thumb(jpg: Path, seq: int):
    """把一张 JPG 生成缩略图，返回相对路径（失败 None）。"""
    if not _HAS_PIL:
        return None
    try:
        THUMB_DIR.mkdir(exist_ok=True)
        im = Image.open(jpg)
        im.thumbnail((THUMB_MAX, THUMB_MAX), Image.LANCZOS)
        out = THUMB_DIR / f'{seq:04d}.jpg'
        im.convert('RGB').save(out, 'JPEG', quality=60)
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


def excluded(rel):
    return any(part.lower() in EXCLUDE_DIRS for part in rel.parts)

def is_da(stem):
    return re.search(r'da\d*$', stem, re.I) is not None   # 排除 DA 高清重复版

all_paths = sorted(SRC.rglob('*'))

# 第一遍：给所有非 DA 图片生成缩略图
seq = 0
thumb_of = {}                    # (dir, stem_lower) -> thumb 相对路径
img_thumb = {}                   # 图片 Path -> thumb
for p in all_paths:
    if p.suffix.lower() not in IMG_EXTS or not p.is_file():
        continue
    if excluded(p.relative_to(SRC)) or is_da(p.stem):
        continue
    seq += 1
    t = gen_thumb(p, seq)
    if t:
        img_thumb[p] = t
        thumb_of[(str(p.parent), p.stem.lower())] = t

# 第二遍：组装 FRS 条目 + 图片条目
folders = {}
count = 0
imgcount = 0
for p in all_paths:
    if not p.is_file():
        continue
    rel = p.relative_to(SRC)
    if excluded(rel):
        continue
    folder = rel.parts[0] if len(rel.parts) > 1 else '（根目录）'
    if p.suffix.lower() == '.frs':
        text = p.read_bytes().decode('cp1252', errors='replace')
        entry = {'name': p.name, 'kind': 'frs', 'tier': classify(text), 'frs': text}
        t = thumb_of.get((str(p.parent), p.stem.lower()))
        if t:
            entry['thumb'] = t
        folders.setdefault(folder, []).append(entry)
        count += 1
    elif p in img_thumb:
        folders.setdefault(folder, []).append({'name': p.name, 'kind': 'img', 'thumb': img_thumb[p]})
        imgcount += 1

data = [{'folder': k, 'files': sorted(v, key=lambda f: natkey(f['name']))}
        for k, v in sorted(folders.items(), key=lambda kv: natkey(kv[0]))]

js = 'const PRESETS = ' + json.dumps(data, ensure_ascii=False) + ';\n'
OUT.write_text(js, encoding='utf-8')
tiers = [f['tier'] for d in data for f in d['files'] if f.get('kind') == 'frs']
print(f'{count} 个 FRS + {imgcount} 张图片，{len(data)} 个文件夹 → {OUT} ({OUT.stat().st_size//1024} KB)')
print(f'精确 {tiers.count(0)} / 近似 {tiers.count(1)} / 内置兜底 {tiers.count(2)}')
print(f'缩略图 {len(img_thumb)} 个 → {THUMB_DIR}' + ('' if _HAS_PIL else ' （未装 PIL，跳过）'))
