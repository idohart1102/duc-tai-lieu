import json, os, re, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ENV = None


def env(name, default=''):
    """Đọc biến môi trường, ưu tiên môi trường thật rồi tới file .env ở gốc repo."""
    global _ENV
    if name in os.environ:
        return os.environ[name]
    if _ENV is None:
        _ENV = {}
        p = os.path.join(ROOT, '.env')
        if os.path.exists(p):
            for line in open(p):
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    k, v = line.split('=', 1)
                    _ENV[k.strip()] = v.strip().strip('"\'')
    return _ENV.get(name, default)


def slugify(s):
    s = unicodedata.normalize('NFD', s.lower()).replace('đ', 'd')
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')[:60] or 'artifact'


def work_dir(slug):
    """Thư mục làm việc của một artifact. Mặc định work/<slug>, có thể là đường dẫn có sẵn."""
    if os.path.isdir(slug) and os.path.exists(os.path.join(slug, 'project.json')):
        return os.path.abspath(slug)
    return os.path.join(env('FORGE_WORK', os.path.join(ROOT, 'work')), slug)


def load(slug):
    d = work_dir(slug)
    p = os.path.join(d, 'project.json')
    if not os.path.exists(p):
        raise SystemExit(f'Chưa có project: {p}. Chạy: python3 forge.py new {slug} --title "..."')
    return d, json.load(open(p))


def save(d, proj):
    json.dump(proj, open(os.path.join(d, 'project.json'), 'w'), ensure_ascii=False, indent=2)


def hms(sec):
    sec = int(sec)
    h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
    return f'{h}:{m:02d}:{s:02d}' if h else f'{m}:{s:02d}'
