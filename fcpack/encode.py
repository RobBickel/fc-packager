"""ffmpeg wrappers: candidate encodes and VMAF scoring."""
import json, os, subprocess, tempfile

DISPLAY = (1920, 1080)  # VMAF is measured at the display resolution, after upscaling, as viewers see it


def run(args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def encode_candidate(src, out, height, kbps, start=0.0, duration=None, preset="veryfast"):
    """H.264 at a capped bitrate (VBV), 2 s GOP aligned for 4 s segments. Production uses a slower preset."""
    cut = ["-ss", str(start)] + (["-t", str(duration)] if duration else [])
    run([*cut, "-i", src, "-an", "-vf", f"scale=-2:{height}:flags=lanczos", "-c:v", "libx264", "-preset", preset,
         "-b:v", f"{kbps}k", "-maxrate", f"{int(kbps * 1.5)}k", "-bufsize", f"{kbps * 2}k",
         "-g", "60", "-keyint_min", "60", "-sc_threshold", "0", "-pix_fmt", "yuv420p", out])


def vmaf(reference, distorted, threads=8):
    """Mean VMAF of `distorted` against `reference`, both scaled to the display resolution."""
    w, h = DISPLAY
    with tempfile.TemporaryDirectory() as d:
        log = os.path.join(d, "vmaf.json")
        run(["-i", distorted, "-i", reference, "-lavfi",
             f"[0:v]scale={w}:{h}:flags=bicubic,setpts=PTS-STARTPTS[d];[1:v]scale={w}:{h}:flags=bicubic,setpts=PTS-STARTPTS[r];"
             f"[d][r]libvmaf=log_fmt=json:log_path={log}:n_threads={threads}", "-f", "null", "-"])
        with open(log) as f:
            return json.load(f)["pooled_metrics"]["vmaf"]["mean"]
