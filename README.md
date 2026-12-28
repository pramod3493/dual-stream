# Dual Stream

Stream **horizontal and vertical at the same time** from one PC and one OBS. The vertical layout is built from pieces of your game, and each piece hides itself when the game isn't showing it. Two YouTube streams are created with one double-click.

![The game on the left; its pieces land in the vertical layout on the right](docs/build.jpg)

Made for **Apex Legends at 1920x1080** on Windows. Another game or resolution needs new crops and new shapes (see [Another game](#another-game)).

## How the vertical layout works

A phone screen is tall and a game is wide. If you only crop the middle, you lose the minimap, squads left, health and gun. So the same game source is used **five times** in one vertical scene, each copy with its own crop:

![One background and five cropped copies of the same game](docs/layers.jpg)

| Piece | Crop from the 1920x1080 game (left, top, right, bottom) | Place on the 1080x1920 canvas | Scale |
|---|---|---|---|
| Middle of the game | 420, 0, 420, 0 | 0, 320 | 1 |
| Minimap | 48, 48, 1628, 788 | 24, 106 | 0.8 |
| Squads left, timer, kills | 1406, 46, 116, 954 | 318, 172 | 1.65 |
| Health | 54, 950, 1482, 48 | 16, 1438 | 1.34 |
| Gun + ammo | 1501, 952, 47, 20 | 566, 1420 | 1.34 |

Behind them is one web page ([layout/background.html](layout/background.html)) with your name, colours, frames and the moving grid.

### Auto-hide

In the lobby there is no minimap and no gun, so those boxes would show random bits of the screen. About every 0.6 seconds the page asks OBS for a small picture of the game, compares outlines with known HUD shapes, and switches each box on or off.

![The outline view, with a score for each box](docs/detect.jpg)

It only looks at the picture OBS already has. It doesn't read, change or send anything to the game.

## Set up the layout

You need [OBS](https://obsproject.com/), the [Aitum Vertical](https://obsproject.com/forum/resources/aitum-vertical.1715/) plugin, and [Python](https://www.python.org/downloads/) (tick **Add python.exe to PATH** in its installer). All free.

1. **Download:** green **Code** button > **Download ZIP**. Unzip it to a folder where it can stay, because OBS loads the layout from there.
2. **In OBS:** have your game as a source, for example a Game Capture named `Apex`. Open the Vertical dock once and make an **empty** vertical scene.
3. **Edit `config.js`** (right-click > Open with > Notepad): your channel name, tagline and colours. `gameSource` must be the name of your game source, and `scene` the name of the empty vertical scene.
4. **Close OBS**, then double-click **`setup.bat`**. It makes a backup of your scenes first and only fills that one vertical scene.
5. **Open OBS > Tools > WebSocket Server Settings > tick Enable WebSocket server > OK.** Auto-hide needs it.

   ![Enable WebSocket server](docs/websocket.png)

6. If you turned it on just now, close OBS and run `setup.bat --replace` once more, so the layout gets the WebSocket password.

That's the layout. The next part is optional.

## One-click YouTube streams

`make-streams-PUBLIC.bat` creates both streams with title, description, thumbnail and the Gaming category. They go live when you press Start Streaming.

### Once: the vertical key

1. In [YouTube Studio](https://studio.youtube.com) > **Create > Go live > Stream**, create a new stream key (for example "Vertical") and copy it.
2. In OBS, open the Vertical dock's settings, paste it as the YouTube stream key, and switch that output on. Set it to start together with the main stream if you want one button for both.

You don't need a horizontal key. The script makes one called "OBS Horizontal".

### Once: a free Google client file

Google only lets a script create streams through your own free project. It takes about 10 minutes.

1. Open [console.cloud.google.com](https://console.cloud.google.com/) and create a project (any name).
2. **APIs & Services > Library >** search **YouTube Data API v3 > Enable**.
3. **APIs & Services > OAuth consent screen:** choose **External**, fill in the app name and your email, and add your own Google account under **Test users**.
4. **Credentials (or Clients) > Create > OAuth client ID > Desktop app**. Download the JSON file.
5. Rename it to `client_secret.json` and put it in the `private` folder.

The first run opens a Google sign-in. Pick the channel you stream on. Google says the app isn't verified, because it is your own project: choose **Continue**. While the project is in "Testing", Google asks you to sign in again about once a week.

### Every stream

1. Double-click **`make-streams-PUBLIC.bat`** (`make-streams-private.bat` for a test).
2. Press **Enter** for a random title, type a **number**, or type **your own title**.
3. OBS > **Manage Broadcast** > pick the title it showed > **Start Streaming**.

Run it before every stream, because a finished YouTube stream can't be reused.

Your titles, thumbnails and descriptions are in the `streams` folder. The rules are at the top of [streams.txt](streams/streams.txt).

## Keep these private

The `private` folder holds your Google file, your sign-in and OBS's WebSocket password. Git ignores it. Don't share it, and don't open it or your stream keys on stream.

## Problems

| Problem | Fix |
|---|---|
| Boxes don't hide in the lobby | WebSocket is off, or its password changed. Do step 5, close OBS, run `setup.bat --replace`, open OBS. |
| Boxes never show | Your game must fill 1920x1080, with the normal Apex HUD. Check that `gameSource`, `scene` and `canvas` in `config.js` match the names in OBS. |
| You changed `config.js` and see no change | Name and colours: right-click **Vertical Layout** in the vertical sources > **Properties > Refresh cache of current page**. Crops: close OBS and run `setup.bat --replace`. |
| "OBS is open" | Close OBS first. It overwrites its settings when it closes. |
| "already has sources" | Use an empty vertical scene, or `setup.bat --replace`, which clears **that vertical scene** first. |
| You want your old scenes back | Close OBS and copy the file from `%APPDATA%\obs-studio\backup-dual-stream-...` to `%APPDATA%\obs-studio\basic\scenes`. |
| "Vertical key: NOT FOUND" | The key in the Vertical dock is from another channel, or that output is off. |
| The gun box misses one gun | Save a few full-screen screenshots with it in a folder. Then `pip install numpy pillow` and `python tools\hud_check.py FOLDER --add gun`. |
| Studio says "Vertical streaming is off" | Normal. The vertical stream is its own stream here. |

## Another game

Everything about places and sizes is in `config.js`: `crop` (left, top, right, bottom), `at`, `scale` and `frame` for each box. The shapes for auto-hide are only for Apex. For another game, leave WebSocket off and the boxes simply stay on.

## License

MIT. Not affiliated with OBS, Aitum, YouTube, Respawn or EA.

Made by [Respawn Rookie](https://www.youtube.com/@RespawnRookieYt).
