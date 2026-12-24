"""Conformance tests SFT-730 to SFT-734 and SFT-782: writing, crashed files and repair (SPEC.md section 12).

The Pass text of each test is in recording-files/conformance.md. A test gets the reader or the writer from a
fixture, so it fails with one line until the implementation exists (decision G21H).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

import checks
import checks_capture
import checks_info
import checks_media
import checks_timing

HERE = Path(__file__).resolve().parent

# The child process of SFT-730. It records the take of `record_take` and writes one line after the
# take starts and after each write call, then waits for one byte on standard input. The test sends the
# byte for each step but the last one that it wants, and then kills the child: the kill point is exact.
# The child imports the Python adapter of SKELLYSPECS_ADAPTER (conftest.py), with the sys.path of the
# test process. The test runs the child only after the adapter worked in the test process.
CHILD = """
import importlib, os, pathlib, sys
sys.path[:0] = sys.argv[2].split(os.pathsep)
adapter = importlib.import_module(os.environ["SKELLYSPECS_ADAPTER"])
from checks_capture import microphone, record_take
record_take(adapter, pathlib.Path(sys.argv[1]), audio=microphone(), after=lambda: (print("step", flush=True), sys.stdin.buffer.read(1)))
"""
KILL_POINTS = 50  # the take has 1 + 2 * 12 + 25 = 50 steps before `close`


def test_sft_730_whole_files_and_live_files(writer, tmp_path):
    """SFT-730 Writer: whole files and live files. This is the part of the writer of the test adapter.

    Checks: SFF-786, SFF-787, SFF-788, SFF-789.
    The check of the forced write to disk is provisional (test_sft_730_fsync_provisional).
    """
    # A take with no kill: each whole file is replaced in one rename, while the writer holds the lock.
    folder, events = tmp_path / "take", []
    checks_capture.record_take(writer, folder, audio=checks_capture.microphone(), trace=checks_capture.trace(events))
    checks_capture.check_whole_writes_hold_lock(events, [checks.MANIFEST, "synthetic_take_info.json"])
    assert (folder / checks.LOCK).is_file() and (folder / checks.LOCK).stat().st_size == 0, "the lock is on the empty file"
    assert not list(folder.rglob("*.tmp"))
    live = {f"{checks.MEDIA}/{path.name}" for path in (folder / checks.MEDIA).iterdir()}
    assert not [event for event in events if event[0] == "replace" and event[1] in live], "a live file is written by appends only"

    # A kill at 50 points of a take.
    for point in range(1, KILL_POINTS + 1):
        killed = tmp_path / f"killed_{point}"
        process = subprocess.Popen(  # noqa: S603
            [sys.executable, "-c", CHILD, str(killed), os.pathsep.join([str(HERE), *sys.path])],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            for step in range(point):
                line = process.stdout.readline()
                assert line, f"the writer ran to kill point {point}: {process.stderr.read().decode()[-500:]}"
                if step < point - 1:
                    process.stdin.write(b"x")
                    process.stdin.flush()
        finally:
            process.kill()
            process.wait()
            for pipe in (process.stdin, process.stdout, process.stderr):
                pipe.close()
        checks_capture.check_killed_folder(killed)
        # After a kill, the lock files that no process holds do not stop the next writer.
        assert (killed / checks.LOCK).is_file()
        _hold_lock(killed / checks.RECORDING_LOCK, wait=10.0)()
        writer.repair_take(killed, writer=checks.REPAIR_WRITER)
        assert checks.load_json(killed / checks.MANIFEST)["state"] == "finished", f"kill point {point}"


def _hold_lock(path: Path, shared: bool = False, wait: float = 0.0):
    """Take the lock of SFF-789 (exclusive) or the shared lock of SFF-909 for this OS on `path`.

    Return a function that releases it. Raise OSError when another handle holds the lock for `wait` seconds.
    """
    end = time.monotonic() + wait
    while True:
        handle = open(path, "r+b")  # noqa: SIM115
        try:
            _lock(handle, shared)
            return handle.close  # a close of the only handle releases the lock
        except OSError:
            handle.close()
            if time.monotonic() >= end:
                raise
            time.sleep(0.05)


def _lock(handle, shared: bool) -> None:
    if sys.platform != "win32":
        import fcntl

        fcntl.flock(handle, (fcntl.LOCK_SH if shared else fcntl.LOCK_EX) | fcntl.LOCK_NB)
    elif not shared:
        import msvcrt

        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)  # `LockFile` of byte 0, for 1 byte
    else:
        import ctypes
        import msvcrt

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        fail_immediately, overlapped = 1, (ctypes.c_uint64 * 4)()  # an OVERLAPPED of zeros: offset 0
        if not kernel32.LockFileEx(ctypes.c_void_p(msvcrt.get_osfhandle(handle.fileno())), fail_immediately, 0, 1, 0, overlapped):
            raise ctypes.WinError(ctypes.get_last_error())


def test_sft_730_lock_form(writer, tmp_path):
    """SFT-730, the form of the lock: while the test holds it, the writer does not replace the manifest. Checks: SFF-789.

    The writer can wait for the lock or refuse the write. The test accepts both.
    """
    folder = tmp_path / "take"
    take = writer.TakeWriter(folder, "synthetic_take", [checks_capture.camera(0)], None, writer=checks.WRITER)
    take.write_frame(0, checks_capture.jpeg(0), take.take_start_host_ns + 33_333_333, source_frame_number=0)
    before = (folder / checks.MANIFEST).read_bytes()
    outcome = []

    def close() -> None:
        try:
            take.close()
            outcome.append(None)
        except Exception as error:  # noqa: BLE001  a refusal of the write is allowed
            outcome.append(error)

    release = _hold_lock(folder / checks.LOCK)
    thread = threading.Thread(target=close, daemon=True)
    try:
        thread.start()
        thread.join(1.0)
        assert (folder / checks.MANIFEST).read_bytes() == before, "no replace of the manifest while the test holds the lock"
    finally:
        release()
    thread.join(30.0)
    assert not thread.is_alive() and len(outcome) == 1
    if outcome[0] is None:
        assert checks.load_json(folder / checks.MANIFEST)["state"] == "finished"


@pytest.mark.parametrize(
    "released",
    [True, pytest.param(False, marks=pytest.mark.skipif(sys.platform != "win32", reason="an open file stops a rename only on Windows"))],
    ids=["released", "not_released"],
)
def test_sft_730_rename_retry(writer, tmp_path, released):
    """SFT-730, the rename of a whole file that another program holds open. Checks: SFF-786."""
    folder = tmp_path / "take"
    take = writer.TakeWriter(folder, "synthetic_take", [checks_capture.camera(0)], None, writer=checks.WRITER)
    take.write_frame(0, checks_capture.jpeg(0), take.take_start_host_ns + 33_333_333, source_frame_number=0)
    before, outcome = (folder / checks.MANIFEST).read_bytes(), []

    def close() -> None:
        try:
            take.close()
            outcome.append(None)
        except Exception as error:  # noqa: BLE001  the writer reports the failed rename
            outcome.append(error)

    thread = threading.Thread(target=close, daemon=True)
    with open(folder / checks.MANIFEST, "rb"):
        thread.start()
        thread.join(1.0 if released else 60.0)
    thread.join(60.0)
    assert not thread.is_alive() and len(outcome) == 1
    if released:
        assert outcome == [None] and checks.load_json(folder / checks.MANIFEST)["state"] == "finished"
    else:
        assert outcome != [None], "the writer reports an error"
        assert (folder / checks.MANIFEST).read_bytes() == before
    assert not list(folder.rglob("*.tmp"))


@pytest.mark.provisional("the measurement of the cost of fsync (SFF-788)")
def test_sft_730_fsync_provisional(writer, tmp_path):
    """SFT-730, the provisional check: a writer forces each live file to disk about once a second. Checks: SFF-788."""
    events = []
    checks_capture.record_take(writer, tmp_path / "take", audio=checks_capture.microphone(), trace=checks_capture.trace(events))
    assert [event for event in events if event[0] == "fsync"]


@pytest.mark.external("freemocap")
def test_sft_730_external():
    """SFT-730, the external sentences. Checks: SFF-786, SFF-789.

    A kill during freemocap processing. freemocap holds `.processing.lock` while it writes a folder
    file whole. freemocap appends to the journal without the lock.
    """


@pytest.mark.parametrize("case", checks.G5_CASES)
def test_sft_731_stray_temporary_files(reader, golden_or_skip, case):
    """SFT-731 Reader: stray temporary files. Checks: SFF-790."""
    folder = golden_or_skip("G05", case)
    assert list(folder.glob("*.tmp")), "the golden case has a `.tmp` manifest"
    found = checks.read_bytes("full", reader, None, folder)
    assert b".tmp" not in found, "the `.tmp` manifest is in no list of the result"
    assert json.loads(found)["folder_warnings"].count("stray_tmp") == 1


@pytest.mark.parametrize("target", [*(f"G05/{case}" for case in checks.G5_CASES), "G01/take", "G06/repaired"])
def test_sft_732_unfinished_files(reader, golden_or_skip, target):
    """SFT-732 Reader: unfinished files. Checks: SFF-791, SFF-792.

    `torn_bytes` is compared with the sum of SFF-791, from parsers that do not use the test adapter.
    """
    folder = golden_or_skip(*target.split("/"))
    take = checks.the_take(checks.read(reader, folder, records=True))
    assert take["files"]
    for item in take["files"]:
        sidecar = checks_timing.read_sidecar(checks.sidecar_path(folder, item["name"]))
        if not target.startswith("G05"):
            assert sidecar.finished and item["torn_bytes"] == 0, "`torn_bytes` is 0 for a finished and for a repaired pair"
            continue
        assert item["state"] in ("unfinished", "damaged")
        assert item["rows"] == len(sidecar.rows), "the file reads to its last complete record"
        assert item["torn_bytes"] == checks_media.torn_bytes_of_pair(folder / item["name"])
        if item["kind"] == "audio":  # SFF-792: only the blocks whose every sample is in a complete fragment
            assert len(item["records"]) == checks_media.audio_whole_blocks(folder / item["name"]) < item["rows"]
    if target == "G05/audio_torn_fragment":
        audio = folder / checks.audio_of(take)["name"]
        assert audio.stat().st_size > checks_media.media_complete_end(audio), "the golden audio file has a torn fragment"
        details = reader.audio_details(folder, checks.audio_of(take)["name"])
        assert details["usable_samples"] == checks_media.audio_usable_samples(audio), "the torn audio fragment is ignored"


def _repair(writer, folder: Path, events: list | None = None) -> None:
    writer.repair_take(folder, writer=checks.REPAIR_WRITER, trace=checks_capture.trace([] if events is None else events))


VECTORS_733 = [
    *(f"reads_in_place:{case}" for case in checks.G5_CASES),
    *(f"repair:{case}" for case in checks.G5_CASES),
    "no_manifest",
    "interrupted_repair_reads",
    "repair_of_interrupted_repair",
    "stopped_in_end_pass",
]


def _stopped_in_end_pass(variant) -> Path:
    """A copy of G6 `repaired` with the manifest of `interrupted_repair` and no `# end` line in its last sidecar."""
    folder = variant("G06", "repaired")
    (folder / checks.MANIFEST).write_bytes((checks.GOLDEN / "G06" / "interrupted_repair" / checks.MANIFEST).read_bytes())
    last = checks.media_files(folder, ".csv")[-1]
    kept, end = last.read_bytes().rstrip(b"\n").rsplit(b"\n", 1)
    assert end.startswith(b"# end "), "the last line of a repaired sidecar is its `# end` line"
    last.write_bytes(kept + b"\n")
    return folder


@pytest.mark.parametrize("vector", VECTORS_733)
def test_sft_733_repair(writer, reader, golden_or_skip, variant, vector):
    """SFT-733 Writer: repair. This is the part that needs no user.

    Checks: SFF-793, SFF-794, SFF-795, SFF-796, SFF-797, SFF-798.
    The check of the repaired camera file is provisional (test_sft_733_camera_file_provisional).
    """
    vector, _, case = vector.partition(":")
    if vector == "reads_in_place":
        folder = variant("G05", case)
        before = checks.snapshot(folder)
        take = checks.the_take(checks.read(reader, folder, records=True))
        assert all(item["state"] in ("unfinished", "damaged") for item in take["files"]), "the reader reads the files in place"
        assert checks.snapshot(folder) == before
    elif vector == "repair":
        original, folder, events = golden_or_skip("G05", case), variant("G05", case), []
        old = checks.load_json(folder / checks.MANIFEST)
        _repair(writer, folder, events)
        checks_capture.check_repaired_files(folder, original)
        take = checks.the_take(checks.read(reader, folder))
        assert [item["state"] for item in take["files"]] == ["repaired"] * len(take["files"]), "the reader reports `repaired`"
        new = checks_capture.check_manifest(folder)  # the summary has the values of the repaired files
        assert new["state"] == "finished" and new["writer"] == checks.REPAIR_WRITER
        for sidecar in checks_timing.sidecars_by_position(folder):
            # `source` is the program that ran the repair (SFF-793): checks.REPAIR_WRITER is skellycam.
            gap = {"code": "camera_gap", "source": "skellycam", "camera_key": sidecar.header["camera_key"]}
            has = any(gap.items() <= item.items() for item in new["warnings"])
            assert has == (int(sidecar.lines("end")[0]["gaps"]) > 0), "`camera_gap` for a repaired video sidecar with gaps"
        assert all(item in new["warnings"] for item in old["warnings"])
        same = [key for key in checks_info.MANIFEST_MEMBERS if key not in ("state", "writer", "summary", "warnings")]
        assert {key: new[key] for key in same} == {key: old[key] for key in same}, "no other member changes"
        # The repair writes the manifest after the media files and the sidecars, while it holds the lock.
        # A media file or a sidecar may be changed by a rename: the Pass text does not forbid it.
        whole = [event for event in events if not (event[0] == "replace" and event[1].startswith(checks.MEDIA + "/"))]
        checks_capture.check_whole_writes_hold_lock(whole, [checks.MANIFEST])
        replaced = max(i for i, event in enumerate(events) if event == ("replace", checks.MANIFEST))
        written = [i for i, (_, path) in enumerate(events) if path.startswith(checks.MEDIA + "/")]
        assert written and all(i < replaced for i in written), "the repair calls the trace for its media files and sidecars, before the manifest"
        # The repair cuts every media file before it writes a sidecar (ADR-E68K item 3).
        # The trace does not show a cut and an append of a sidecar as two kinds, so the order of
        # steps 2 and 3 is checked only on G6 `interrupted_repair` (test_sft_733_check_on_golden).
        changes = [(i, path) for i, (event, path) in enumerate(events) if path.startswith(checks.MEDIA + "/") and event not in ("read", "fsync")]
        media = [i for i, path in changes if not path.endswith(".csv")]
        sidecars = [i for i, path in changes if path.endswith(".csv")]
        assert media and sidecars and max(media) < min(sidecars), "each media file is cut before the first write to a sidecar"
    elif vector == "no_manifest":
        folder = variant("G05", "audio_torn_fragment")
        (folder / checks.MANIFEST).unlink()
        _repair(writer, folder)
        assert not (folder / checks.MANIFEST).exists(), "a copy of G5 with no manifest gets no manifest from the repair"
        assert all(checks_timing.read_sidecar(path).repaired for path in checks.media_files(folder, ".csv"))
    elif vector == "interrupted_repair_reads":
        folder = golden_or_skip("G06", "interrupted_repair")
        take = checks.the_take(checks.read(reader, folder))
        for item in take["files"]:
            assert item["state"] == "unfinished" and item["fit"] is False and "missing_fit" in item["warnings"]
        assert checks.load_json(folder / checks.MANIFEST)["state"] == "recording", "`state` of the manifest is `recording`"
    elif vector == "stopped_in_end_pass":  # some sidecars repaired, the others unfinished (ADR-158N item 12)
        first, second = variant("G05", "audio_torn_fragment"), _stopped_in_end_pass(variant)
        last = checks.media_files(second, ".csv")[-1].name
        states = {Path(item["name"]).with_suffix(".csv").name: item["state"] for item in checks.the_take(checks.read(reader, second))["files"]}
        assert states == {name: "unfinished" if name == last else "repaired" for name in states}
        assert checks.load_json(second / checks.MANIFEST)["state"] == "recording"
        _repair(writer, first)
        _repair(writer, second)
        files = [{name: checks_capture.strip_cut_bytes((folder / name).read_bytes()) for name in checks.snapshot(folder) if not name.endswith(".tmp")} for folder in (first, second)]
        assert files[0] == files[1], "a new repair finishes the rest: the files of the repair of G5, except for the two cut counts"
    else:
        first, second = variant("G05", "audio_torn_fragment"), variant("G06", "interrupted_repair")
        _repair(writer, first)
        _repair(writer, second)
        files = [{name: checks_capture.strip_cut_bytes((folder / name).read_bytes()) for name in checks.snapshot(folder) if not name.endswith(".tmp")} for folder in (first, second)]
        assert files[0] == files[1], "a repair of the interrupted repair gives the same files, except for the two cut counts"


def test_sft_733_check_on_golden(golden_or_skip):
    """SFT-733, the checks that G5 and G6 show with no repair run. Checks: SFF-793, SFF-794, SFF-795, SFF-796, SFF-798."""
    before = golden_or_skip("G05", "audio_torn_fragment")
    repaired, interrupted = golden_or_skip("G06", "repaired"), golden_or_skip("G06", "interrupted_repair")
    checks_capture.check_repaired_files(repaired, before)
    assert checks_capture.check_manifest(repaired)["state"] == "finished"
    assert checks.load_json(interrupted / checks.MANIFEST)["state"] == "recording"
    for path in checks.media_files(interrupted, ".csv"):
        assert not checks_timing.read_sidecar(path).finished, "each sidecar of the interrupted repair has no `# end` line last"
    assert any(b"# repair " in path.read_bytes() for path in checks.media_files(interrupted, ".csv"))
    # A repair cuts every media file, then every sidecar, then writes the footer lines (ADR-E68K
    # item 3). The repair stopped in the footer lines, so each cut is done.
    for path in checks.media_files(interrupted, ".mkv") + checks.media_files(interrupted, ".m4a"):
        assert path.read_bytes() == (repaired / checks.MEDIA / path.name).read_bytes(), f"{path.name} is cut"
    for path in checks.media_files(interrupted, ".csv"):
        cut, done = checks_timing.read_sidecar(path), checks_timing.read_sidecar(repaired / checks.MEDIA / path.name)
        assert cut.data[: cut.rows_end] == done.data[: done.rows_end], f"{path.name} is cut"


@pytest.mark.provisional("desk test DT-R1 (SFF-797)")
@pytest.mark.parametrize("case", checks.G5_CASES)
def test_sft_733_camera_file_provisional(writer, golden_or_skip, variant, case):
    """SFT-733, the provisional check: the repaired camera file. Checks: SFF-794, SFF-797.

    The file keeps the complete blocks that have a row in the repaired sidecar, and no other block, so
    rows = blocks. It is the old file cut after the last of these blocks: the repair writes no normal end.
    """
    original, folder = golden_or_skip("G05", case), variant("G05", case)
    _repair(writer, folder)
    for path in checks.media_files(folder, ".mkv"):
        old, new = (original / checks.MEDIA / path.name).read_bytes(), path.read_bytes()
        rows = len(checks_timing.read_sidecar(path.with_suffix(".csv")).rows)
        blocks = checks_media.parse_mkv(old).blocks
        assert 0 < rows <= len(blocks) and new == old[: blocks[rows - 1].end], "the file is cut after the block of its last row"
        assert len(checks_media.parse_mkv(new).blocks) == rows


def test_sft_733_missing_rows_with_no_block(writer, reader, variant, expected):
    """SFT-733, the repair keeps the `missing` rows with no block (ADR-6AT7 item 2). Checks: SFF-795.

    The input is a copy of G18 whose sidecar of camera 2 has no `# repair` line and no `# end` line,
    and whose manifest has `state` `recording`.
    """
    folder = variant("G18")
    manifest = checks.load_json(folder / checks.MANIFEST)
    manifest["state"] = "recording"
    checks.write_json(folder / checks.MANIFEST, manifest)
    camera = manifest["cameras"][2]
    timing, video = folder / camera["timing"], folder / camera["video"]
    sidecar, media = checks_timing.read_sidecar(timing), video.read_bytes()
    timing.write_bytes(sidecar.data[: sidecar.rows_end])
    _repair(writer, folder)
    repaired = checks_timing.read_sidecar(timing)
    assert repaired.repaired and repaired.row_lines == sidecar.row_lines, "the repair keeps each row"
    assert video.read_bytes() == media, "the repair changes no byte of the camera file"
    item = checks.cameras_of(checks.the_take(checks.read(reader, folder, records=True)))[2]
    want = checks.cameras_of(checks.the_take(json.loads(expected("G18", "take", "full"))))[2]
    assert (item["state"], item["rows"]) == ("repaired", want["rows"])
    assert [record[:4] for record in item["records"]] == [record[:4] for record in want["records"]]


@pytest.mark.external("user")
def test_sft_733_external():
    """SFT-733, the external sentences. Checks: SFF-793.

    The program asks the question before it repairs, also at start-up. skellycam asks about its own
    take. freemocap asks one time for the take. Nothing changes before the user agrees.
    """


@pytest.mark.parametrize("case", [f"{name}/{case}" for name, case in checks.golden_cases()])
def test_sft_734_reader_changes_nothing(reader, variant, case):
    """SFT-734 Reader: the reader changes nothing, for each case of each golden folder that is built. Checks: SFF-799.

    The reader reads a copy that keeps the modification times, so a fault cannot change a golden file.
    """
    folder = variant(*case.split("/"))
    before = checks.snapshot(folder)
    for scope in ("full", "player"):
        checks.read_bytes(scope, reader, None, folder)
    assert checks.snapshot(folder) == before


# A child process of SFT-782: a writer process that holds the shared lock until the test kills it.
LOCK_CHILD = """
import sys, time
sys.path.insert(0, sys.argv[2])
import test_s12_crash_repair as t
release = t._hold_lock(t.Path(sys.argv[1]), shared=True)
print("held", flush=True)
time.sleep(600)
"""


def test_sft_782_lock_form(tmp_path):
    """SFT-782, the form of the lock on this OS. It needs no test adapter. Checks: SFF-909."""
    path = tmp_path / checks.RECORDING_LOCK
    path.touch()
    command = [sys.executable, "-c", LOCK_CHILD, str(path), str(HERE)]
    children = [subprocess.Popen(command, stdout=subprocess.PIPE) for _ in range(2)]  # noqa: S603
    try:
        assert [child.stdout.readline().strip() for child in children] == [b"held", b"held"], "two processes hold the shared lock"
        for child in children:
            with pytest.raises(OSError):
                _hold_lock(path)
            child.kill()
            child.wait()
        release = _hold_lock(path, wait=10.0)  # the OS releases the lock of a killed process
        with pytest.raises(OSError):
            _hold_lock(path, shared=True)
        release()
        _hold_lock(path, shared=True)()
    finally:
        for child in children:
            child.kill()
            child.wait()
            child.stdout.close()


def test_sft_782_writer_and_repair(writer, tmp_path):
    """SFT-782 Writer: a recording and a repair exclude each other. Checks: SFF-793, SFF-909."""
    folder = tmp_path / "take"
    take = writer.TakeWriter(folder, "synthetic_take", [checks_capture.camera(0)], None, writer=checks.WRITER)
    lock = folder / checks.RECORDING_LOCK
    assert lock.stat().st_size == 0
    take.write_frame(0, checks_capture.jpeg(0), take.take_start_host_ns + 33_333_333, source_frame_number=0)
    with pytest.raises(OSError):
        _hold_lock(lock)
    before = (folder / checks.MANIFEST).read_bytes()
    with pytest.raises((OSError, ValueError)):
        writer.repair_take(folder, writer=checks.REPAIR_WRITER)
    assert (folder / checks.MANIFEST).read_bytes() == before, "the refused repair changes nothing"
    take.write_frame(0, checks_capture.jpeg(1), take.take_start_host_ns + 66_666_666, source_frame_number=1)
    take.close()
    (sidecar,) = checks_timing.sidecars_by_position(folder)
    assert sidecar.finished and not sidecar.repaired and len(sidecar.rows) == 2
    _hold_lock(lock)()

    held = tmp_path / "held"
    held.mkdir()
    (held / checks.RECORDING_LOCK).touch()
    release = _hold_lock(held / checks.RECORDING_LOCK)
    try:
        with pytest.raises((OSError, ValueError)):
            writer.TakeWriter(held, "synthetic_take", [checks_capture.camera(0)], None, writer=checks.WRITER)
        assert [path.name for path in held.iterdir()] == [checks.RECORDING_LOCK], "the writer that refuses to start writes nothing"
    finally:
        release()


@pytest.mark.parametrize("impl", checks.IMPLS)
def test_sft_782_reader(reader, js_reader, variant, expected, tmp_path, impl):
    """SFT-782 Reader: the reader ignores the lock files. Checks: SFF-909."""
    folder = variant("G01")
    (folder / checks.RECORDING_LOCK).touch()
    assert checks.read_bytes(impl, reader, js_reader, folder) == expected("G01", "take", checks.scope_of(impl))
    only_locks = tmp_path / "only_locks"
    only_locks.mkdir()
    for name in (checks.RECORDING_LOCK, checks.LOCK):
        (only_locks / name).touch()
    result = json.loads(checks.read_bytes(impl, reader, js_reader, only_locks))
    assert (result["folder_state"], result["other_files"]) == ("empty", [])
