"""Per-title ladder: python3 -m fcpack.per_title <source> <title_id> [--start S] [--duration D] [--out out/]"""
import argparse, json, os, subprocess, tempfile
from .encode import encode_candidate, run, vmaf
from .ladder import Point, convex_hull, select_ladder

HEIGHTS = [360, 540, 720, 1080]
BITRATES = [400, 800, 1600, 3000, 5000, 8000]


def candidate_bitrates(bitrates, source_kbps):
    """No candidate above the source's own video bitrate: re-encoding a 4 Mbps file at 8 Mbps spends bits on the
    source's compression artifacts. The source bitrate itself becomes the top candidate."""
    if not source_kbps or source_kbps >= max(bitrates):
        return list(bitrates)
    return [b for b in bitrates if b < source_kbps] + [source_kbps]


def parse_video_kbps(probe):
    """Video bitrate in kbps from ffprobe JSON: the video stream's bit_rate, else container minus audio, else None."""
    streams = probe.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    if video.get("bit_rate"):
        return round(int(video["bit_rate"]) / 1000)
    total = probe.get("format", {}).get("bit_rate")
    if not total:
        return None
    audio = sum(int(s.get("bit_rate", 0)) for s in streams if s.get("codec_type") == "audio")
    return round((int(total) - audio) / 1000)


def source_video_kbps(source):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,bit_rate:format=bit_rate", "-of", "json", source],
                         check=True, capture_output=True, text=True).stdout
    return parse_video_kbps(json.loads(out))


def analyse(source, start=0.0, duration=10.0, heights=HEIGHTS, bitrates=BITRATES, workdir=None, source_kbps=None):
    bitrates = candidate_bitrates(bitrates, source_kbps)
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
    source_kbps = source_video_kbps(a.source)
    points, hull, ladder = analyse(a.source, a.start, a.duration, source_kbps=source_kbps)
    os.makedirs(os.path.join(a.out, a.title_id), exist_ok=True)
    result = {"titleId": a.title_id, "sourceVideoKbps": source_kbps, "sample": {"start": a.start, "duration": a.duration},
              "candidates": [p.to_dict() for p in points], "hull": [p.to_dict() for p in hull], "ladder": [p.to_dict() for p in ladder]}
    with open(os.path.join(a.out, a.title_id, "ladder.json"), "w") as f:
        json.dump(result, f, indent=2)
    print(f"{a.title_id}: ladder " + ", ".join(f"{p.height}p@{p.kbps}k (VMAF {p.vmaf})" for p in ladder))


if __name__ == "__main__":
    main()
