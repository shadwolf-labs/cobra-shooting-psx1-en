"""Staff roll movie (ESROLL): where the text lines are and how it scrolls.  python tools/rollgeom.py -> work/roll.npz + print"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, paths
f = os.path.join(paths.ROOT, "work", "movies", "ESROLL.mp4")
raw = subprocess.run([paths.FFMPEG, "-v", "error", "-i", f, "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
V = np.frombuffer(raw, "u1").reshape(-1, 240, 320); print(V.shape)
# text is thin bright strokes: bright minus local mean
def hp(a):
    a = a.astype(float); return np.clip(a - (np.roll(a, 3, 1) + np.roll(a, -3, 1) + np.roll(a, 3, 0) + np.roll(a, -3, 0)) / 4, 0, 255)
H = np.array([hp(v)[:, 60:300] for v in V])
best = []
for n in range(60, 780, 30):
    a, b = H[n], H[n + 15]; s = [(float((a[d:] * b[:240 - d]).mean()), d) for d in range(5, 90)]; best.append((n, max(s)[1]))
print(best)
np.savez_compressed(os.path.join(paths.ROOT, "work", "roll.npz"), V=V)
