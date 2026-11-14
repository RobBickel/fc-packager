"""Packaging the selected ladder into one multi-CDN, steerable DASH presentation (real ffmpeg)."""
import json, os, re, shutil, tempfile, unittest
from fcpack.encode import run
from fcpack.package import package

@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg required")
class PackageTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.src = os.path.join(self.dir, "src.mp4")
        run(["-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=30", "-f", "lavfi", "-i", "sine", "-t", "4",
             "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", self.src])
        self.ladder = os.path.join(self.dir, "ladder.json")
        json.dump({"ladder": [{"height": 360, "kbps": 400, "vmaf": 60}, {"height": 720, "kbps": 1600, "vmaf": 80}]}, open(self.ladder, "w"))

    def tearDown(self):
        shutil.rmtree(self.dir)

    def test_one_video_representation_per_rung_plus_audio_with_cdns_and_steering(self):
        out = os.path.join(self.dir, "pkg")
        mpd_path = package(self.src, self.ladder, out, start=0, duration=4,
                           cdns=[("cdn-a", "http://a.test/x/"), ("cdn-b", "http://b.test/x/")], steering_url="http://steer.test/v1/steer")
        mpd = open(mpd_path).read()
        heights = sorted(int(h) for h in re.findall(r'<Representation[^>]*height="(\d+)"', mpd))
        self.assertEqual(heights, [360, 720])
        self.assertIn('contentType="audio"', mpd)
        self.assertIn('<BaseURL serviceLocation="cdn-b">http://b.test/x/</BaseURL>', mpd)
        self.assertIn("<ContentSteering", mpd)
        self.assertTrue(any(f.endswith(".m4s") for f in os.listdir(out)))

if __name__ == "__main__":
    unittest.main()
