# Spike E3.15 S1: what a document process costs, per operating system

**Throwaway.** It answers one question for task #705 (S1 of E3.15, D1880): on this computer, how long does a new
document process take until its document is open, and how much memory does it hold of its own? On Linux the answer is
measured (8–12 MB and 15–44 ms from a forkserver, `claudiaoffice-log/implementation-notes/e3-15-crash-isolation.md`).
macOS has a forkserver but no machine in CI; Windows has no forkserver at all, only spawn.

## What it measures

For each app (composes, computes, creates), and for each way of starting a process the system offers:

| Started by | Where | What the child does first |
|---|---|---|
| spawn | everywhere (the only way on Windows) | starts a new Python and imports the server and the apps itself |
| forkserver | Linux, macOS | is a fork of one process that imported them once |
| forkserver + `gc.freeze` | Linux, macOS | the same, with the garbage collector told to leave the shared objects alone (what the server will use) |

Each child opens a new, empty document in a hub of its own, runs a full garbage collection (the worst case for pages it
shares) and says it is ready. The spike reports the first start apart (it starts the forkserver too), the five starts
after it, and each child's **own memory** (USS: the pages only that process holds, which ending it gives back). Then
it starts 20 composes processes at once, to see that all of them come up, and how long that takes.

## Running it on a Mac (M1 or any other)

You need the checkout's usual tools: `git` and [uv](https://docs.astral.sh/uv/) (`brew install uv` if it is missing).

```bash
git fetch
git switch e3-15-spike-document-processes
uv sync
uv run --with psutil python spikes/e3-15-document-processes/spike.py
```

It takes three to five minutes. Leave the Mac on power and close what is busy, as the numbers are times. It prints a
table and writes `spikes/e3-15-document-processes/results/darwin-arm64-<date>.json`. Send me either: paste the table
into #705, or commit the file and push it to this branch.

**Memory on a Mac.** macOS lets psutil read a process's private memory (USS) only with root rights, even for a
child of one's own; the spike then asks the system for the process's physical footprint instead (what Activity Monitor
shows as Memory), which needs no rights and counts no shared page either. No `sudo` needed.

**What to look out for on a Mac.** macOS can kill a forked process that touches Apple's system libraries a parent had
loaded; Python's default there is spawn for that reason. If the forkserver rows say "error", or the terminal shows a
line such as `objc[…]: … may have been in progress in another thread when fork() was called`, that is the answer to
the question too: please copy that output into #705.

## Running it on Windows

GitHub runs it on `windows-latest` on every push to this branch (`.github/workflows/spike-document-processes.yml`),
twice: with Windows Defender as a person's Windows has it, and with the checkout excluded, as the CI does. The tables
are in the run's summary, the files in its artifact.

On your own Windows computer, from the repository's root in PowerShell:

```powershell
git fetch
git switch e3-15-spike-document-processes
uv sync
$env:SPIKE_LABEL = "own-pc"
uv run --with psutil python spikes/e3-15-document-processes/spike.py
```

What it does not measure on Windows: the installed `claudia-server.exe` (PyInstaller, D740). A frozen program loads
its modules from its own folder rather than from the checkout's virtual environment, which can be faster or slower;
that is a later step, if the numbers here make Windows document processes look possible at all.
