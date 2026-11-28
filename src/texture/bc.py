"""Minimal BC1 / BC4-style (BC5) codecs for grayscale-ish data, numpy vectorised."""
import numpy as np

HDR = 148  # DDS magic + header + DX10 header


def mip_sizes(w, n):
    return [max(1, w >> i) for i in range(n)]


# ---------------- BC1 ----------------
def _565_to_rgb(c):
    r = ((c >> 11) & 31) * 255 / 31
    g = ((c >> 5) & 63) * 255 / 63
    b = (c & 31) * 255 / 31
    return np.stack([r, g, b], -1)


def bc1_decode(buf, w):
    bw = w // 4
    a = np.frombuffer(buf, dtype=np.uint8).reshape(-1, 8)
    c0 = a[:, 0].astype(np.uint32) | (a[:, 1].astype(np.uint32) << 8)
    c1 = a[:, 2].astype(np.uint32) | (a[:, 3].astype(np.uint32) << 8)
    idx = a[:, 4].astype(np.uint32) | (a[:, 5].astype(np.uint32) << 8) | (a[:, 6].astype(np.uint32) << 16) | (a[:, 7].astype(np.uint32) << 24)
    p0, p1 = _565_to_rgb(c0), _565_to_rgb(c1)
    four = (c0 > c1)[:, None]
    p2 = np.where(four, (2 * p0 + p1) / 3, (p0 + p1) / 2)
    p3 = np.where(four, (p0 + 2 * p1) / 3, 0)
    pal = np.stack([p0, p1, p2, p3], 1)  # N,4,3
    sel = (idx[:, None] >> (2 * np.arange(16, dtype=np.uint32))) & 3  # N,16
    px = np.take_along_axis(pal, sel[:, :, None].astype(np.int64).repeat(3, 2), 1)  # N,16,3
    px = px.reshape(bw, bw, 4, 4, 3).transpose(0, 2, 1, 3, 4).reshape(w, w, 3)
    return px


def bc1_encode_gray(img):
    """img: HxW uint8 gray. Encode as gray BC1 (r=g=b) with 4-colour mode."""
    h, w = img.shape
    if w < 4:  # pad tiny mips
        img = np.tile(img, (4 // h, 4 // w)); h, w = img.shape
    blk = img.reshape(h // 4, 4, w // 4, 4).transpose(0, 2, 1, 3).reshape(-1, 16).astype(np.float64)
    lo, hi = blk.min(1), blk.max(1)
    # quantise endpoints to 5-6-5 gray (use 5-bit R/B, 6-bit G -> pick 5-bit grid for exact gray)
    q = lambda v: np.clip(np.round(v * 31 / 255), 0, 31).astype(np.uint32)
    hq, lq = q(hi), q(lo)
    same = hq == lq
    hq = np.where(same & (hq < 31), hq + 1, hq)
    lq = np.where(same & (hq == 31) & (lq == hq), lq - 1, lq)
    g6 = lambda v5: (v5 * 63 + 15) // 31
    col = lambda v5: (v5 << 11) | (g6(v5) << 5) | v5
    c0, c1 = col(hq), col(lq)  # c0 > c1 -> 4-colour
    e0 = (hq * 255 / 31)[:, None]
    e1 = (lq * 255 / 31)[:, None]
    pal = np.concatenate([e0, e1, (2 * e0 + e1) / 3, (e0 + 2 * e1) / 3], 1)  # N,4
    sel = np.abs(blk[:, :, None] - pal[:, None, :]).argmin(2).astype(np.uint32)
    idx = (sel << (2 * np.arange(16, dtype=np.uint32))).sum(1).astype(np.uint32)
    out = np.zeros((blk.shape[0], 8), np.uint8)
    out[:, 0], out[:, 1] = c0 & 255, c0 >> 8
    out[:, 2], out[:, 3] = c1 & 255, c1 >> 8
    for k in range(4):
        out[:, 4 + k] = (idx >> (8 * k)) & 255
    return out.tobytes()


# ---------------- BC4 channel (SNORM, used by BC5_SNORM) ----------------
def _bc4s_decode(a):
    e0 = a[:, 0].astype(np.int8).astype(np.float64)
    e1 = a[:, 1].astype(np.int8).astype(np.float64)
    e0 = np.maximum(e0, -127); e1 = np.maximum(e1, -127)
    bits = np.zeros(a.shape[0], np.uint64)
    for k in range(6):
        bits |= a[:, 2 + k].astype(np.uint64) << np.uint64(8 * k)
    sel = ((bits[:, None] >> (np.uint64(3) * np.arange(16, dtype=np.uint64))) & np.uint64(7)).astype(np.int64)
    eight = (e0 > e1)[:, None]
    i = np.arange(8)[None, :]
    p8 = np.where(i == 0, e0[:, None], np.where(i == 1, e1[:, None], ((8 - i) * e0[:, None] + (i - 1) * e1[:, None]) / 7))
    p6 = np.where(i == 0, e0[:, None], np.where(i == 1, e1[:, None], np.where(i < 6, ((6 - i) * e0[:, None] + (i - 1) * e1[:, None]) / 5, np.where(i == 6, -127, 127))))
    pal = np.where(eight, p8, p6)
    return np.take_along_axis(pal, sel, 1) / 127.0


def bc5s_decode(buf, w):
    bw = w // 4
    a = np.frombuffer(buf, dtype=np.uint8).reshape(-1, 16)
    r, g = _bc4s_decode(a[:, :8]), _bc4s_decode(a[:, 8:])
    f = lambda c: c.reshape(bw, bw, 4, 4).transpose(0, 2, 1, 3).reshape(w, w)
    return f(r), f(g)


def _bc4s_encode(blk):
    """blk: N,16 floats in [-1,1]. 8-value mode."""
    v = np.clip(np.round(blk * 127), -127, 127)
    e0, e1 = v.max(1), v.min(1)
    same = e0 == e1
    e0 = np.where(same & (e0 < 127), e0 + 1, e0)
    e1 = np.where(same & (e0 == 127) & (e1 == e0), e1 - 1, e1)
    i = np.arange(8)[None, :]
    pal = np.where(i == 0, e0[:, None], np.where(i == 1, e1[:, None], ((8 - i) * e0[:, None] + (i - 1) * e1[:, None]) / 7))
    sel = np.abs(v[:, :, None] - pal[:, None, :]).argmin(2).astype(np.uint64)
    bits = (sel << (np.uint64(3) * np.arange(16, dtype=np.uint64))).sum(1).astype(np.uint64)
    out = np.zeros((blk.shape[0], 8), np.uint8)
    out[:, 0] = e0.astype(np.int8).view(np.uint8)
    out[:, 1] = e1.astype(np.int8).view(np.uint8)
    for k in range(6):
        out[:, 2 + k] = ((bits >> np.uint64(8 * k)) & np.uint64(255)).astype(np.uint8)
    return out


def bc5s_encode(r, g):
    h, w = r.shape
    if w < 4:
        r = np.tile(r, (4 // h, 4 // w)); g = np.tile(g, (4 // h, 4 // w)); h, w = r.shape
    f = lambda c: c.reshape(h // 4, 4, w // 4, 4).transpose(0, 2, 1, 3).reshape(-1, 16)
    return np.concatenate([_bc4s_encode(f(r)), _bc4s_encode(f(g))], 1).tobytes()
