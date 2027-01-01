# sdhasher: selective disclosure hasher

Turn a whole folder of files into **one SHA-256 hash** that you can share today,
without revealing anything about the files. Later, whenever *you* choose,
reveal files **one at a time, or all at once** (your choice), and anyone can
check that each one was part of that original hash.

📺 Video: [Share a SHA-256 Hash Now, Reveal the File Later | Selective Disclosure](https://www.youtube.com/watch?v=N0CXSl-v5uM)

- One small Python script: `sdhasher.py`
- Nothing to install: it uses only Python's built-in libraries
- Uses SHA-256 and plain text files you can open in Notepad

## What you need

Python 3. To check that it's installed:

```
py --version          (Windows)
python3 --version     (macOS / Linux)
```

The examples below use `py`. On macOS or Linux, type `python3` instead.

## Try it

Put a few files in a folder, for example `my-files`, then run:

```
py sdhasher.py create my-files -o my-proof
```

Real output:

```
Files:         3
Lines:         6
Private:       my-proof\details_list.txt
Shareable:     my-proof\hash_list.txt
Publish:       my-proof\hashset_hash.txt
hashset_hash:  1678cdecff29cecab37f3b763917b513ab008525f8b868bc3c62b7fe862d3833
```

Your hashes will be different, even for the same files, because every run
uses a new random secret (see below).

## The three files

| File | What it is | Who sees it |
|------|------------|-------------|
| `hashset_hash.txt` | The one hash that stands for everything (the video calls it the **root hash**). | **Share it now**, anywhere you like. |
| `hash_list.txt` | One hash per line. Its SHA-256 *is* the hashset_hash. | Share when you're ready. It reveals how many lines there are, nothing more. |
| `details_list.txt` | One detail line per entry, plus your seed. | **Keep private** and backed up. You reveal lines from it, a few or all, when you choose. |

> **Don't lose `details_list.txt`.** Without it, you can't reveal anything later.
> Also keep your original files unchanged. If a file changes, its hash changes,
> and it will no longer match.

## What's in a detail line

Here's one real line from `details_list.txt`:

```
347bba43408d5218931e891f87ee9da6da13cfbd776af933a1e0b13513316c33: 9a52d9faf684bbded4a0c67e42717ca7d00734c224b3615146464033e845b27c 20261227-235942 3e23e8160039594a33894f6564e1b1348bbd7a0088d42c4acb73eeaed59c009d file2.txt
```

Reading left to right:

1. **`347bba43…6c33:`** is the SHA-256 of everything after the `: `. This is the
   value that appears in `hash_list.txt`.
2. **`9a52d9fa…b27c`** is a secret, different for every line.
3. **`20261227-235942`** is the file's last-modified time in UTC (2026-12-27 23:59:42),
   as your computer reported it.
4. **`3e23e816…009d`** is the SHA-256 of the file's contents.
5. **`file2.txt`** is the file's name.

### Why a secret on every line?

Anyone can compute the SHA-256 of a short or common file, like a file containing
just `b`. Without a secret, someone could guess the contents of your files just by
comparing hashes. The secret on each line stops that: a line's hash can't be
recreated or guessed until you reveal that line.

The secrets all come from one **seed**, which is saved at the top of
`details_list.txt` (`seed: …`). By default, a long random seed is created. If
you pick your own with `--seed`, make it long and hard to guess, because a weak
seed weakens the secrets.

### Why two lines per file?

Each file gets two lines: one with its folder path (like `photos\file2.txt`) and
one with just its name (`file2.txt`). When you reveal a file, you choose
whether to show where it was kept or only its name. For files at the top of
the folder, both lines show the same name.

## Sharing over time

1. **Today:** share `hashset_hash.txt`, or just the hash in it. Email it to a
   friend, post it, or store it somewhere that keeps a dated, public record.
2. **Later (optional):** share `hash_list.txt`. Anyone can check that its SHA-256
   equals the hash you shared.
3. **Whenever you choose:** reveal one detail line or more, and if you like, the
   files themselves. Whatever you don't reveal stays private.

## Checking a revealed line

Anyone with `hash_list.txt` can check a revealed line. Paste it in quotes:

```
py sdhasher.py verify "347bba43408d5218931e891f87ee9da6da13cfbd776af933a1e0b13513316c33: 9a52d9faf684bbded4a0c67e42717ca7d00734c224b3615146464033e845b27c 20261227-235942 3e23e8160039594a33894f6564e1b1348bbd7a0088d42c4acb73eeaed59c009d file2.txt" my-proof\hash_list.txt --file my-files\file2.txt
```

Real output:

```
hashset_hash of my-proof\hash_list.txt:
  1678cdecff29cecab37f3b763917b513ab008525f8b868bc3c62b7fe862d3833
  (compare this to the hashset_hash that was published)

Total files:          1
Files matched:        1
Files mismatched:     0
Total lines:          1
Lines matched:        1
Lines mismatched:     0

RESULT: [OK] Success! It all checks out.
  Detail line:    [OK] unchanged, and part of this hash list
  Physical file:  [OK] my-files\file2.txt is an exact match
```

The `RESULT` at the bottom sums it up in plain English. (It was added after the
video was recorded. Everything above it is the same as in the video.)

What it checks:

- The `hash_list.txt` hash shown at the top matches the hash that was shared.
- The line's own hash is correct: nothing in the line was changed.
- That hash is in `hash_list.txt`, so the line was part of the original set.
- With `--file`: the file's SHA-256 matches the one in the line. Without
  `--file`, the result says the physical file was not checked.

More options:

- Instead of one pasted line, you can give a text file of detail lines, even the
  whole `details_list.txt`. Any line that isn't a detail line, like the `seed:`
  line, is ignored.
- Add `-v` to see every check for every line. Lines that fail are always shown.

## What this does and doesn't show

**It does show** that someone had these exact files, with these exact contents
and names, by the time the hash was shared. Once the hash is out,
no one can swap, add, remove or reorder anything without the hashes no longer
matching.

**It doesn't show, by itself:**

- **When.** The date comes from *where* the hash was shared, such as a dated
  email, a bank record or a public post. It doesn't come from the hash.
- **Who had or created the files.** That depends on the context: who shared the hash,
  what the files say, and when.
- **The real modified time.** The time in each line is whatever the computer
  reported. It's recorded, not proven.

## Following along with the video

The `video-tutorial-examples` folder has the finished files for each step, so
you can compare them with yours:

| Folder | What it shows |
|--------|---------------|
| `01-starting-files` | Three one-letter files and a hash list made by hand |
| `02-swap-lines` | Two lines of the list swapped |
| `03-delete-line` | One line removed |
| `04-add-line` | A fourth file added |
| `05-change-one-character` | `b` changed to `B` in `file2.txt` |
| `06-rename-file-in-list` | A file renamed in the list (an extra, not in the video) |
| `07-sdhasher-hashset` | The files used with `sdhasher.py`, and the expected results |

Each change gives the list a completely different hash. To see it, run
`Get-FileHash .\hash_list_manual.txt` in PowerShell in folders 01 to 06.

### Get the same hashes as the video

sdhasher records each file's modified time, and a git clone gives files new
times. To match the video, set the times first. In Windows PowerShell, starting
in the `sdhasher` folder:

```
cd video-tutorial-examples\07-sdhasher-hashset
py ..\..\set-tutorial-07-file-times.py
py ..\..\sdhasher.py create .\my-files\ -o .\hashset --seed 0
```

The `hashset_hash` should be:

```
d725d9fbf180dc24fa59fb55bd5410eedc2c52851e1d074f40ac723c636ff28e
```

If yours is different, compare your `hashset` folder with `hashset-expected`.

> **Use `--seed 0` only for this tutorial.** Anyone can guess it, so it protects
> nothing. For real files, leave `--seed` out and sdhasher creates a strong
> random seed for you.

If you type the files yourself: `file1.txt`, `file2.txt` and `file3.txt` hold one
letter each, with no Enter after it. `hash_list_manual.txt` does end with Enter.

## Small details

- Hashes are lowercase hex.
- Every line in the output files ends with a Windows-style line break (CRLF),
  including the last line, on every operating system. One missing line break
  gives a completely different hash.
- Files and folders whose names start with `.` are skipped.
- `.gitattributes` tells git to leave the tutorial files' line breaks alone, so
  their hashes stay the same on every computer.

## License

MIT. See [LICENSE](LICENSE).
