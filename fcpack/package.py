"""Encode a per-title ladder and package it as CMAF/DASH for multiple CDNs with content steering.

python3 -m fcpack.package <source> <ladder.json> <out_dir> [--start S] [--duration D]
    [--cdn name=base_url ...] [--steering URL]
"""
import argparse, json, os
from .encode import run
from .manifest import add_cdns


def package(source, ladder_json, out_dir, start=0.0, duration=None, cdns=(), steering_url=None, preset="veryfast"):
    rungs = json.load(open(ladder_json))["ladder"]
    os.makedirs(out_dir, exist_ok=True)
    cut = ["-ss", str(start)] + (["-t", str(duration)] if duration else [])
    args = [*cut, "-i", source]
    split = f"[0:v]split={len(rungs)}" + "".join(f"[s{i}]" for i in range(len(rungs)))
    scales = ";".join(f"[s{i}]scale=-2:{r['height']}:flags=lanczos[v{i}]" for i, r in enumerate(rungs))
    args += ["-filter_complex", f"{split};{scales}"]
    for i, r in enumerate(rungs):
        args += ["-map", f"[v{i}]", f"-c:v:{i}", "libx264", f"-b:v:{i}", f"{r['kbps']}k",
                 f"-maxrate:v:{i}", f"{int(r['kbps'] * 1.5)}k", f"-bufsize:v:{i}", f"{r['kbps'] * 2}k"]
    args += ["-map", "0:a?", "-c:a", "aac", "-b:a", "128k",
             "-preset", preset, "-g", "60", "-keyint_min", "60", "-sc_threshold", "0", "-pix_fmt", "yuv420p",
             "-f", "dash", "-seg_duration", "4", "-use_template", "1", "-use_timeline", "0",
             "-adaptation_sets", "id=0,streams=v id=1,streams=a", os.path.join(out_dir, "manifest.mpd")]
    run(args)
    mpd_path = os.path.join(out_dir, "manifest.mpd")
    if cdns:
        with open(mpd_path) as f:
            mpd = f.read()
        with open(mpd_path, "w") as f:
            f.write(add_cdns(mpd, list(cdns), steering_url))
    return mpd_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source"); ap.add_argument("ladder_json"); ap.add_argument("out_dir")
    ap.add_argument("--start", type=float, default=0.0); ap.add_argument("--duration", type=float)
    ap.add_argument("--cdn", action="append", default=[], help="name=base_url, in default priority order")
    ap.add_argument("--steering")
    a = ap.parse_args()
    cdns = [tuple(c.split("=", 1)) for c in a.cdn]
    print(package(a.source, a.ladder_json, a.out_dir, a.start, a.duration, cdns, a.steering))


if __name__ == "__main__":
    main()
