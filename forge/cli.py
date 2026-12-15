import argparse, datetime, json, os, re, sys
from concurrent.futures import ThreadPoolExecutor

from . import imagegen, palette
from .build import build
from .ingest import ingest
from .util import ROOT, load, save, slugify, work_dir

BANNED = [  # quy tắc nội dung mặc định, xem docs/writing-rules.md
    (r'(?i)giảng viên', 'dùng "chuyên gia" thay cho "giảng viên"'),
    (r'(?i)cần kiểm chứng', 'không đưa mục "cần kiểm chứng" lên trang'),
    (r'(?i)lưu ý khi học', 'không có mục "Lưu ý khi học"'),
    (r'(?i)bản này (được )?(làm|xây dựng)|trang này được (làm|xây dựng)|cách làm trang', 'không nói về quy trình làm trang'),
    (r'(?i)\(?đã sửa\)?|đính chính', 'sửa thẳng, không ghi chú "đã sửa"'),
    (r'(?i)phụ đề tự động|nghe chưa rõ', 'không nhắc tới chất lượng phụ đề'),
]


def registry_path():
    return os.path.join(os.path.dirname(work_dir('x')), 'registry.json')


def registry():
    p = registry_path()
    return json.load(open(p)) if os.path.exists(p) else []


def cmd_new(a):
    slug = a.slug or slugify(a.title)
    d = work_dir(slug)
    if os.path.exists(os.path.join(d, 'project.json')):
        raise SystemExit(f'Đã có: {d}')
    for sub in ('sources', 'content', 'img'):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    proj = dict(slug=slug, title=a.title, brand=a.brand or '', lang='vi', description='',
                created=datetime.date.today().isoformat(), sources={},
                parts=[dict(key='a', name='', file='content/main.md')], palette=None, artifact=None)
    save(d, proj)
    open(os.path.join(d, 'figures.md'), 'w').write('# Hình minh hoạ\n\n<!-- Mỗi hình một mục ## <id>. Xem docs/figures.md -->\n')
    print(d)


def cmd_ingest(a):
    d, proj = load(a.slug)
    for s in a.sources:
        ids = ingest(d, proj, s, a.langs)
        for i in ids:
            print(i, proj['sources'][i]['type'], proj['sources'][i]['title'])


def set_palette(d, proj, src='auto'):
    if src == 'auto':
        used = [r.get('palette') for r in registry()]
        src = min(palette.PRESETS, key=lambda k: (used.count(k), list(palette.PRESETS).index(k)))
    proj['palette'] = palette.build(src)
    save(d, proj)
    return proj['palette']


def cmd_palette(a):
    if a.list:
        for k, v in palette.PRESETS.items():
            print(f'{k:11s} {v}')
        return
    d, proj = load(a.slug)
    p = set_palette(d, proj, a.source)
    print('Nguồn:', p['source'])
    for mode in ('light', 'dark'):
        print(mode, ' '.join(f'{k}={v}' for k, v in p[mode].items()))
    bad = [r for r in palette.report(p) if r[3] != 'ok']
    for r in palette.report(p):
        print('  ', *r)
    if bad:
        print('Cảnh báo: có cặp màu tương phản thấp, nên chọn bảng khác.')


def parse_figures(d):
    p = os.path.join(d, 'figures.md')
    if not os.path.exists(p):
        return {}
    figs = {}
    for b in re.split(r'^## ', open(p).read(), flags=re.M)[1:]:
        head, _, rest = b.partition('\n')
        fid = head.strip()
        meta, lines = {}, []
        for l in rest.split('\n'):
            m = re.match(r'^(size|ref|edit):\s*(.+)$', l.strip())
            if m and not lines:
                meta[m[1]] = m[2].strip()
            elif not l.strip().startswith('<!--'):
                lines.append(l)
        figs[fid] = dict(prompt='\n'.join(lines).strip(), **meta)
    return figs


def img_file(d, fid):
    for e in ('.png', '.webp', '.jpg'):
        if os.path.exists(os.path.join(d, 'img', fid + e)):
            return os.path.join(d, 'img', fid + e)
    raise SystemExit(f'chưa có ảnh {fid}')


def cmd_images(a):
    d, proj = load(a.slug)
    figs = parse_figures(d)
    want = a.ids or list(figs)
    jobs = []
    for fid in want:
        if fid not in figs:
            print(fid, 'không có trong figures.md'); continue
        out = os.path.join(d, 'img', fid + '.png')
        if not a.force and any(os.path.exists(os.path.join(d, 'img', fid + e)) for e in ('.png', '.webp', '.jpg')):
            continue
        jobs.append((fid, out))
    if not jobs:
        print('Không có hình nào cần tạo.'); return

    def go(job):
        fid, out = job
        f = figs[fid]
        refs = imagegen.style_ref()
        if f.get('edit'):
            refs = [img_file(d, f['edit'])] + refs
            prompt = 'Edit image1, keep everything else identical. image2 is the style reference.\n' + f['prompt']
        else:
            prompt = imagegen.style_prompt(f['prompt'])
        for r in (f.get('ref') or '').split(','):
            if r.strip():
                refs.append(img_file(d, r.strip()))
        try:
            be = imagegen.generate(prompt, out + '.tmp.png', f.get('size', '1536x1024'), refs)
            os.replace(out + '.tmp.png', out)
            return f'{fid} ok ({be})'
        except Exception as e:
            return f'{fid} LỖI {e}'

    with ThreadPoolExecutor(a.jobs) as ex:
        for r in ex.map(go, jobs):
            print(r, flush=True)


def cmd_check(a):
    d, proj = load(a.slug)
    probs = []
    files = [os.path.join(d, p['file']) for p in proj['parts']] + [os.path.join(d, 'content', 'overview.md')]
    used = set()
    for f in files:
        if not os.path.exists(f):
            probs.append(f'thiếu file {os.path.relpath(f, d)}'); continue
        for n, l in enumerate(open(f), 1):
            for pat, why in BANNED:
                if re.search(pat, l):
                    probs.append(f'{os.path.relpath(f, d)}:{n} {why}: {l.strip()[:90]}')
            for m in re.finditer(r'\[(S\d+)', l):
                if m[1] not in proj['sources']:
                    probs.append(f'{os.path.relpath(f, d)}:{n} nguồn {m[1]} chưa có trong project.json')
            m = re.match(r'@fig:\s*([^|]+)', l)
            if m:
                fid = m[1].strip(); used.add(fid)
                if not any(os.path.exists(os.path.join(d, 'img', fid + e)) for e in ('.png', '.webp', '.jpg')):
                    probs.append(f'{os.path.relpath(f, d)}:{n} chưa có ảnh {fid} (chạy: forge.py images {proj["slug"]})')
    figs = parse_figures(d)
    for fid in used - set(figs):
        if not os.path.exists(os.path.join(d, 'img', fid + '.png')):
            probs.append(f'hình {fid} được dùng nhưng chưa có prompt trong figures.md')
    if proj.get('palette'):
        probs += [f'màu {r[0]} {r[1]} = {r[2]} {r[3]}' for r in palette.report(proj['palette']) if r[3] != 'ok']
    print('\n'.join(probs) if probs else 'Không thấy lỗi.')
    return 1 if probs else 0


def cmd_build(a):
    d, proj = load(a.slug)
    if not proj.get('palette'):
        print('Bảng màu tự chọn:', set_palette(d, proj)['source'])
    r = build(d, proj, single=a.single)
    print(json.dumps(r, ensure_ascii=False, indent=1))


def cmd_done(a):
    d, proj = load(a.slug)
    proj['artifact'] = a.url
    save(d, proj)
    reg = [r for r in registry() if r['slug'] != proj['slug']]
    reg.append(dict(slug=proj['slug'], title=proj['title'], url=a.url, date=datetime.date.today().isoformat(),
                    palette=(proj.get('palette') or {}).get('source'),
                    sources=[s.get('url') or s.get('path') for s in proj['sources'].values()]))
    os.makedirs(os.path.dirname(registry_path()), exist_ok=True)
    json.dump(reg, open(registry_path(), 'w'), ensure_ascii=False, indent=1)
    print('Đã ghi vào', registry_path())


def cmd_list(a):
    for r in registry():
        print(r['date'], r['slug'], r.get('url') or '-')


def main(argv=None):
    ap = argparse.ArgumentParser(prog='forge', description='Đúc artifact học tập có hình người que từ mọi nguồn.')
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('new', help='tạo project mới'); p.add_argument('slug', nargs='?'); p.add_argument('--title', required=True); p.add_argument('--brand'); p.set_defaults(f=cmd_new)
    p = sp.add_parser('ingest', help='thu nguồn: link YouTube/playlist, web, PDF, EPUB, DOCX, PPTX, ảnh, âm thanh, SRT/VTT, thư mục')
    p.add_argument('slug'); p.add_argument('sources', nargs='+'); p.add_argument('--langs', help='ưu tiên phụ đề, mặc định vi,vi-orig,en,en-orig'); p.set_defaults(f=cmd_ingest)
    p = sp.add_parser('palette', help='đổi bảng màu: tên bảng có sẵn hoặc auto (build tự chọn nếu chưa có)')
    p.add_argument('slug', nargs='?'); p.add_argument('source', nargs='?', default='auto'); p.add_argument('--list', action='store_true'); p.set_defaults(f=cmd_palette)
    p = sp.add_parser('images', help='tạo hình còn thiếu trong figures.md bằng gpt-image')
    p.add_argument('slug'); p.add_argument('ids', nargs='*'); p.add_argument('--force', action='store_true'); p.add_argument('-j', '--jobs', type=int, default=3); p.set_defaults(f=cmd_images)
    p = sp.add_parser('check', help='soát lỗi nội dung, hình, màu'); p.add_argument('slug'); p.set_defaults(f=cmd_check)
    p = sp.add_parser('build', help='dựng dist/<slug>/index.html'); p.add_argument('slug'); p.add_argument('--single', action='store_true', help='thêm bản một file, ảnh nhúng sẵn'); p.set_defaults(f=cmd_build)
    p = sp.add_parser('done', help='ghi link artifact đã đăng vào sổ'); p.add_argument('slug'); p.add_argument('url'); p.set_defaults(f=cmd_done)
    p = sp.add_parser('list', help='liệt kê artifact đã làm'); p.set_defaults(f=cmd_list)
    a = ap.parse_args(argv)
    sys.exit(a.f(a) or 0)
