"""Bảng màu: nhận link coolors.co (hoặc danh sách mã hex), tự gán vai trò màu và kiểm tra độ tương phản WCAG.

Vai trò:
  bg     nền trang          paper  nền thẻ, khung ảnh
  fg     chữ chính          mut    chữ phụ
  acc    điểm nhấn, link    accbg  nền khung "Nắm nhanh", mục đang chọn
  hd     tên nhóm mục lục   line   đường kẻ
Mỗi vai trò có thêm bản tối (dark).
"""
import colorsys, re

# Bảng có sẵn, mỗi bảng là một link coolors để mở xem và chỉnh.
PRESETS = {
    'dao-ngoc':   'https://coolors.co/fdf0ea-046e75-dcefeb-b9603f-14292b',  # hồng đào, xanh ngọc
    'xam-xanh':   'https://coolors.co/eef2f6-a8327f-2256b0-1d2430-ffffff',  # xám xanh, tím hồng
    'kem-la':     'https://coolors.co/f7f3e8-2f6b3f-e9b44c-9b3d12-1f2a1f',  # kem, xanh lá, mù tạt
    'cat-bien':   'https://coolors.co/f4efe6-1d5c8c-f2a65a-c8553d-17263a',  # cát, xanh biển, cam
    'lavender':   'https://coolors.co/f3f0fa-5b3fa6-f0b8c8-2e7d6b-221c33',  # tím nhạt, tím đậm
    'chanh-than': 'https://coolors.co/f6f8ec-3d5a00-c6d86b-b8432f-1e2416',  # vàng chanh, xanh rêu
    'gach-kem':   'https://coolors.co/fbf3ec-a23e2a-e7c9a9-2a5d67-2b1d18',  # kem, đỏ gạch, xanh cổ vịt
}


def parse(src):
    """Link coolors (…/palette/aaa-bbb… hoặc …/aaa-bbb…), tên preset, hoặc chuỗi hex cách nhau bởi dấu - , hoặc khoảng trắng."""
    src = PRESETS.get(src, src)
    hexes = re.findall(r'(?<![0-9a-fA-F])([0-9a-fA-F]{6})(?![0-9a-fA-F])', src.split('?')[0])
    if len(hexes) < 2:
        raise SystemExit('Cần ít nhất 2 mã màu. Ví dụ: https://coolors.co/fdf0ea-046e75-dcefeb-b9603f-14292b')
    return ['#' + h.lower() for h in hexes]


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def hexs(c):
    return '#' + ''.join(f'{round(max(0, min(1, x)) * 255):02x}' for x in c)


def lum(h):
    def ch(v):
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mix(a, b, t):
    """t=0 → a, t=1 → b."""
    return hexs(tuple(x + (y - x) * t for x, y in zip(rgb(a), rgb(b))))


def sat(h):
    return colorsys.rgb_to_hls(*rgb(h))[2]


def push(c, against, target, toward):
    """Kéo c dần về phía `toward` cho tới khi tương phản với `against` đạt target."""
    t = 0.0
    out = c
    while contrast(out, against) < target and t < 1:
        t += 0.03
        out = mix(c, toward, t)
    return out


def roles(cols):
    cols = sorted(set(cols), key=lum)
    darkest, lightest = cols[0], cols[-1]
    bg = lightest
    while lum(bg) < 0.84:
        bg = mix(bg, '#ffffff', 0.15)
    mids = [c for c in cols if c not in (darkest, lightest)] or [darkest]
    accents = sorted(mids, key=lambda c: (sat(c) * (1 - abs(lum(c) - 0.25))), reverse=True)
    acc0 = accents[0]
    hd0 = next((c for c in accents[1:] if abs(colorsys.rgb_to_hls(*rgb(c))[0] - colorsys.rgb_to_hls(*rgb(acc0))[0]) > 0.08), acc0)
    fg = push(darkest, bg, 12, '#000000')
    acc = push(acc0, bg, 4.6, '#000000')
    acc = push(acc, '#ffffff', 4.6, '#000000')
    hd = push(hd0, bg, 4.6, '#000000')
    accbg = mix(acc0, '#ffffff', 0.86)
    k = 0.86
    while contrast(acc, accbg) < 4.6 and k < 0.98:
        k += 0.02
        accbg = mix(acc0, '#ffffff', k)
    mut = push(mix(fg, bg, 0.4), bg, 5.0, fg)
    line = mix(hd0, '#ffffff', 0.72)
    light = dict(bg=bg, paper='#ffffff', fg=fg, mut=mut, line=line, acc=acc, accbg=accbg, hd=hd)
    dbg = mix(acc0, '#000000', 0.74)
    dpaper = mix(acc0, '#000000', 0.66)
    dfg = mix(bg, '#ffffff', 0.6)
    dfg = push(dfg, dbg, 13, '#ffffff')
    dacc = push(mix(acc0, '#ffffff', 0.35), dbg, 6, '#ffffff')
    dhd = push(mix(hd0, '#ffffff', 0.3), dbg, 6, '#ffffff')
    dark = dict(bg=dbg, paper=dpaper, fg=dfg, mut=push(mix(dfg, dbg, 0.35), dbg, 6, dfg),
                line=mix(acc0, '#000000', 0.6), acc=dacc, accbg=mix(acc0, '#000000', 0.62), hd=dhd)
    return dict(light=light, dark=dark)


def report(p):
    out = []
    for mode in ('light', 'dark'):
        r = p[mode]
        for a, b, need in (('fg', 'bg', 7), ('mut', 'bg', 4.5), ('acc', 'bg', 4.5), ('acc', 'accbg', 4.5), ('hd', 'bg', 4.5), ('fg', 'paper', 7)):
            c = contrast(r[a], r[b])
            out.append((mode, f'{a}/{b}', round(c, 2), 'ok' if c >= need else f'THẤP (cần {need})'))
    return out


def build(src):
    cols = parse(src)
    p = roles(cols)
    p['source'] = src if src.startswith('http') else PRESETS.get(src, 'https://coolors.co/' + '-'.join(c[1:] for c in cols))
    return p


def css_vars(p):
    def v(r):
        return ';'.join(f'--{k}:{r[k]}' for k in ('bg', 'paper', 'fg', 'mut', 'line', 'acc', 'accbg', 'hd'))
    return v(p['light']), v(p['dark'])
