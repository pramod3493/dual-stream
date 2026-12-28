"""Creates two separate YouTube live streams for OBS + Aitum Vertical: one horizontal, one vertical.

    python make_streams.py            create both as PRIVATE (or reuse the ones not used yet)
    python make_streams.py --public   same, but PUBLIC
    python make_streams.py --check    only show what exists, change nothing

Titles, thumbnails and descriptions are in the streams folder. The first run opens a Google sign-in page.
It never starts streaming: YouTube goes live when OBS sends video. Stream keys are never printed.
"""
import argparse, datetime as dt, json, os, random, sys
import common
from common import read

MINE = os.path.join(common.HERE, "streams")
SECRET, TOKEN, STATE = (os.path.join(common.PRIVATE, f) for f in ("client_secret.json", "youtube_token.json", "live_streams.json"))
SCOPES = ["https://www.googleapis.com/auth/youtube"]
HKEY = "OBS Horizontal"                    # own key: Studio keeps a public auto-start stream on the default key
UNUSED = ("created", "ready")
GAMING = "20"                              # YouTube's category number; without it a stream can land in People & Blogs
START_IN_MINUTES = 1                       # the scheduled time YouTube shows; it really goes live when OBS sends video


def text_file(name):
    try:
        with open(os.path.join(MINE, name), encoding="utf-8-sig") as fh:
            return fh.read().strip()
    except (OSError, UnicodeDecodeError) as e:
        sys.exit(f"Can't read streams\\{name}: {e}\nNothing was changed.")


def picture(name):
    return next((p for p in [os.path.join(MINE, name)] if os.path.isfile(p)), None)


def portrait_of(title):
    end = " | Portrait"
    return title[:100 - len(end)].rstrip() + end


def load_streams():
    """Reads streams/streams.txt. A 'title:' line starts a new stream."""
    streams, bad = [], []
    for n, line in enumerate(text_file("streams.txt").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, colon, value = (x.strip() for x in line.partition(":"))
        key = key.lower()
        if not colon or key not in ("title", "portrait", "thumbnail", "about", "random") or (key != "title" and not streams):
            bad.append(f"line {n}: '{line[:50]}' should start with title:, portrait:, thumbnail:, about: or random:")
        elif key == "title":
            streams.append({"title": value})
        else:
            streams[-1][key] = value
        if key in ("title", "portrait") and (len(value) > 100 or "<" in value or ">" in value or (key == "title" and not value)):
            bad.append(f"line {n}: a title needs 1 to 100 letters and no < or > (this one has {len(value)})")
        if key == "thumbnail" and value and not picture(value):
            bad.append(f"line {n}: can't find the picture '{value}'. Put it in the streams folder.")
    if bad or not streams:
        sys.exit("Please fix streams\\streams.txt:\n  " + "\n  ".join(bad or ["there are no streams in it"]) + "\nNothing was changed.")
    return streams


def choose(streams, last):
    """Enter = random (not the same as last time), a number = that one, anything else = your own title."""
    print("\nYour streams:")
    for n, s in enumerate(streams, 1):
        print(f"  {n}. {s['title']}{'   (only by number)' if s.get('random', '').lower() == 'no' else ''}")
    while True:
        try:
            a = input("\nPress Enter for a random one, type a number, or type your own title: ").strip()
        except EOFError:
            a = ""
        if not a:
            pool = [s for s in streams if s.get("random", "").lower() != "no"] or streams
            return random.choice([s for s in pool if s["title"] != last] or pool)
        if a.isdigit():
            if 1 <= int(a) <= len(streams):
                return streams[int(a) - 1]
            print(f"There is no number {a}.")
        elif len(a) < 4:
            print("That's very short for a title. Try again.")
        elif len(a) > 100 or "<" in a or ">" in a:
            print(f"A title can have 100 letters at most and no < or > (yours has {len(a)}).")
        else:
            return {"title": a, "thumbnail": next((f for f in ("default.png", "default.jpg") if picture(f)), "")}


def set_gaming(yt, kind, video, text):
    """Puts the stream in the Gaming category. A problem is only reported, like with the thumbnail."""
    try:
        found = yt.videos().list(part="snippet", id=video).execute().get("items", [])
        keep = {k: v for k, v in (found[0]["snippet"] if found else {}).items() if k in ("tags", "defaultLanguage", "defaultAudioLanguage")}
        now = yt.videos().update(part="snippet", body={"id": video, "snippet": {
            **keep, "title": text["title"][:100], "description": text["description"], "categoryId": GAMING}}).execute()
        if now["snippet"].get("categoryId") != GAMING:
            raise RuntimeError("YouTube kept category " + str(now["snippet"].get("categoryId")))
        print(f"{kind.capitalize()} category: Gaming")
    except Exception as e:
        print(f"!! {kind.capitalize()} category not set ({getattr(e, 'reason', '') or e}). Pick Gaming in Studio.")


def set_thumbnail(yt, video, name):
    """A thumbnail problem is only reported: the streams are already made and work without it."""
    if not name:
        return print("\nThumbnail: none picked. Add one in Studio if you want.")
    try:
        from googleapiclient.http import MediaFileUpload
        path = picture(name)
        if os.path.getsize(path) > 2 * 1024 * 1024:
            return print(f"\n!! Thumbnail not set: {name} is over 2 MB. Make it smaller.")
        yt.thumbnails().set(videoId=video, media_body=MediaFileUpload(path)).execute()
        print("\nThumbnail:", name)
    except Exception as e:
        print(f"\n!! Thumbnail not set ({getattr(e, 'reason', '') or e}). Your streams are fine; add it in Studio.")


def service():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    creds = Credentials.from_authorized_user_file(TOKEN, SCOPES) if os.path.exists(TOKEN) else None
    if creds and not creds.valid and creds.refresh_token:
        try:
            creds.refresh(Request())
        except Exception:
            creds = None                       # sign-in expires about weekly while the Google project is in Testing
    if not creds or not creds.valid:
        if not os.path.exists(SECRET):
            sys.exit("Missing private\\client_secret.json. README.md shows how to get it (free, about 10 minutes, once).")
        print("Opening Google sign-in in your browser. Pick the channel you stream on.", flush=True)
        creds = InstalledAppFlow.from_client_secrets_file(SECRET, SCOPES).run_local_server(
            port=0, prompt="select_account consent", timeout_seconds=540)
    yt = build("youtube", "v3", credentials=creds)
    ch = yt.channels().list(part="snippet", mine=True).execute().get("items", [])
    if not ch:
        sys.exit("That Google account has no YouTube channel. Nothing was changed. Run it again and pick another one.")
    mine = read(STATE, {}).get("channel")          # remembered from the first run, so a wrong pick can't make streams elsewhere
    if mine and mine != ch[0]["id"]:
        sys.exit(f"You signed in to '{ch[0]['snippet']['title']}', but last time it was another channel. Nothing was changed.\n"
                 "Run it again and pick the right one. If you really want to switch, delete private\\live_streams.json.")
    os.makedirs(common.PRIVATE, exist_ok=True)
    with open(TOKEN, "w", encoding="utf-8") as fh:
        fh.write(creds.to_json())
    print("Channel:", ch[0]["snippet"]["title"])
    return yt, ch[0]["id"]


def pages(call, nxt):
    items = []
    while call is not None:
        res = call.execute()
        items += res.get("items", [])
        call = nxt(call, res)
    return items


def find_keys(yt):
    """The vertical key is the one saved in OBS; horizontal is the key this script makes for itself."""
    canvases = read(common.vertical_file(), {}).get("canvas", [])
    saved = {o["stream_key"].strip() for c in canvases for o in c.get("stream_outputs", []) if o.get("enabled") and o.get("stream_key")}
    r = yt.liveStreams()
    keys = pages(r.list(part="id,snippet,cdn,status", mine=True, maxResults=50), r.list_next)
    name = lambda s: s["cdn"]["ingestionInfo"]["streamName"]
    vert = [s for s in keys if name(s) in saved]
    horiz = [s for s in keys if name(s) not in saved and s["snippet"]["title"] == HKEY]
    return keys, (horiz[0] if horiz else None), (vert[0] if vert else None)


def make_key(yt):
    print(f"Making a new stream key called '{HKEY}'")
    return yt.liveStreams().insert(part="id,snippet,cdn,contentDetails,status", body={
        "snippet": {"title": HKEY}, "contentDetails": {"isReusable": True},
        "cdn": {"ingestionType": "rtmp", "resolution": "variable", "frameRate": "variable"}}).execute()


def ensure(yt, kind, key, text, privacy, state):
    start = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=START_IN_MINUTES)).strftime("%Y-%m-%dT%H:%M:%SZ")
    old = state.get(kind)
    found = yt.liveBroadcasts().list(part="id,snippet,status,contentDetails", id=old).execute().get("items", []) if old else []
    if found and found[0]["status"]["lifeCycleStatus"] in UNUSED:
        b, new = found[0], False
        if b["status"]["privacyStatus"] != privacy:
            b = yt.liveBroadcasts().update(part="id,status", body={"id": b["id"], "status": {
                "privacyStatus": privacy, "selfDeclaredMadeForKids": False}}).execute()
        yt.liveBroadcasts().update(part="id,snippet", body={"id": b["id"], "snippet": {
            "title": text["title"][:100], "description": text["description"], "scheduledStartTime": start}}).execute()
    else:
        b, new = yt.liveBroadcasts().insert(part="id,snippet,status,contentDetails", body={
            "snippet": {"title": text["title"][:100], "description": text["description"], "scheduledStartTime": start},
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
            "contentDetails": {"enableAutoStart": True, "enableAutoStop": True, "enableDvr": True,
                               "latencyPreference": "normal", "monitorStream": {"enableMonitorStream": False}},
        }).execute(), True
        state[kind] = b["id"]
        with open(STATE, "w", encoding="utf-8") as fh:      # saved straight away, so a failure can't cause duplicates
            json.dump(state, fh)
    yt.liveBroadcasts().bind(part="id,contentDetails", id=b["id"], streamId=key["id"]).execute()
    now = yt.liveBroadcasts().list(part="id,snippet,status,contentDetails", id=b["id"]).execute()["items"][0]
    ok = now["contentDetails"].get("boundStreamId") == key["id"] and now["status"]["privacyStatus"] == privacy
    print(f"\n{kind.upper()} {'created' if new else 'reused'}{'' if ok else '  !! CHECK THIS ONE IN STUDIO'}")
    show(now, {key["id"]: key})
    return ok


def show(b, keys):
    k = keys.get(b["contentDetails"].get("boundStreamId"))
    print(f"  {b['snippet']['title']}\n  {b['status']['privacyStatus']}, {b['status']['lifeCycleStatus']}, "
          f"key: {k['snippet']['title'] if k else 'none'}\n  https://studio.youtube.com/video/{b['id']}/livestreaming")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--public", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if not a.check:                            # read first, so a typo stops before anything changes
        streams, about_all, about_portrait = load_streams(), text_file("description.txt"), text_file("description-portrait.txt")
    yt, channel = service()
    keys, horiz, vert = find_keys(yt)
    print("Horizontal key:", horiz["snippet"]["title"] if horiz else "not made yet")
    print("Vertical key:  ", vert["snippet"]["title"] if vert else "NOT FOUND (is the key in OBS from this channel?)")
    r = yt.liveBroadcasts()
    everything = pages(r.list(part="id,snippet,status,contentDetails", mine=True, maxResults=50), r.list_next)
    live = [b for b in everything if b["status"]["lifeCycleStatus"] in ("live", "liveStarting", "testing", "testStarting")]
    if a.check:
        print("\nLive now or waiting:")
        for b in everything:
            if b["status"]["lifeCycleStatus"] not in ("complete", "revoked"):
                show(b, {k["id"]: k for k in keys})
        return
    if live:
        sys.exit(f"'{live[0]['snippet']['title']}' is still live on YouTube. End it first. Nothing was changed.")
    if not vert:
        sys.exit("No vertical stream key found, so nothing was created. In OBS, open the Vertical dock's settings, paste a stream key\n"
                 "from this channel, and make sure that output is switched on. Then run this again.")
    state = {**read(STATE, {}), "channel": channel}
    pick = choose(streams, state.get("last title"))
    text = {"horizontal": {"title": pick["title"], "description": (pick.get("about", "") + "\n\n" + about_all).strip()},
            "vertical": {"title": pick.get("portrait") or portrait_of(pick["title"]), "description": about_portrait}}
    horiz = horiz or make_key(yt)
    privacy = "public" if a.public else "private"
    ok = [ensure(yt, "horizontal", horiz, text["horizontal"], privacy, state),
          ensure(yt, "vertical", vert, text["vertical"], privacy, state)]
    state["last title"] = pick["title"]
    with open(STATE, "w", encoding="utf-8") as fh:
        json.dump(state, fh)
    print()
    for kind in ("horizontal", "vertical"):
        set_gaming(yt, kind, state[kind], text[kind])
    set_thumbnail(yt, state["horizontal"], pick.get("thumbnail"))
    clash = [b for b in everything if b["status"]["lifeCycleStatus"] in UNUSED and b["id"] not in state.values()
             and b["contentDetails"].get("boundStreamId") in (horiz["id"], vert["id"])]
    for b in clash:
        print(f"\n!! Another waiting stream uses the same key and could go live too ({b['status']['privacyStatus']}). Delete it in Studio:")
        show(b, {k["id"]: k for k in keys + [horiz]})
    print(f"\nNext: OBS > Manage Broadcast > pick this one > Start Streaming:\n  {pick['title']}" if all(ok)
          else "\nSomething didn't save correctly. Check Studio before you stream.")


if __name__ == "__main__":
    main()
