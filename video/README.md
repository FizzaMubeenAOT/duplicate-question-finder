# Team demo video

This folder makes our team demonstration video: the app running, with captions and no sound.
The finished video is `video/out/demo.mp4` (1920 x 1080, about 3 minutes 29 seconds), and the
captions are also in `video/out/demo.srt`. The `out/` and `tools/` folders are **not** in Git
(too big). Upload `demo.mp4` to YouTube (unlisted) or Google Drive and put the link in the email.

## The files

| File | What it does |
|---|---|
| `demo_script.md` | The captions, scene by scene. Each line that starts with `>` is one caption. Change the words here. |
| `make_captions.py` | Works out how long each caption stays on screen (long enough to read it). |
| `cards.html` | The title card, the idea card and the closing card (open it in a browser to see them). |
| `record.js` | The recording robot: opens our app in Microsoft Edge, clicks and scrolls when each caption is shown, and records the screen. |
| `build.js` | Joins the screen recording and the captions into `out/demo.mp4`. |

## Make the video again (Windows PowerShell, from the project folder)

You need Node.js. The first time only, install the tools:

```powershell
mkdir video\tools; cd video\tools; npm init -y; npm install playwright@1 ffmpeg-static@5; npx playwright install ffmpeg; cd ..\..
```

Then, every time:

1. Start the app on port 8599 in its own terminal, and leave it running:

```powershell
.venv\Scripts\python.exe -m streamlit run app.py --server.port 8599 --server.headless true
```

2. In a second terminal, work out the caption times, record and build:

```powershell
.venv\Scripts\python.exe video\make_captions.py
```

```powershell
cd video; node record.js; node build.js; cd ..
```

`record.js` takes about 4 minutes (it warms up the app, then records in real time). You should see
`Warm-up done`, then one line per scene (`title done at ...`) and at the end `Made ...\video\out\demo.mp4`.
A line like `caption 2 is 2.0 s late` is only a note: the click came a little after the caption.

## Make it shorter or longer

In `make_captions.py`, `READING_SPEED` is how many letters a viewer reads per second (now 14).
A bigger number makes every caption shorter, so the whole video is shorter. If you change the words
in `demo_script.md`, keep the scene headings and the number of captions in each scene, because
`record.js` clicks at the start of each caption.
