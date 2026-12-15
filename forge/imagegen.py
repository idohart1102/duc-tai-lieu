"""Tạo ảnh bằng gpt-image qua 9router; nếu 9router không có thì nhờ Codex CLI.

Biến môi trường (đặt trong .env ở gốc repo, file này không được commit):
  ROUTER_URL       mặc định http://localhost:20128/v1
  ROUTER_KEY       key 9router, hoặc
  ROUTER_KEY_FILE  đường dẫn tới file chứa key (chỉ đọc lúc gọi, không in ra)
  IMAGE_MODEL      mặc định cx/gpt-image-2.6-sunburst
  IMAGE_BACKEND    auto (mặc định) | router | codex
"""
import base64, json, os, shutil, subprocess, tempfile, time, urllib.error, urllib.request

from .util import ROOT, env

DEFAULT_MODEL = 'cx/gpt-image-2.6-sunburst'


def _key():
    k = env('ROUTER_KEY')
    if k:
        return k.strip()
    f = env('ROUTER_KEY_FILE')
    if f and os.path.exists(os.path.expanduser(f)):
        return open(os.path.expanduser(f)).read().strip()
    return ''


def router_ok():
    url = env('ROUTER_URL', 'http://localhost:20128/v1').rstrip('/')
    try:
        req = urllib.request.Request(url + '/models', headers={'authorization': 'Bearer ' + _key()})
        urllib.request.urlopen(req, timeout=5)
        return True
    except urllib.error.HTTPError as e:
        return e.code < 500
    except Exception:
        return False


def via_router(prompt, out, size, refs):
    url = env('ROUTER_URL', 'http://localhost:20128/v1').rstrip('/') + '/images/generations'
    body = dict(model=env('IMAGE_MODEL', DEFAULT_MODEL), prompt=prompt, size=size, quality='high')
    if refs:
        body['images'] = [base64.b64encode(open(r, 'rb').read()).decode() for r in refs]
    req = urllib.request.Request(url, json.dumps(body).encode(),
                                 {'content-type': 'application/json', 'authorization': 'Bearer ' + _key()})
    d = json.load(urllib.request.urlopen(req, timeout=900))
    item = d['data'][0]
    if item.get('b64_json'):
        data = base64.b64decode(item['b64_json'])
    else:
        data = urllib.request.urlopen(item['url'], timeout=300).read()
    open(out, 'wb').write(data)


def _codex_images():
    g = os.path.expanduser('~/.codex/generated_images')
    out = set()
    for root, _, files in os.walk(g):
        out.update(os.path.join(root, f) for f in files if f.lower().endswith('.png'))
    return out


def via_codex(prompt, out, size, refs):
    if not shutil.which('codex'):
        raise RuntimeError('không có 9router và cũng không có Codex CLI')
    work = tempfile.mkdtemp(prefix='forge-codex-', dir=os.path.dirname(os.path.abspath(out)))
    target = os.path.join(work, 'out.png')
    ask = (f'Use your built-in image generation tool to create exactly one image, {size} pixels, high quality. '
           + ('The attached image is image1, the style reference. ' if refs else '')
           + f'Then copy the generated PNG to {target}. Do nothing else.\n\nIMAGE PROMPT:\n{prompt}')
    cmd = ['codex', 'exec', '--skip-git-repo-check', '--sandbox', 'workspace-write', '-C', work]
    for r in refs[:1]:
        cmd += ['-i', os.path.abspath(r)]
    before = _codex_images()
    subprocess.run(cmd + ['--', ask], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1500)
    if not os.path.exists(target):
        new = sorted(_codex_images() - before, key=os.path.getmtime)
        if not new:
            shutil.rmtree(work, ignore_errors=True)
            raise RuntimeError('Codex không trả về ảnh')
        target = new[-1]
    shutil.copy(target, out)
    shutil.rmtree(work, ignore_errors=True)


def generate(prompt, out, size='1536x1024', refs=(), retries=2):
    """Trả về tên backend đã dùng. Ném lỗi nếu mọi cách đều hỏng."""
    mode = env('IMAGE_BACKEND', 'auto')
    order = {'router': ['router'], 'codex': ['codex']}.get(mode, ['router', 'codex'])
    if mode == 'auto' and not router_ok():
        order = ['codex']
    err = None
    for be in order:
        for a in range(retries):
            try:
                (via_router if be == 'router' else via_codex)(prompt, out, size, list(refs))
                return be
            except urllib.error.HTTPError as e:
                err = f'{be} HTTP {e.code} {e.read()[:200]!r}'
            except Exception as e:
                err = f'{be} {e}'
            time.sleep(6)
    raise RuntimeError(err)


def style_prompt(extra):
    style = open(os.path.join(ROOT, 'style', 'style.txt')).read().strip()
    return style + '\n\n' + extra.strip()


def style_ref():
    p = os.path.join(ROOT, 'style', 'character.png')
    return [p] if os.path.exists(p) else []
