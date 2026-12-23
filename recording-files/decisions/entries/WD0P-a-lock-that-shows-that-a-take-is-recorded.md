# WD0P — A lock that shows that a take is recorded

**Status:** absorbed into [`SPEC.md#section-12-continued-the-lock-of-the-recording`](../../SPEC.md#section-12-continued-the-lock-of-the-recording), [`SPEC.md#12-writing-crashed-files-and-repair`](../../SPEC.md#12-writing-crashed-files-and-repair), [`SPEC.md#23-the-reader-result`](../../SPEC.md#23-the-reader-result), 2026-12-23 (on `main`; was accepted, 2026-12-23 (user: approved the changes of the review of 2026-12-23)).

## Decision

1. The take folder has a new empty file, `.recording.lock`. Each process that writes a file of the take
   during the recording holds a shared lock on it from before its first write to after its last write.
   The process that starts the take makes the file and takes its lock before each other write of the
   take, and holds it until it wrote the manifest with `state` `finished` (SFF-909). It also releases the
   lock when it ends the take and the manifest stays `recording`. Else no program could repair that take
   while the app runs.
2. A repair holds the exclusive lock. A program asks the question of SFF-793, and repairs, only when it
   can take that lock.
3. An absent file means that no program records the take. A program makes the file only after the user
   agrees to the repair.
4. A reader ignores the file. A folder that holds only `.recording.lock` and `.processing.lock` is
   `empty`.
5. `.processing.lock` (SFF-789) does not change.
6. The change needs no new pre-release number. It is an internal draft change (SFF-710).

## Reason

- A take that is recorded now has the manifest `state` `recording` and unfinished files. A crashed take
  has the same marks. So a second program could offer a repair, and cut the files of a live take.
- A take has two or more writer processes: the main process and one for each camera. When the main
  process is killed, a camera process can write for some more seconds. One exclusive lock of the main
  process is then free too early. A shared lock of each process is not.
- The OS releases a lock when its process ends. So there is no stale lock and no timeout.

## Consequences

- skellycam takes the shared lock in each writer process, and the exclusive lock in its repair.
  freemocap takes the shared lock in the process that writes the journal, and the exclusive lock in its
  repair.
- Python has no function for a shared lock on Windows. A Python writer calls `LockFileEx` with `ctypes`.

## Evidence

The form of the lock ran on Windows 11 with Python 3.13, with the test
`test_sft_782_lock_form` of `recording-files/tests/conformance/test_s12_crash_repair.py`:

- Two processes hold the shared lock at the same time.
- `msvcrt.locking` cannot take the exclusive lock while one or two processes hold the shared lock.
- It can after the two processes are killed.
- A shared lock is refused while the exclusive lock is held.

The form for Linux and macOS (`flock`) did not run. The same test runs there. No program ran the parts
of SFT-782 that need a test adapter. They ran only against a small stand-in that is not kept.

## Alternatives rejected

- **An exclusive lock of the capture writer.** It does not cover the camera processes that write on
  after the main process is killed.
- **A longer hold of `.processing.lock`.** freemocap needs that lock for its whole-file writes while the
  take is recorded.
- **A process ID or a time stamp in a file.** Each needs a rule for a stale value.

## Open work

SFT-782 waits for the gate 2 look of the user: [open-work.md](../open-work.md).
