"""Per-title ladder selection (docs/architecture.md §1.1). Pure logic, synthetic data."""
import unittest
from fcpack.ladder import Point, convex_hull, select_ladder

# (height, kbps, vmaf): low resolutions win at low bitrates, high resolutions win at high bitrates.
POINTS = [Point(360, 400, 62), Point(360, 800, 70), Point(360, 1600, 74),
          Point(720, 400, 50), Point(720, 800, 72), Point(720, 1600, 84), Point(720, 3000, 89),
          Point(1080, 800, 60), Point(1080, 1600, 80), Point(1080, 3000, 92), Point(1080, 5000, 96)]

class HullTest(unittest.TestCase):
    def test_hull_keeps_the_best_quality_at_each_bitrate_across_resolutions(self):
        hull = convex_hull(POINTS)
        self.assertEqual([(p.height, p.kbps) for p in hull], [(360, 400), (720, 800), (720, 1600), (1080, 3000), (1080, 5000)])

    def test_hull_quality_rises_with_bitrate(self):
        vmafs = [p.vmaf for p in convex_hull(POINTS)]
        self.assertEqual(vmafs, sorted(vmafs))

class LadderTest(unittest.TestCase):
    def test_rungs_are_at_least_one_jnd_apart_except_the_best_available_top_rung(self):
        ladder = select_ladder(convex_hull(POINTS), min_step=6)
        for a, b in zip(ladder[:-1], ladder[1:-1]):
            self.assertGreaterEqual(b.vmaf - a.vmaf, 6)
        self.assertEqual(ladder[-1], convex_hull(POINTS)[-1])   # the top may be closer: it's the best the title can look

    def test_stops_at_the_first_rung_reaching_the_visibility_cap(self):
        ladder = select_ladder(convex_hull(POINTS), max_vmaf=90)
        self.assertEqual(ladder[-1].vmaf, 92)            # first rung >= 90; spending 5000 kbps for 96 is wasted
        self.assertNotIn(5000, [p.kbps for p in ladder])

    def test_always_keeps_the_cheapest_rung_for_bad_networks(self):
        self.assertEqual(select_ladder(convex_hull(POINTS))[0].kbps, 400)

    def test_respects_max_rungs(self):
        self.assertLessEqual(len(select_ladder(convex_hull(POINTS), min_step=1, max_rungs=3)), 3)

    def test_hard_titles_keep_their_best_rung_even_if_closer_than_one_jnd(self):
        # Found on The Frog Prince: 1080p@5000 scored 87.4, only 5.5 above the 720p@3000 rung, and was dropped,
        # leaving fast networks without the best quality the title can reach.
        hull = [Point(540, 400, 42.3), Point(540, 1600, 73.2), Point(720, 3000, 81.9), Point(1080, 5000, 87.4)]
        self.assertEqual(select_ladder(hull)[-1], Point(1080, 5000, 87.4))

if __name__ == "__main__":
    unittest.main()
