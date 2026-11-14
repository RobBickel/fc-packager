# fc-packager testing

| Layer | What | Gate |
|---|---|---|
| Unit (`unittest`) | Hull, ladder selection (JND spacing, visibility cap, cheapest rung, best rung on hard titles, max rungs), manifest rewrite (BaseURL per CDN, ContentSteering placement), steering priority and response format (both key spellings) | PR |
| Integration (real ffmpeg + libvmaf) | 2 s generated 1080p pattern: valid VMAF, more bits never worse at the same resolution. Packaging: one Representation per rung plus audio, CDNs and steering in the MPD | PR |
| Player E2E (in `fc-lg-webos`) | Shaka plays the packaged Frog Prince ladder with cdn-a down: steering moves every segment to cdn-b, zero cdn-a requests, zero rebuffers | PR (webOS repo) |
