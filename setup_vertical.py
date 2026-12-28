"""Fills your EMPTY Aitum Vertical scene with the layout from config.js. Run it with setup.bat.

    python setup_vertical.py             close OBS first; a backup is made before anything changes
    python setup_vertical.py --replace   also when the vertical scene already has sources (they are removed from that scene only)
    python setup_vertical.py --root X    work on a copy of the obs-studio folder (for testing)

Your normal scenes are never changed.
"""
import argparse, json, os, shutil, sys, time, uuid
import common

W, H = 1080, 1920
BG = "Vertical Layout"


def item(src, i, x, y, crop=(0, 0, 0, 0), scale=1.0):
    l, t, r, b = crop
    return {"name": src["name"], "source_uuid": src["uuid"], "visible": True, "locked": False, "rot": 0.0,
            "scale_ref": {"x": float(W), "y": float(H)}, "align": 5,
            "bounds_type": 0, "bounds_align": 0, "bounds_crop": False,
            "crop_left": l, "crop_top": t, "crop_right": r, "crop_bottom": b, "id": i, "group_item_backup": False,
            "pos": {"x": float(x), "y": float(y)}, "pos_rel": {"x": (2 * x - W) / H, "y": (2 * y - H) / H},
            "scale": {"x": scale, "y": scale}, "scale_rel": {"x": scale, "y": scale},
            "bounds": {"x": 0.0, "y": 0.0}, "bounds_rel": {"x": 0.0, "y": 0.0},
            "scale_filter": "disable", "blend_method": "default", "blend_type": "normal",
            "show_transition": {"duration": 0}, "hide_transition": {"duration": 0}, "private_settings": {}}


def save_password(root):
    """background.html reads this so it can switch boxes on and off. Never printed."""
    ws = common.read(os.path.join(root, "plugin_config", "obs-websocket", "config.json"), {})
    os.makedirs(common.PRIVATE, exist_ok=True)
    with open(os.path.join(common.PRIVATE, "obs_password.js"), "w", encoding="utf-8") as fh:
        fh.write("window.OBS_PASSWORD = " + json.dumps(ws.get("server_password", "")) + ";\n")
    return bool(ws.get("server_enabled"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--replace", action="store_true")
    ap.add_argument("--root", default=common.OBS)
    a = ap.parse_args()
    if a.root == common.OBS and common.obs_open():
        sys.exit("OBS is open. Close it first, because it overwrites its settings when it closes.")
    c = common.config()
    path = common.scene_file(a.root)
    d = common.read(path)
    if not d:
        sys.exit("Can't read " + path)
    canvas = next((x["info"]["uuid"] for x in d.get("canvases", []) if x["info"]["name"] == c["canvas"]), None)
    scenes = [s for s in d["sources"] if s["id"] == "scene" and s.get("canvas_uuid") == canvas] if canvas else []
    if not scenes:
        sys.exit(f"No '{c['canvas']}' canvas with a scene found. Install Aitum Vertical, open its dock once in OBS, add a scene, close OBS, and try again.")
    scene = next((s for s in scenes if s["name"] == c["scene"]), None)
    if not scene:
        sys.exit(f"There is no vertical scene called '{c['scene']}'. Yours: {', '.join(s['name'] for s in scenes)}. Put the right name in config.js.")
    game = next((s for s in d["sources"] if s["name"] == c["gameSource"] and s["id"] != "scene"), None)
    if not game:
        names = sorted(s["name"] for s in d["sources"] if s["id"] in ("game_capture", "window_capture", "monitor_capture"))
        sys.exit(f"There is no source called '{c['gameSource']}'. Your captures: {', '.join(names) or 'none'}. Put the right name in config.js (gameSource).")
    if scene["settings"].get("items") and not a.replace:
        sys.exit(f"'{c['scene']}' already has sources, so nothing was changed. Make an empty vertical scene and put its name in config.js, or run setup.bat --replace.")

    backup = os.path.join(a.root, "backup-dual-stream-" + time.strftime("%Y%m%d-%H%M%S"))
    while os.path.exists(backup):              # never write over an older backup
        backup += "b"
    os.makedirs(backup)
    shutil.copy2(path, backup)

    url = "file:///" + common.HERE.replace("\\", "/").replace(" ", "%20") + "/layout/background.html"
    bg = next((s for s in d["sources"] if s["name"] == BG), None)
    if not bg:
        bg = {"prev_ver": game.get("prev_ver", 0), "name": BG, "uuid": str(uuid.uuid4()), "id": "browser_source", "versioned_id": "browser_source",
              "settings": {}, "mixers": 255, "sync": 0, "flags": 0, "volume": 1.0, "balance": 0.5, "enabled": True, "muted": False,
              "push-to-mute": False, "push-to-mute-delay": 0, "push-to-talk": False, "push-to-talk-delay": 0, "hotkeys": {},
              "deinterlace_mode": 0, "deinterlace_field_order": 0, "monitoring_type": 0, "private_settings": {}}
        d["sources"].insert(d["sources"].index(scene), bg)
    bg["settings"] = {"url": url, "width": W, "height": H}
    parts = [c["game"], *c["boxes"].values()]
    scene["settings"]["items"] = [item(bg, 1, 0, 0)] + [item(game, i, *p["at"], p["crop"], float(p["scale"])) for i, p in enumerate(parts, 2)]
    scene["settings"]["id_counter"] = len(parts) + 1
    common.save(path, d)
    on = save_password(a.root)
    print(f"Done. '{c['scene']}' now has the layout and {len(c['boxes'])} boxes.\nBackup: {backup}")
    print("\nNext: open OBS." if on else "\nNext: open OBS > Tools > WebSocket Server Settings > tick Enable > OK. The boxes need it to hide by themselves.")


if __name__ == "__main__":
    main()
