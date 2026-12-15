"""Dựng trang: content/*.md + img/ + project.json → dist/<slug>/index.html (+ img/*.webp).

Định dạng nội dung: xem docs/content-format.md.
"""
import base64, html, json, os, re, shutil, subprocess

from .palette import css_vars
from .util import ROOT

T = os.path.join(ROOT, 'templates')


def esc(s):
    return html.escape(s, quote=False)


class Page:
    def __init__(self, d, proj):
        self.d, self.p = d, proj
        self.src = proj.get('sources', {})
        self.figs = []

    # ---- trích dẫn ----
    def cite_one(self, c):
        m = re.match(r'\s*(S\d+)(?:\s+(.+))?$', c.strip())
        if not m or m[1] not in self.src:
            return esc(c.strip())
        s = self.src[m[1]]
        lab = s.get('label') or m[1]
        loc = (m[2] or '').strip()
        text = esc(f'{lab} {loc}'.strip())
        t = re.match(r'^(?:(\d+):)?(\d+):(\d\d)$', loc)
        if s.get('type') == 'youtube' and t:
            sec = int(t[1] or 0) * 3600 + int(t[2]) * 60 + int(t[3])
            return f'<a class="ts" href="https://www.youtube.com/watch?v={s["id"]}&t={sec}s" target="_blank" rel="noopener">{text}</a>'
        if s.get('url'):
            return f'<a class="ts" href="{html.escape(s["url"])}" target="_blank" rel="noopener">{text}</a>'
        return f'<span class="ts">{text}</span>'

    def inline(self, s):
        out, pos = [], 0
        for m in re.finditer(r'\[(S\d+[^\]]*)\]', s):
            out.append(fmt(s[pos:m.start()]))
            out.append('<span class="cite">' + ' · '.join(self.cite_one(x) for x in re.split(r';\s*', m[1])) + '</span>')
            pos = m.end()
        out.append(fmt(s[pos:]))
        return ''.join(out)

    # ---- hình ----
    def fig(self, i, cap):
        i = i.strip()
        found = next((f for f in (os.path.join(self.d, 'img', i + e) for e in ('.webp', '.png', '.jpg', '.jpeg')) if os.path.exists(f)), None)
        if not found:
            return f'<p class="hint">[thiếu hình {esc(i)}]</p>'
        self.figs.append((i, found))
        alt = re.sub(r'\*|\[S\d+[^\]]*\]', '', cap).strip()
        return (f'<figure class="sheet"><div class="pics"><img src="img/{esc(i)}.webp" alt="{html.escape(alt)}" '
                f'loading="lazy"></div><figcaption>{self.inline(cap)}</figcaption></figure>')

    # ---- thân bài markdown rút gọn ----
    def body(self, lines, h2='h3', h3='h4'):
        h, lst, para, table = [], None, [], []

        def flush():
            nonlocal lst, para, table
            if para:
                h.append('<p>' + self.inline(' '.join(para)) + '</p>')
                para = []
            if lst is not None:
                h.append(f'<{lst[0]}>' + ''.join(f'<li>{self.inline(x)}</li>' for x in lst[1]) + f'</{lst[0]}>')
                lst = None
            if table:
                rows = [[c.strip() for c in r.strip().strip('|').split('|')] for r in table if not re.match(r'^\s*\|?\s*:?-{3,}', r)]
                if rows:
                    th = ''.join(f'<th>{self.inline(c)}</th>' for c in rows[0])
                    tb = ''.join('<tr>' + ''.join(f'<td>{self.inline(c)}</td>' for c in r) + '</tr>' for r in rows[1:])
                    h.append(f'<div class="tw"><table><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>')
                table = []

        for raw in lines:
            l = raw.rstrip()
            if not l.strip():
                flush(); continue
            if l.lstrip().startswith('|'):
                if para or lst is not None:
                    flush()
                table.append(l); continue
            if table:
                flush()
            if l.startswith('## '):
                flush(); h.append(f'<{h2}>{self.inline(l[3:])}</{h2}>'); continue
            if l.startswith('### '):
                flush(); h.append(f'<{h3}>{self.inline(l[4:])}</{h3}>'); continue
            if l.startswith('@fig:'):
                flush(); i, _, c = l[5:].partition('|'); h.append(self.fig(i, c.strip())); continue
            if l.startswith('@big:'):
                flush(); h.append(f'<p class="big">{self.inline(l[5:].strip())}</p>'); continue
            if l.startswith('@'):
                flush(); continue
            m = re.match(r'^\s*(?:[-*]|(\d+)[.)])\s+(.*)', l)
            if m:
                if para:
                    h.append('<p>' + self.inline(' '.join(para)) + '</p>'); para = []
                kind = 'ol' if m[1] else 'ul'
                if lst is None or lst[0] != kind:
                    if lst is not None:
                        h.append(f'<{lst[0]}>' + ''.join(f'<li>{self.inline(x)}</li>' for x in lst[1]) + f'</{lst[0]}>')
                    lst = (kind, [])
                lst[1].append(m[2]); continue
            if l.startswith('>'):
                flush(); h.append(f'<blockquote>{self.inline(l.lstrip("> "))}</blockquote>'); continue
            if lst is not None and raw.startswith('  '):
                lst[1][-1] += ' ' + l.strip(); continue
            if lst is not None:
                flush()
            para.append(l.strip())
        flush()
        return '\n'.join(h)


def fmt(s):
    s = esc(s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    s = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?!\w)', r'<i>\1</i>', s)
    s = re.sub(r'`(.+?)`', r'<code>\1</code>', s)
    s = re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+)\)', r'<a href="\2" target="_blank" rel="noopener">\1</a>', s)
    return s


def tags(lines, tag):
    return [l[len(tag):].strip() for l in lines if l.startswith(tag)]


def pairs(text, tag):
    out = []
    for l in text.split('\n'):
        if l.startswith(tag):
            a, _, b = l[len(tag):].partition('||')
            out.append((a.strip(), b.strip()))
    return out


def parse_part(path):
    txt = open(path).read()
    chaps, extra = [], {}
    for b in re.split(r'^# ', txt, flags=re.M)[1:]:
        head, _, rest = b.partition('\n')
        if head.upper().startswith('CHƯƠNG:'):
            L = rest.split('\n')
            chaps.append(dict(t=head.split(':', 1)[1].strip(), one=' '.join(tags(L, '@one:')), qk=tags(L, '@quick:'), L=L))
        else:
            extra[head.strip().upper()] = rest
    return chaps, extra


def to_webp(src, dst):
    if src.endswith('.webp'):
        shutil.copy(src, dst); return
    try:
        from PIL import Image
        im = Image.open(src).convert('RGB')
        if im.width > 1600:
            im = im.resize((1600, round(im.height * 1600 / im.width)))
        im.save(dst, 'WEBP', quality=84); return
    except ImportError:
        pass
    if shutil.which('cwebp'):
        subprocess.run(['cwebp', '-quiet', '-q', '84', '-resize', '1600', '0', src, '-o', dst], check=True); return
    shutil.copy(src, dst)


def build(d, proj, single=False):
    pg = Page(d, proj)
    parts = proj.get('parts') or [dict(key='a', name='', file='content/main.md')]
    multi = len(parts) > 1
    views, nav, prac, quiz, terms = [], [], [], [], []

    # Tổng quan
    ov_path = os.path.join(d, 'content', 'overview.md')
    parsed = [(p, *parse_part(os.path.join(d, p['file']))) for p in parts]
    if os.path.exists(ov_path):
        L = open(ov_path).read().split('\n')
        h1 = next((l[2:].strip() for l in L if l.startswith('# ')), proj['title'])
        body = [l for l in L if not l.startswith('# ')]
        eyebrow = ' '.join(tags(L, '@eyebrow:'))
        qk = ''.join(f'<li>{pg.inline(x)}</li>' for x in tags(L, '@quick:'))
        cards = ''
        if multi:
            cards = '<h2>Các phần của trang</h2><div class="grid2">' + ''.join(
                f'<a href="#{p["key"]}1"><b>{esc(p["key"].upper())} · {esc(p["name"])}</b><span>{len(ch)} chương: '
                + esc('; '.join(c['t'] for c in ch)) + '</span></a>' for p, ch, _ in parsed) + '</div>'
        h = (f'<p class="ey">{pg.inline(eyebrow)}</p><h1>{pg.inline(h1)}</h1><p class="one">{pg.inline(" ".join(tags(L, "@one:")))}</p>'
             + (f'<section class="quick"><h2>Nắm nhanh</h2><ul>{qk}</ul></section>' if qk else '')
             + pg.body(body, 'h2', 'h3') + cards)
        views.append(('tong-quan', 'Tổng quan', h))
        nav.append(('tong-quan', '', 'Tổng quan', None))

    countable = []
    for p, chaps, ex in parsed:
        key, pname = p['key'], p.get('name', '')
        if multi:
            nav.append((None, '', pname, 'hd'))
        for k, c in enumerate(chaps, 1):
            vid = f'{key}{k}'
            lab = f'{key.upper()}{k}' if multi else str(k)
            ey = f'Phần {key.upper()} · {esc(pname)} · Chương {k}' if multi else f'Chương {k}'
            q = ''.join(f'<li>{pg.inline(x)}</li>' for x in c['qk'])
            h = (f'<p class="ey">{ey}</p><h1>{pg.inline(c["t"])}</h1><p class="one">{pg.inline(c["one"])}</p>'
                 + (f'<section class="quick"><h2>Nắm nhanh</h2><ul>{q}</ul></section><h2 class="full">Bài đầy đủ</h2>' if q else '')
                 + pg.body(c['L'])
                 + f'<div class="end"><button class="done" data-done="{vid}">Đánh dấu đã học</button></div>')
            views.append((vid, c['t'], h))
            nav.append((vid, lab, c['t'], None))
            countable.append(vid)
        for kk, v in ex.items():
            if 'THỰC HÀNH' in kk:
                prac.append((pname, [l[2:].strip() for l in v.split('\n') if l.startswith('- ')]))
            if 'TỰ KIỂM TRA' in kk:
                quiz.append((pname, pairs(v, '@q:')))
            if 'THUẬT NGỮ' in kk:
                terms += [(a, b, pname) for a, b in pairs(v, '@t:')]

    if prac or quiz or terms:
        nav.append((None, '', 'Ôn và tra cứu', 'hd'))
    if prac or quiz:
        h = '<p class="ey">Ôn tập</p><h1>Thực hành và tự kiểm tra</h1>'
        for pname, L in prac:
            h += f'<h2>Thực hành{": " + esc(pname) if multi else ""}</h2><ul>' + ''.join(f'<li>{pg.inline(x)}</li>' for x in L) + '</ul>'
        for pname, L in quiz:
            h += (f'<h2>Tự kiểm tra{": " + esc(pname) if multi else ""}</h2>' + ''.join(
                f'<details class="aq"><summary><span class="num">{i}</span><span>{pg.inline(a)}</span></summary><p>{pg.inline(b)}</p></details>'
                for i, (a, b) in enumerate(L, 1)))
        views.append(('on-tap', 'Thực hành và tự kiểm tra', h))
        nav.append(('on-tap', '', 'Thực hành, tự kiểm tra', None))
    if terms:
        terms.sort(key=lambda x: x[0].lower())
        h = ('<p class="ey">Tra cứu</p><h1>Thuật ngữ</h1><input id="q" type="search" placeholder="Gõ để lọc thuật ngữ" aria-label="Lọc thuật ngữ">'
             '<p id="qe" class="hint" hidden>Không có thuật ngữ khớp.</p><div class="gx"><dl id="gl">'
             + ''.join(f'<div data-t="{html.escape(a)} {html.escape(b)}"><dt>{fmt(a)}'
                       + (f' <span class="hint">· {esc(p)}</span>' if multi else '') + f'</dt><dd>{pg.inline(b)}</dd></div>' for a, b, p in terms)
             + '</dl></div>')
        views.append(('thuat-ngu', 'Thuật ngữ', h))
        nav.append(('thuat-ngu', '', 'Thuật ngữ', None))

    pal = proj.get('palette')
    css = open(os.path.join(T, 'base.css')).read()
    if pal:
        lv, dv = css_vars(pal)
        css = css.replace('/*LIGHT*/', lv + ';').replace('/*DARK*/', dv + ';')
    first = views[0][0]
    side = ''.join(f'<div class="hd">{esc(t)}</div>' if k == 'hd' else
                   f'<a href="#{v}" data-s="{v}"><span class="num">{esc(n)}</span><span>{pg.inline(t)}</span></a>' for v, n, t, k in nav)
    opts, open_grp = '', False
    for v, n, t, k in nav:
        if k == 'hd':
            opts += ('</optgroup>' if open_grp else '') + f'<optgroup label="{html.escape(t)}">'; open_grp = True
        else:
            opts += f'<option value="{v}">{esc((n + " ") if n else "")}{esc(re.sub(r"\[.*?\]", "", t))}</option>'
    opts += '</optgroup>' if open_grp else ''
    js = open(os.path.join(T, 'app.js')).read().replace('__N__', str(len(countable))).replace('__KEY__', 'forge:' + proj['slug'])
    title = proj['title']
    desc = proj.get('description', '')
    out = f'''<!DOCTYPE html><html lang="{proj.get("lang", "vi")}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title>{f'<meta name="claude:search" content="{html.escape(desc)}">' if desc else ''}
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:ital,wght@0,400;0,500;0,600;0,700;1,400&family=Phudu:wght@600;700&display=swap">
<style>{css}</style></head><body>
<div class="app"><aside class="side"><a class="brand" href="#{first}">{esc(proj.get("brand") or title)}</a><p class="pg" id="pg"></p><nav class="sl" aria-label="Mục lục">{side}</nav></aside>
<main><div class="bar"><select id="pick" aria-label="Chọn chương">{opts}</select></div>
{"".join(f'<section class="view" id="{v}">{h}</section>' for v, t, h in views)}
</main></div><script>{js}</script></body></html>'''

    dist = os.path.join(ROOT, 'dist', proj['slug'])
    if os.path.isdir(dist):
        shutil.rmtree(dist)
    os.makedirs(os.path.join(dist, 'img'))
    for i, f in pg.figs:
        to_webp(f, os.path.join(dist, 'img', i + '.webp'))
    open(os.path.join(dist, 'index.html'), 'w').write(out)
    res = dict(dir=dist, views=len(views), figs=len(pg.figs), missing=re.findall(r'\[thiếu hình ([^\]]+)\]', out), bytes=len(out))
    if single:
        def emb(m):
            p = os.path.join(dist, 'img', m[1])
            return 'src="data:image/webp;base64,' + base64.b64encode(open(p, 'rb').read()).decode() + '"' if os.path.exists(p) else m[0]
        one = re.sub(r'src="img/([^"]+)"', emb, out)
        sp = os.path.join(ROOT, 'dist', proj['slug'] + '.html')
        open(sp, 'w').write(one)
        res['single'] = sp
    return res
