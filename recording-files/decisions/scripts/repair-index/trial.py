"""The trial of ADR-GAZ1: cut a camera file after n blocks, write its normal end, and compare the result with the cut file.

    python trial.py <folder for the results> <camera file>:<n> ...

It needs `ffmpeg` and `ffprobe` on the PATH. It is a trial, not a repair tool: it trusts its input.
"""

import struct
import subprocess
import sys
import zlib
from pathlib import Path

SEGMENT, SEEK, INFO, TRACKS, CLUSTER, CUES = 0x18538067, 0x114D9B74, 0x1549A966, 0x1654AE6B, 0x1F43B675, 0x1C53BB6B
VOID, CRC, DURATION, BLOCK, TIMESTAMP = 0xEC, 0xBF, 0x4489, 0xA3, 0xE7


def walk(data, at, end):
    """(identifier, start, place of the size, length of the size, start of the content, size or None) of each element."""
    while at < end:
        try:
            a = 9 - data[at].bit_length()
            b = 9 - data[at + a].bit_length()
        except IndexError:
            return
        size = int.from_bytes(data[at + a : at + a + b], "big") & ((1 << 7 * b) - 1)
        size = None if size == (1 << 7 * b) - 1 else size
        yield int.from_bytes(data[at : at + a], "big"), at, at + a, b, at + a + b, size
        if size is None:
            return
        at += a + b + size


def element(kind, content, length=0):
    length = length or next(n for n in range(1, 9) if len(content) < (1 << 7 * n) - 1)
    name = kind.to_bytes((kind.bit_length() + 7) // 8, "big")
    return name + (len(content) | 1 << 7 * length).to_bytes(length, "big") + content


def number(kind, value):
    return element(kind, value.to_bytes(max(1, (value.bit_length() + 7) // 8), "big"))


def fill(content, room):
    left = room - len(content)
    assert left == 0 or left >= 2, "no room"
    return content + (b"" if not left else element(VOID, bytes(left - 2)) if left < 128 else element(VOID, bytes(left - 3), 2))


def scan(data):
    segment = next(e for e in walk(data, 0, len(data)) if e[0] == SEGMENT)
    top, blocks = list(walk(data, segment[4], len(data))), []
    for cluster in top:
        if cluster[0] != CLUSTER:
            continue
        end, time = len(data) if cluster[5] is None else cluster[4] + cluster[5], 0
        for kind, _, _, _, content, size in walk(data, cluster[4], min(end, len(data))):
            if kind == TIMESTAMP:
                time = int.from_bytes(data[content : content + size], "big")
            if kind == BLOCK and content + size <= len(data):
                offset = struct.unpack(">h", data[content + 1 : content + 3])[0]
                blocks.append({"cluster": cluster, "cluster_end": end, "end": content + size, "ms": time + offset, "key": data[content + 3] >> 7})
    return segment, top, blocks


def repair(data, n, period_ms=100 / 3):
    segment, top, blocks = scan(data)
    base, kept = segment[4], blocks[:n]
    out = bytearray(data[: kept[-1]["end"]])
    cut_inside = kept[-1]["cluster_end"] != kept[-1]["end"]
    if cut_inside:
        _, _, at, length, content, _ = kept[-1]["cluster"]
        out[at : at + length] = (len(out) - content | 1 << 7 * length).to_bytes(length, "big")
        if out[content] == CRC:
            out[content + 2 : content + 6] = zlib.crc32(out[content + 6 :]).to_bytes(4, "little")
    cues = len(out) - base
    out += element(CUES, b"".join(
        element(0xBB, number(0xB3, b["ms"]) + element(0xB7, number(0xF7, 1) + number(0xF1, b["cluster"][1] - base))) for b in kept if b["key"]
    ))  # fmt: skip
    at, length = segment[2], segment[3]
    out[at : at + length] = (len(out) - base | 1 << 7 * length).to_bytes(length, "big")

    info, tracks = (next(e for e in top if e[0] == kind) for kind in (INFO, TRACKS))
    places = ((INFO, info[1] - base), (TRACKS, tracks[1] - base), (CUES, cues))
    table = element(SEEK, b"".join(element(0x4DBB, element(0x53AB, kind.to_bytes(4, "big")) + number(0x53AC, place)) for kind, place in places))
    before = [e for e in top if e[1] < info[1] and e[0] in (SEEK, VOID)]
    start, end = before[0][1], before[-1][4] + before[-1][5]
    out[start:end] = fill(table, end - start)

    parts = list(walk(data, info[4], info[4] + info[5]))
    place = next((e for e in parts if e[0] == DURATION), None) or next(e for e in parts if e[0] == VOID and e[4] + e[5] - e[1] >= 11)
    start, end = place[1], place[4] + place[5]
    out[start:end] = fill(element(DURATION, struct.pack(">d", kept[-1]["ms"] + period_ms)), end - start)
    if out[info[4]] == CRC:
        out[info[4] + 2 : info[4] + 6] = zlib.crc32(out[info[4] + 6 : info[4] + info[5]]).to_bytes(4, "little")
    return bytes(out), cut_inside


def checksums_are_correct(data):
    return all(
        zlib.crc32(data[e[4] + 6 : e[4] + e[5]]).to_bytes(4, "little") == data[e[4] + 2 : e[4] + 6]
        for e in scan(data)[1] if e[0] in (CLUSTER, INFO) and data[e[4]] == CRC
    )  # fmt: skip


def frames(path, *options):
    done = subprocess.run(["ffmpeg", "-v", "warning", *options, "-i", str(path), "-f", "framemd5", "-"], capture_output=True, text=True, check=True)
    return [line.split(",")[-1].strip() for line in done.stdout.splitlines() if not line.startswith("#")], done.stderr.strip()


def main():
    results = Path(sys.argv[1])
    for index, argument in enumerate(sys.argv[2:]):
        name, _, n = argument.rpartition(":")
        data, n = Path(name).read_bytes(), int(n)
        fixed, cut_inside = repair(data, n)
        path = results / f"{index}.mkv"
        path.write_bytes(fixed)
        old, new = scan(data)[2][:n], scan(fixed)[2]
        (before, _), (after, warning) = frames(name), frames(path)
        last, seek_warning = frames(path, "-ss", str((n - 2) / 30))
        duration = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True
        ).stdout.strip()
        assert repair(fixed, n)[0] == fixed, "a second repair gives the same bytes"
        assert [(b["end"], b["ms"]) for b in new] == [(b["end"], b["ms"]) for b in old], "no block moves"
        assert checksums_are_correct(fixed)
        assert after == before[:n] and last[-1] == after[-1] and len(last) < n, "the same frames, and a seek"
        assert not warning and not seek_warning, warning + seek_warning
        print(f"{Path(name).name}: {n} of {len(scan(data)[2])} blocks, cut inside a Cluster: {cut_inside}, duration {duration} s: passed")


if __name__ == "__main__":
    main()
