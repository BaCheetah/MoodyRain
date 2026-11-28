"""MoodyRain streak texture generator.

Builds the two textures the KCD2 renderer binds for its SceneRain pass:
  rainfall_diff.dds  256x256, BC1 sRGB, 7 mips   (streak opacity)
  rainfall_ddn.dds   256x256, BC5 SNORM, 7 mips  (refraction normals)

Streaks are placed with a minimum sideways gap (so tiled copies never merge into thick lines), in three classes
(faint mist, soft mid streaks, few wide translucent near drops), plus a fine vertical haze.
The vanilla files are only used as a container template (DDS/CryEngine header + trailer, byte sizes).
"""
import numpy as np

from . import bc

R = 256          # texture size
SS = 4           # supersampling
N = R * SS
HDR = bc.HDR     # DDS + DX10 header (148 bytes)

# (count, width px@256, length px@256, brightness, normal weight)
CLASSES = [
    (160, (0.35, 0.6), (6, 22), (0.05, 0.16), 0.0),   # mist: tiny, very faint -> reads as haze
    (30, (0.7, 1.2), (18, 48), (0.14, 0.32), 0.4),    # mid: softer
    (7, (1.3, 2.4), (35, 75), (0.30, 0.55), 1.0),     # near: wide, blurry, translucent
]
DENSITY = 1.6    # overall average opacity relative to vanilla


def srgb_to_lin(v):
    v = v / 255.0
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(l):
    l = np.clip(l, 0, 1)
    return 255 * np.where(l <= 0.0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - 0.055)


def _tile_noise(rng, n, scale_px):
    w = rng.standard_normal((n, n))
    f = np.fft.fftfreq(n)
    fx, fy = np.meshgrid(f, f)
    r = np.real(np.fft.ifft2(np.fft.fft2(w) * np.exp(-(fx ** 2 + fy ** 2) * scale_px ** 2 * 20)))
    r -= r.min(); r /= r.max()
    return r


def _render(seed=11, gap=1.0):
    rng = np.random.default_rng(seed)
    tilt = (_tile_noise(rng, N, 70 * SS) - 0.5) * 2 * 1.8        # regional tilt +-1.8 deg (gentle gusts)
    col = np.zeros((N, N))
    hgt = np.zeros((N, N))
    placed = []

    def free(cx, cy, width, length):
        """No other streak may run alongside closer than a few streak widths (toroidal)."""
        for px, py, pw, pl in placed:
            dx = abs(cx - px); dx = min(dx, N - dx)
            dy = abs(cy - py); dy = min(dy, N - dy)
            if dx < gap * (2.5 * (width + pw) + 3 * SS) and dy < (length + pl) / 2 + 4 * SS:
                return False
        return True

    for cnt, wr, lr, br, nw in reversed(CLASSES):   # big streaks first, small ones fill the gaps
        for _ in range(cnt):
            for _try in range(400):
                cx, cy = rng.uniform(0, N, 2)
                width = rng.uniform(*wr) * SS
                length = rng.uniform(*lr) * SS
                if free(cx, cy, width, length):
                    break
            else:
                continue
            placed.append((cx, cy, width, length))
            bright = rng.uniform(*br)
            ang = np.deg2rad(tilt[int(cy) % N, int(cx) % N] + rng.normal(0, 0.5))
            dx, dy = np.sin(ang), np.cos(ang)
            hx = abs(dx) * length / 2 + width * 3 + 2
            hy = abs(dy) * length / 2 + width * 3 + 2
            xs = np.arange(int(cx - hx), int(cx + hx) + 1)
            ys = np.arange(int(cy - hy), int(cy + hy) + 1)
            X, Y = np.meshgrid(xs + 0.5 - cx, ys + 0.5 - cy)
            t = (X * dx + Y * dy) / (length / 2)
            across = X * dy - Y * dx
            # brightness wobbles a little along the streak, soft ends
            lp = np.clip(1 - t ** 2, 0, 1) ** 0.5 * (0.85 + 0.15 * np.sin(t * rng.uniform(3, 9) + rng.uniform(0, 6)))
            cp = np.exp(-(across / (width * 0.5)) ** 2)
            iy, ix = np.ix_(ys % N, xs % N)
            col[iy, ix] += bright * lp * cp
            if nw:
                hgt[iy, ix] = np.maximum(hgt[iy, ix], nw * lp * cp)

    col = 1 - np.exp(-col)
    w = rng.standard_normal((N, N)); f = np.fft.fftfreq(N); fx, fy = np.meshgrid(f, f)
    mist = np.real(np.fft.ifft2(np.fft.fft2(w) * np.exp(-(fx * 9 * SS) ** 2 - (fy * 70 * SS) ** 2)))
    col += np.clip(mist / mist.std() - 0.5, 0, None) * 0.012
    lin = col.reshape(R, SS, R, SS).mean((1, 3))
    hgt = hgt.reshape(R, SS, R, SS).mean((1, 3))
    return lin, hgt, len(placed)


def _container(template, mips, avg=None):
    hdr = bytearray(template[:HDR])
    if avg is not None:
        hdr[0x28:0x2C] = np.float32(avg).tobytes()   # CryEngine header: average linear value
    assert template[-8:] == b'CExtCEnd', 'unexpected vanilla texture layout'
    data = b''.join(mips)
    assert HDR + len(data) + 8 == len(template), 'unexpected vanilla texture size'
    return bytes(hdr) + data + template[-8:]


def build(vanilla_diff, vanilla_ddn, seed=11, gain=1.0):
    """Return (rainfall_diff.dds bytes, rainfall_ddn.dds bytes, preview uint8 image)."""
    lin, hgt, placed = _render(seed)
    van_lin = srgb_to_lin(bc.bc1_decode(vanilla_diff[HDR:HDR + 32768], R)[..., 0]).mean()
    lin = np.clip(lin * gain * DENSITY * van_lin / lin.mean(), 0, 1)

    mips, cur = [], lin
    for lvl in range(7):
        mips.append(bc.bc1_encode_gray(np.clip(np.round(lin_to_srgb(cur)), 0, 255).astype(np.uint8)))
        if lvl < 6:
            s = cur.shape[0] // 2
            cur = cur.reshape(s, 2, s, 2).mean((1, 3))
    diff = _container(vanilla_diff, mips, avg=lin.mean())

    # normal map, same streak layout; G = across-streak slope (as vanilla), R = along
    gx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 0.5
    gy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * 0.5
    sc = 0.85 / max(np.percentile(np.abs(gx[np.abs(gx) > 1e-4]), 99), 1e-6)
    g = np.clip(gx * sc, -0.9, 0.9)
    r = np.clip(gy * sc, -0.2, 0.2)
    nm = []
    for lvl in range(7):
        nm.append(bc.bc5s_encode(r, g))
        if lvl < 6:
            s = r.shape[0] // 2
            r = r.reshape(s, 2, s, 2).mean((1, 3)); g = g.reshape(s, 2, s, 2).mean((1, 3))
    ddn = _container(vanilla_ddn, nm)
    return diff, ddn, lin_to_srgb(lin).astype(np.uint8)
