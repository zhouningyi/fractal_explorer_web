#!/usr/bin/env python3
"""分形创造公式 · 本地 AI 评审服务

在原来 `python3 -m http.server` 的基础上多两件事：
  /score    —— CLIP 给一批缩略图打「新颖度 + 审美」分（MPS 加速，实时）
  /critique —— Ollama 视觉模型（llava）点评当前 9 个作品、挑最独特的

用法:
  python3 serve.py [端口]        # 默认 8000
  浏览器打开 http://localhost:8000/index.html

依赖: torch + transformers（已装）；/critique 还需本地 Ollama 跑着 llava:7b。
CLIP 首次调用会自动下 ~350MB 模型（缓存一次）。服务不在时网页会自动降级，纯静态照常用。
"""
import sys, os, json, base64, io, urllib.request, urllib.error, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
ROOT = os.path.dirname(os.path.abspath(__file__))
OLLAMA = 'http://localhost:11434/api/generate'
VLM_MODEL = os.environ.get('FE_VLM', 'llava:7b')
WORKS = os.path.join(ROOT, 'works.json')      # 「我的作品」持久化文件（端口/浏览器无关）
_works_lock = threading.Lock()

def works_get(body=None):
    try:
        with open(WORKS, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return []

def works_put(body):
    arr = body if isinstance(body, list) else body.get('works', [])
    with _works_lock:
        tmp = WORKS + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(arr, f, ensure_ascii=False)
        os.replace(tmp, WORKS)                # 原子写，避免半截文件
    return {'ok': True, 'count': len(arr)}

# ---------------- CLIP（懒加载，线程安全）----------------
_clip = {}
_clip_lock = threading.Lock()

def clip():
    if _clip:
        return _clip
    with _clip_lock:
        if _clip:
            return _clip
        import torch
        from transformers import CLIPModel, CLIPProcessor
        dev = 'mps' if torch.backends.mps.is_available() else 'cpu'
        sys.stderr.write(f'[serve] 加载 CLIP 到 {dev} …\n')
        m = CLIPModel.from_pretrained('openai/clip-vit-base-patch32').to(dev).eval()
        p = CLIPProcessor.from_pretrained('openai/clip-vit-base-patch32')
        d = dict(torch=torch, model=m, proc=p, dev=dev, archive=[])
        # 审美 = 与「好看」文本相似 − 与「难看」文本最大相似
        pos = ['a beautiful intricate detailed fractal artwork with elegant flowing structure']
        neg = ['a plain solid color image', 'random tv static noise', 'an almost empty black image', 'a boring flat gradient']
        d['pos'] = _txt(m, p, dev, pos)
        d['neg'] = _txt(m, p, dev, neg)
        _clip.update(d)
        sys.stderr.write('[serve] CLIP 就绪\n')
        return _clip

def _txt(m, p, dev, texts):
    import torch
    inp = p(text=texts, return_tensors='pt', padding=True).to(dev)
    with torch.no_grad():
        po = m.text_model(input_ids=inp['input_ids'], attention_mask=inp['attention_mask']).pooler_output
        e = m.text_projection(po)
    return e / e.norm(dim=-1, keepdim=True)

def _embed(imgs):
    c = clip(); import torch
    inp = c['proc'](images=imgs, return_tensors='pt').to(c['dev'])
    with torch.no_grad():
        po = c['model'].vision_model(pixel_values=inp['pixel_values']).pooler_output
        e = c['model'].visual_projection(po)
    return e / e.norm(dim=-1, keepdim=True)

def _dataurl_to_img(u):
    from PIL import Image
    b = u.split(',', 1)[1] if ',' in u else u
    return Image.open(io.BytesIO(base64.b64decode(b))).convert('RGB')

def do_score(body):
    c = clip(); import torch
    imgs = [_dataurl_to_img(u) for u in body['images']]
    emb = _embed(imgs)                                        # [N,512]
    aesth = (emb @ c['pos'].T).squeeze(-1) - (emb @ c['neg'].T).max(dim=-1).values   # [N]
    # 新颖度 = 1 − 与档案里最近邻的相似度（档案空则并列最高）
    if c['archive']:
        arch = torch.stack(c['archive']).to(c['dev'])
        nov = 1 - (emb @ arch.T).max(dim=-1).values
    else:
        nov = torch.ones(emb.shape[0], device=c['dev'])
    # 叠加「远离当前基准」
    if body.get('base'):
        be = _embed([_dataurl_to_img(body['base'])])[0]
        nov = 0.6 * nov + 0.4 * (1 - emb @ be)
    return [{'aesthetic': float(aesth[i]), 'novelty': float(nov[i])} for i in range(emb.shape[0])]

def do_remember(body):
    c = clip()
    emb = _embed([_dataurl_to_img(u) for u in body['images']])
    for r in emb:
        c['archive'].append(r.detach().cpu())
    del c['archive'][:-600]                                   # 档案上限
    return {'archive': len(c['archive'])}

def do_reset(body):
    clip()['archive'].clear()
    return {'archive': 0}

# ---------------- Ollama 视觉模型点评 ----------------
def _montage(imgs, cols=3):
    from PIL import Image, ImageDraw
    w, h = 240, 180; rows = (len(imgs) + cols - 1) // cols
    canvas = Image.new('RGB', (cols * w, rows * h), (10, 12, 16))
    dr = ImageDraw.Draw(canvas)
    for i, im in enumerate(imgs):
        x, y = (i % cols) * w, (i // cols) * h
        canvas.paste(im.resize((w, h)), (x, y))
        dr.rectangle([x, y, x + 22, y + 18], fill=(0, 0, 0))
        dr.text((x + 6, y + 4), str(i + 1), fill=(255, 255, 0))
    return canvas

def do_critique(body):
    imgs = [_dataurl_to_img(u) for u in body['images']]
    mont = _montage(imgs)
    buf = io.BytesIO(); mont.save(buf, 'PNG')
    b64 = base64.b64encode(buf.getvalue()).decode()
    prompt = (
        "This is a 3x3 grid of 9 algorithmic fractal artworks, numbered 1-9 (top-left is 1). "
        "As an art curator, judge them for visual beauty AND uniqueness of style. "
        "Reply ONLY compact JSON: {\"best\": <number 1-9 most striking/unique>, "
        "\"style\": \"<3-6 word description of #best's style>\", "
        "\"scores\": {\"1\": <0-10>, ..., \"9\": <0-10>}}"
    )
    req = urllib.request.Request(
        OLLAMA,
        data=json.dumps({'model': VLM_MODEL, 'prompt': prompt, 'images': [b64],
                         'stream': False, 'options': {'temperature': 0.2}}).encode(),
        headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=120) as r:
        resp = json.loads(r.read())['response']
    # 尽力从回复里抠出 JSON
    parsed = None
    try:
        s = resp[resp.index('{'): resp.rindex('}') + 1]
        parsed = json.loads(s)
    except Exception:
        pass
    return {'raw': resp, 'parsed': parsed, 'model': VLM_MODEL}

# ---------------- HTTP ----------------
ROUTES = {'/score': do_score, '/remember': do_remember, '/reset': do_reset, '/critique': do_critique, '/works': works_put}
API_PATHS = set(ROUTES) | {'/health'}

class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def _cors(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    def _json(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code); self._cors()
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers(); self.wfile.write(b)

    def end_headers(self):
        if self.path in API_PATHS:
            self._cors()
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.end_headers()

    def do_GET(self):
        if self.path == '/health':
            return self._json(200, {'ok': True, 'vlm': VLM_MODEL})
        if self.path == '/works':
            return self._json(200, works_get())
        return super().do_GET()

    def do_POST(self):
        fn = ROUTES.get(self.path)
        if not fn:
            return self._json(404, {'error': 'no route'})
        try:
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or b'{}')
            return self._json(200, fn(body))
        except urllib.error.URLError as e:
            return self._json(502, {'error': f'Ollama 未运行或模型未就绪: {e}'})
        except Exception as e:
            import traceback; traceback.print_exc()
            return self._json(500, {'error': str(e)})

    def log_message(self, *a):
        pass

if __name__ == '__main__':
    print(f'▶ 分形 + AI 评审服务: http://localhost:{PORT}/index.html   (VLM={VLM_MODEL})')
    ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
