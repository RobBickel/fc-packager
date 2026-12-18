# fc-packager

Per-title encoding and multi-CDN packaging (docs/architecture.md §1.1, §1.3 in the hub).

```sh
python3 -m fcpack.per_title <source> <title_id> --start 20 --duration 10      # VMAF ladder -> out/<title>/ladder.json
python3 -m fcpack.package <source> out/<title>/ladder.json <out_dir> \
  --cdn cdn-a=https://a.example/<title>/ --cdn cdn-b=https://b.example/<title>/ --steering https://steer.example/v1/steer
python3 -m fcpack.steering 8095 cdn-a=https://a.example/health cdn-b=https://b.example/health
python3 -m unittest discover -s tests
```

**Per-title ladder:**
- Candidates at 360/540/720/1080p × 400k to 8M, each scored with VMAF at 1080p (the display resolution).
- **Capped at the source:** no candidate above the source's own video bitrate (ffprobe), and the source bitrate itself becomes the top candidate. Re-encoding a 4 Mbps file at 8 Mbps only spends bits on its compression artifacts (found 2026-12-17: a 4.2 Mbps source got an 8 Mbps top rung, which a Roku fetched for 18 of 20 segments). `ladder.json` records `sourceVideoKbps`.
- The hull keeps the best-looking resolution at each bitrate.
- Rungs are at least one JND (6 VMAF) apart, stopping at VMAF 95. A title that never reaches 95 keeps its best rung.
- The candidates use x264 `veryfast` to keep analysis fast (about 2.4 min per title). Production encodes would use a slower preset and score higher.

**Measured 2026-11-11** (10 s samples):

| Title | Ladder (VMAF) |
|---|---|
| The Frog Prince | 540p@400k (42.4), 540p@800k (58.9), 540p@1600k (73.2), 720p@3000k (82.0), 1080p@8000k (90.7) |
| Storyforge opener | 360p@400k (24.9), 360p@800k (43.1), 720p@1600k (56.7), 720p@3000k (66.2), 720p@8000k (70.8). 1080p never wins at any bitrate tested |

**Multi-CDN:**
- Each CDN becomes a `BaseURL` with a `serviceLocation`, plus a DASH-IF `ContentSteering` element.
- The steering service puts health-checked CDNs first and keeps failing ones as a last resort.
- It sends both `SERVICE-LOCATION-PRIORITY` (DASH-IF, dash.js) and `PATHWAY-PRIORITY`. Shaka 4.16 reads only the latter, even for DASH; the webOS E2E caught this.
