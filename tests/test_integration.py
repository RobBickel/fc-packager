"""Real ffmpeg + libvmaf on a generated 2 s 1080p test pattern (no external media)."""
import os, shutil, tempfile, unittest
from fcpack.encode import run
from fcpack.per_title import analyse

@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg required")
class PerTitleIntegrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.src = os.path.join(cls.dir, "src.mp4")
        run(["-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=30", "-t", "2", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", cls.src])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def test_scores_are_valid_and_more_bits_never_look_worse_at_the_same_resolution(self):
        points, hull, ladder = analyse(self.src, 0, 2, heights=[360, 720], bitrates=[300, 1200])
        self.assertEqual(len(points), 4)
        for p in points:
            self.assertTrue(0 <= p.vmaf <= 100, p)
        for h in (360, 720):
            low, high = [p.vmaf for p in points if p.height == h]
            self.assertGreaterEqual(high, low - 0.5)
        self.assertGreaterEqual(len(ladder), 1)
        self.assertEqual(ladder[0].kbps, 300)

if __name__ == "__main__":
    unittest.main()
