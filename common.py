"""Shared bits: where OBS keeps its files, and reading config.js."""
import json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
PRIVATE = os.path.join(HERE, "private")
OBS = os.path.join(os.environ["APPDATA"], "obs-studio")


def read(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


def save(path, data):
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=4)
    os.replace(path + ".tmp", path)


def config():
    try:
        with open(os.path.join(HERE, "config.js"), encoding="utf-8-sig") as fh:
            return json.loads(fh.read().split("=", 1)[1].strip().rstrip(";"))
    except (OSError, IndexError, ValueError) as e:
        raise SystemExit(f"config.js can't be read: {e}\nCheck the commas and quotes near that line.")


def scene_file(root=OBS):
    """The scene collection that OBS has open."""
    for ini in ("user.ini", "global.ini"):
        path = os.path.join(root, ini)
        if os.path.exists(path):
            with open(path, encoding="utf-8-sig") as fh:
                for line in fh:
                    if line.startswith("SceneCollectionFile="):
                        name = line.split("=", 1)[1].strip()
                        return os.path.join(root, "basic", "scenes", name if name.endswith(".json") else name + ".json")
    raise SystemExit("Can't find your OBS scene collection. Open OBS once, close it, and try again.")


def vertical_file(root=OBS):
    return os.path.join(root, "plugin_config", "vertical-canvas", "config.json")


def obs_open():
    return "obs64.exe" in subprocess.run(["tasklist"], capture_output=True, text=True, errors="replace").stdout
