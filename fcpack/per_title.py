"""Per-title ladder: python3 -m fcpack.per_title <source> <title_id> [--start S] [--duration D] [--out out/]"""
import argparse, json, os, tempfile
from .encode import encode_candidate, run, vmaf
from .ladder import Point, convex_hull, select_ladder

HEIGHTS = [360, 540, 720, 1080]
BITRATES = [400, 800, 1600, 3000, 5000, 8000]


def analyse(source, start=0.0, duration=10.0, heights=HEIGHTS, bitrates=BITRATES, workdir=None):
    with tempfile.TemporaryDirectory(dir=workdir) as d:
        ref = os.path.join(d, "ref.mkv")  # lossless reference of exactly the sampled span
        run(["-ss", str(start), "-t", str(duration), "-i", source, "-an", "-c:v", "ffv1", ref])
        points = []
        for h in heights:
            for kbps in bitrates:
                out = os.path.join(d, f"{h}_{kbps}.mp4")
                encode_candidate(ref, out, h, kbps)
                points.append(Point(h, kbps, round(vmaf(ref, out), 2)))
    hull = convex_hull(points)
    return points, hull, select_ladder(hull)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source"); ap.add_argument("title_id")
    ap.add_argument("--start", type=float, default=0.0); ap.add_argument("--duration", type=float, default=10.0)
    ap.add_argument("--out", default="out")
    a = ap.parse_args()
    points, hull, ladder = analyse(a.source, a.start, a.duration)
    os.makedirs(os.path.join(a.out, a.title_id), exist_ok=True)
    result = {"titleId": a.title_id, "sample": {"start": a.start, "duration": a.duration},
              "candidates": [p.to_dict() for p in points], "hull": [p.to_dict() for p in hull], "ladder": [p.to_dict() for p in ladder]}
    with open(os.path.join(a.out, a.title_id, "ladder.json"), "w") as f:
        json.dump(result, f, indent=2)
    print(f"{a.title_id}: ladder " + ", ".join(f"{p.height}p@{p.kbps}k (VMAF {p.vmaf})" for p in ladder))


if __name__ == "__main__":
    main()
