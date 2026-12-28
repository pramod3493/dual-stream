"""Checks or extends the shapes that background.html uses to find the Apex HUD (../layout/hud_templates.js).

    python hud_check.py PICS                      score every picture in the folder PICS
    python hud_check.py PICS --add gun            learn one more gun-box look from PICS (all must show it)
    python hud_check.py PICS --replace squads     relearn a box, if an Apex update changed it

PICS holds full 16:9 game pictures (png/jpg). A box counts as on screen above 0.38 (gun: 0.30).
Boxes: health, gun, squads, map. Needs: pip install numpy pillow
"""
import argparse, base64, glob, json, os
import numpy as np
from PIL import Image

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "layout", "hud_templates.js")
BOX = {"health": (54, 950, 438, 1032), "gun": (1501, 952, 1873, 1060), "squads": (1406, 46, 1804, 88), "map": (44, 44, 296, 296)}  # at 1920x1080
MIN = {"gun": 0.3}                          # the others use 0.38; keep the same as MIN in background.html


def edges(path, box):
    g = np.asarray(Image.open(path).convert("L").resize((960, 540), Image.BILINEAR), float)
    x0, y0, x1, y1 = [v // 2 for v in BOX[box]]
    c = g[y0 - 1:y1 + 1, x0 - 1:x1 + 1]
    return np.minimum(np.hypot(c[1:-1, 2:] - c[1:-1, :-2], c[2:, 1:-1] - c[:-2, 1:-1]), 120)


def score(a, t):
    a, t = a - a.mean(), t - t.mean()
    return float((a * t).sum() / (np.sqrt((a * a).sum() * (t * t).sum()) + 1e-6))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pics")
    ap.add_argument("--add", choices=BOX)
    ap.add_argument("--replace", choices=BOX)
    a = ap.parse_args()
    pics = sorted(p for e in ("png", "jpg") for p in glob.glob(os.path.join(a.pics, "*." + e)))
    if not pics:
        raise SystemExit("No png or jpg pictures in " + a.pics)
    with open(FILE, encoding="utf-8") as fh:
        head, body = fh.read().split("= ", 1)
    T = json.loads(body.strip().rstrip(";"))
    box = a.add or a.replace
    if box:
        t = np.mean([edges(p, box) for p in pics], 0).round().astype("uint8")
        if a.replace:
            T = [x for x in T if x["box"] != box]
        T.append({"box": box, "x": BOX[box][0] // 2, "y": BOX[box][1] // 2, "w": t.shape[1], "h": t.shape[0],
                  "data": base64.b64encode(t.tobytes()).decode()})
        with open(FILE, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(head + "= " + json.dumps(T) + ";\n")
        print(f"Learned '{box}' from {len(pics)} pictures. Refresh 'Vertical Layout' in OBS.")
    S = [(x["box"], np.frombuffer(base64.b64decode(x["data"]), "uint8").reshape(x["h"], x["w"]).astype(float)) for x in T]
    for p in pics:
        r = {b: max(score(edges(p, b), t) for n, t in S if n == b) for b in BOX}
        print(os.path.basename(p), " ".join(f"{b} {v:.2f} {'ON ' if v > MIN.get(b, 0.38) else 'off'}" for b, v in r.items()))


if __name__ == "__main__":
    main()
