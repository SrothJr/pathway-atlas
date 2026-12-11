# Showcase: web UI, screenshots, demo video (Session 18, 2026-12-11)

How the public-facing pieces were made, so they can be redone after a change.

## Web UI
`uv run pathway-atlas web` serves http://127.0.0.1:8080 (loopback only). `?example` loads the synthetic posting
(`docs/demo/posting.txt`) and runs it. Two requests: `/api/plan` (MCP tools only, no LLM, ~1.5 s) and then
`/api/practice` (the single model call, ~6 s warm). Model text is HTML-escaped before the tiny Markdown renderer,
so it cannot inject HTML. Autofill is off: a Chrome autofill *preview* looks filled but submits an empty value.

## Screenshot (docs/demo/ui.png)
Headless Chrome on the Windows side, with a throwaway profile (your own profile is untouched):

```bash
uv run pathway-atlas web &      # then:
"/mnt/c/Program Files/Google/Chrome/Application/chrome.exe" --headless=new --disable-gpu --hide-scrollbars \
  --user-data-dir='C:\Users\user6\AppData\Local\Temp\pa-shot\profile' --window-size=1400,2600 \
  --virtual-time-budget=60000 --screenshot='C:\Users\user6\AppData\Local\Temp\pa-shot\ui.png' \
  'http://127.0.0.1:8080/?example'
ffmpeg -i ui.png -vf "crop=1400:1450:0:0" docs/demo/ui.png      # keep the top part
```
`--virtual-time-budget` waits for the page's own requests, so the practice set is in the picture.

## Demo video
- Record: OBS (Snipping Tool's recorder saves nothing over AnyDesk). Click "Load example", not typing, then Analyze.
- Check frames: `ffmpeg -i in.mp4 -vf "fps=1/4,scale=640:-1,tile=3x3" sheet_%d.png`, then look at the sheets.
- Edit (cut a stretch, crop to the page, drop audio, ~2 MB):
  ```bash
  ffmpeg -i in.mp4 -filter_complex "[0:v]trim=0:19.4,setpts=PTS-STARTPTS[a];[0:v]trim=23.7:41.8,setpts=PTS-STARTPTS[b];\
  [a][b]concat=n=2:v=1:a=0,crop=1904:912:0:88,scale=1280:-2,fps=30[v]" -map "[v]" -an \
    -c:v libx264 -preset slow -crf 24 -pix_fmt yuv420p -movflags +faststart demo.mp4
  ```
  crop = width:height:x:y. y=88 skips the browser tabs and address bar; height 912 stops above the taskbar.
- Publish: drag the mp4 into a GitHub issue comment box (do not submit), copy the `user-attachments/assets/...`
  link, put it on its own line in the README. GitHub only plays videos uploaded this way (not repo files).
  The bare link 404s when logged out; the rendered README hands visitors a signed url (checked with the
  `application/vnd.github.html` README API).
