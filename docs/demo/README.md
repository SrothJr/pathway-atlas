# Demo

`posting.txt` is a **SYNTHETIC** job posting, written for this demo (not copied from any real posting).
The label lives here, not in the file, because every line of the posting is read as a requirement.

```bash
uv run pathway-atlas prep docs/demo/posting.txt --have "Python, Git" --questions 1
```
