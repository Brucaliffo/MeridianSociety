"""Phase VIII-0D: builds a Motion-JPEG AVI from a Performance Lab frame recording, with no external tools.

The lab writes JPEG frames (f00000.jpg, ...) and frames.csv (frame index, game time). Frames are captured as fast as
the renderer allows, so the time between them varies: the video is laid on a fixed 30 fps timeline, each output
frame showing the latest captured frame at that time, so playback runs at the real speed of the performance.

Usage:  python Scripts/VIII0D/frames_to_avi.py <frames dir> <out.avi> [fps]
"""
import csv
import os
import struct
import sys


def jpeg_size(data):
    i = 2
    while i < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return w, h
        length = struct.unpack(">H", data[i + 2:i + 4])[0]
        i += 2 + length
    raise ValueError("no SOF marker")


def chunk(fourcc, payload):
    pad = b"\0" if len(payload) % 2 else b""
    return fourcc + struct.pack("<I", len(payload)) + payload + pad


def lst(kind, payload):
    return b"LIST" + struct.pack("<I", len(payload) + 4) + kind + payload


def main():
    src, out = sys.argv[1], sys.argv[2]
    fps = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    times = []
    with open(os.path.join(src, "frames.csv")) as f:
        for row in csv.DictReader(f):
            path = os.path.join(src, "f%05d.jpg" % int(row["frame"]))
            if os.path.exists(path):
                times.append((float(row["time"]), path))
    if not times:
        sys.exit("no frames")
    t0, t1 = times[0][0], times[-1][0]
    n = max(1, int((t1 - t0) * fps) + 1)
    seq, k = [], 0
    for i in range(n):
        t = t0 + i / fps
        while k + 1 < len(times) and times[k + 1][0] <= t:
            k += 1
        seq.append(times[k][1])
    w, h = jpeg_size(open(seq[0], "rb").read())

    movi, index, cache = b"", b"", {}
    offset = 4
    for p in seq:
        if p not in cache:
            cache.clear()
            cache[p] = open(p, "rb").read()
        data = cache[p]
        c = chunk(b"00dc", data)
        index += b"00dc" + struct.pack("<III", 0x10, offset, len(data))
        movi += c
        offset += len(c)
    maxbytes = max(len(open(p, "rb").read()) for p in set(seq))
    avih = struct.pack("<IIIIIIIIIIIIII", int(1e6 / fps), maxbytes * fps, 0, 0x10, len(seq), 0, 1, maxbytes, w, h, 0, 0, 0, 0)
    strh = b"vids" + b"MJPG" + struct.pack("<IHHIIIIIIIIhhhh", 0, 0, 0, 0, 1, fps, 0, len(seq), maxbytes, 0xFFFFFFFF, 0, 0, 0, w, h)
    strf = struct.pack("<IiiHH4sIiiII", 40, w, h, 1, 24, b"MJPG", w * h * 3, 0, 0, 0, 0)
    hdrl = lst(b"hdrl", chunk(b"avih", avih) + lst(b"strl", chunk(b"strh", strh) + chunk(b"strf", strf)))
    body = b"AVI " + hdrl + lst(b"movi", movi) + chunk(b"idx1", index)
    with open(out, "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", len(body)) + body)
    print("%s: %d frames at %d fps (%.1f s), %dx%d, from %d captures" % (out, len(seq), fps, len(seq) / fps, w, h, len(times)))


if __name__ == "__main__":
    main()
