"""Motion as arrays with one value per frame. No 3D engine. Every value follows from the frame number.

`frames` is a stage's array of frame numbers. Metres, seconds, radians unless a name says degrees.
"""
import array
import math
import wave

import numpy as np

TAU = math.tau
G = 9.81


def smooth(x):
    """0..1 with a soft start and a soft stop."""
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def track(frames, *keys):
    """Pass through (frame, value) keys, resting at each. Two equal values in a row are a hold."""
    keys = sorted(keys)
    out = np.full(len(frames), float(keys[0][1]))
    for (f0, a), (f1, b) in zip(keys, keys[1:]):
        out = np.where(frames >= f0, a + (b - a) * smooth((frames - f0) / (f1 - f0)), out)
    return out


def act(frames, f0, f1, a, b, wind=0.12, over=0.06):
    """One clear move from a to b: a small move the other way first, then slightly past, then settle."""
    n = f1 - f0
    return track(frames, (f0, a), (f0 + 0.25 * n, a - wind * (b - a)), (f0 + 0.75 * n, b + over * (b - a)), (f1, b))


def sway(frames, fps, seconds=5.0, degrees=1.3):
    """The idle sway: slow, small, its own period, never the voice."""
    return math.radians(degrees) * np.sin(TAU * (frames - frames[0]) / fps / seconds)


def blinks(frames, fps, every=3.4, seed=1):
    """0 open, 1 shut. Close in about 0.1 s, stay shut a moment, open a little slower."""
    rng, out, t = np.random.default_rng(seed), np.zeros(len(frames)), 1.2
    while t * fps < len(frames) - 0.4 * fps:
        x = (frames - frames[0]) / fps - t
        out = np.maximum(out, np.where(x < 0.06, smooth((x + 0.10) / 0.10), 1 - smooth((x - 0.06) / 0.14)))
        t += every * rng.uniform(0.7, 1.3)
    return out


def fall(frames, fps, f0, drop, g=G):
    """Height above the landing point, and the landing frame. It touches down exactly on that frame."""
    n = max(2, round(math.sqrt(2 * drop / g) * fps))
    return drop * (1 - np.clip((frames - f0) / n, 0, 1) ** 2), f0 + n


def hop(frames, f0, f1, height):
    """Height of a jump that leaves the ground after f0 and lands on f1."""
    t = np.clip((frames - f0) / (f1 - f0), 0, 1)
    return 4 * height * t * (1 - t)


def squash(frames, *hits, amount=0.2, before=6, after=9):
    """Vertical scale around contacts: it dips at each hit frame and springs back past 1. Use with `keep_volume`."""
    z = np.ones(len(frames))
    for h in hits:
        z += np.where(frames < h, -amount * smooth((frames - h + before) / before), 0)
        x = np.clip((frames - h) / after, 0, 1)
        z += np.where(frames >= h, -amount * np.cos(1.5 * TAU / 2 * x) * (1 - x) ** 2, 0)
    return z


def keep_volume(z):
    """The sideways scale that keeps the volume when the height scale is z."""
    return 1 / np.sqrt(z)


def drive(frames, f0, f1, distance, ramp=0.25):
    """Distance travelled: speeds up over `ramp` of the time, cruises, slows down over the same share."""
    t = np.clip((frames - f0) / (f1 - f0), 0, 1)
    v = 1 / (1 - ramp)
    return distance * v * np.where(t < ramp, t * t / (2 * ramp),
                                   np.where(t > 1 - ramp, 1 / v - (1 - t) ** 2 / (2 * ramp), t - ramp / 2))


def along(points, s):
    """Walk distance s along a smooth curve through (x, y[, z]) points: positions, yaw and climb angle."""
    p = np.array(points, float)
    p = np.hstack([p, np.zeros((len(p), 3 - p.shape[1]))])
    ends = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    fine = []
    for a, b, c, d in zip(ends, ends[1:], ends[2:], ends[3:]):
        t = np.linspace(0, 1, 200, endpoint=False)[:, None]
        fine.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    q = np.vstack(fine + [p[-1:]])
    step = np.diff(q, axis=0)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(step, axis=1))])
    if s.max() > run[-1] + 1e-6:
        raise ValueError(f"along: the path is {run[-1]:.2f} m long, the move needs {s.max():.2f} m")
    way = np.gradient(q, axis=0)
    at = lambda values: np.interp(s, run, values)  # noqa: E731
    yaw = at(np.unwrap(np.arctan2(way[:, 1], way[:, 0])))
    return np.stack([at(q[:, k]) for k in range(3)], axis=1), yaw, at(np.arctan2(way[:, 2], np.hypot(way[:, 0], way[:, 1])))


def roll(hub, yaw, radius):
    """Spin of a wheel from the path of its own hub (N, 3): distance over radius, so it never slips."""
    d, mid = np.diff(hub, axis=0), (yaw[1:] + yaw[:-1]) / 2
    return np.concatenate([[0], np.cumsum(d[:, 0] * np.cos(mid) + d[:, 1] * np.sin(mid)) / radius])


# Where each foot is in the cycle. duty: the share of the cycle a foot is on the ground; under 0.5 is a run.
WALK = {"L": 0.0, "R": 0.5}
AMBLE = {"BL": 0.0, "FL": 0.75, "BR": 0.5, "FR": 0.25}  # hind foot, then the front foot of the same side
TROT = {"BL": 0.0, "FR": 0.0, "BR": 0.5, "FL": 0.5}


def gait(frames, fps, distance, speed, stride, legs, duty=0.62, lift=0.08, f0=None):
    """Steps that cannot slide: each foot stands still in the world while the body passes over it.

    Starts and ends standing. Returns body (distance per frame), feet {leg: (x, height)}, phase, going
    (0 standing .. 1 at speed) and the last frame of the walk.
    """
    f0 = frames[0] if f0 is None else f0
    u = speed * (frames - f0) / fps - stride * 0.5
    end = f0 + math.ceil((distance + stride * 1.5) / speed * fps)
    if frames[-1] < end:
        raise ValueError(f"gait: needs frames up to {end}; the shot ends at {frames[-1]}")
    half = max(1, round(0.25 * stride / speed * fps))
    wide = speed * (np.arange(frames[0] - half, frames[-1] + half + 1) - f0) / fps - stride * 0.5
    body = np.convolve(np.clip(wide, 0, distance), np.ones(2 * half + 1) / (2 * half + 1), "valid")
    feet = {}
    for leg, offset in legs.items():
        phase = u / stride + offset
        n, p = np.floor(phase), phase % 1

        def plant(k):
            return np.clip(stride * (k - offset + duty / 2), 0, distance)
        t, a, b = np.clip((p - duty) / (1 - duty), 0, 1), plant(n), plant(n + 1)
        feet[leg] = (a + (b - a) * smooth(t), lift * np.sin(TAU / 2 * t) * np.sqrt((b - a) / stride))
    going = np.clip(np.gradient(body, frames) * fps / speed, 0, 1)
    return {"body": body, "feet": feet, "phase": u / stride, "going": going, "end": end}


def flap(frames, fps, beats=2.5, up=40, down=30, lag=0.12):
    """Inner and outer wing angles. The outer wing trails, so it folds on the way up."""
    t = TAU * beats * (frames - frames[0]) / fps
    mid, half = math.radians(up - down) / 2, math.radians(up + down) / 2
    return mid + half * np.cos(t), half * 0.8 * np.cos(t - TAU * (0.25 + lag)) - half * 0.2


def loudness(path, fps, count):
    """Decibels of the voice in each frame's window. A 16-bit PCM wav."""
    with wave.open(path) as w:
        if w.getsampwidth() != 2:
            raise ValueError("loudness: need a 16-bit PCM wav; convert it with ffmpeg -c:a pcm_s16le")
        rate, ch, s = w.getframerate(), w.getnchannels(), array.array("h", w.readframes(w.getnframes()))
    s = np.array(s, float).reshape(-1, ch).mean(axis=1)
    out = []
    for i in range(count):
        c = s[int(i * rate / fps):int((i + 1) * rate / fps)]
        out.append(20 * math.log10(max(1.0, math.sqrt((c * c).mean()))) if len(c) else 0.0)
    return np.array(out)


def mouth(path, fps, count, span=26):
    """Mouth opening 0..1 from loudness: opens fast, closes slower, shut below the quiet floor."""
    db = loudness(path, fps, count)
    loud = np.sort(db[db > 20])
    if not len(loud):
        return np.zeros(count)
    top = loud[int(len(loud) * 0.9)]
    out, y = [], 0.0
    for t in np.clip((db - top + span) / span, 0, 1):
        y += (t - y) * (0.85 if t > y else 0.5)
        out.append(y if y > 0.04 else 0.0)
    return np.array(out)
