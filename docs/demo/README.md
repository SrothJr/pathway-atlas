# Demo

`posting.txt` is a **SYNTHETIC** job posting, written for this demo (not copied from any real posting).
The label lives here, not in the file, because every line of the posting is read as a requirement.
The web UI's "Load example" button uses the same text.

```bash
uv run pathway-atlas web                                                  # http://127.0.0.1:8080/?example
uv run pathway-atlas prep docs/demo/posting.txt --have "Python, Git"      # same workflow in the terminal
```

`ui.png`: screenshot of the web UI on this posting (headless Chrome, 2026-12-11).
