"""Ladder candidates never exceed the source's own video bitrate (found 2026-12-17 on a 4.2 Mbps YouTube source:
the ladder topped out at 8 Mbps, and a Roku on a fast LAN fetched that rung for 18 of 20 segments)."""
import unittest
from fcpack.per_title import BITRATES, candidate_bitrates, parse_video_kbps


class CandidateBitratesTest(unittest.TestCase):
    def test_drops_bitrates_above_the_source_and_adds_the_source_bitrate_as_the_top(self):
        self.assertEqual(candidate_bitrates([400, 800, 1600, 3000, 5000, 8000], 4237), [400, 800, 1600, 3000, 4237])

    def test_leaves_the_list_alone_when_the_source_is_above_every_candidate(self):
        self.assertEqual(candidate_bitrates(BITRATES, 25000), BITRATES)

    def test_no_duplicate_when_the_source_equals_a_candidate(self):
        self.assertEqual(candidate_bitrates([400, 800, 1600], 800), [400, 800])

    def test_unknown_source_bitrate_changes_nothing(self):
        self.assertEqual(candidate_bitrates(BITRATES, None), BITRATES)


class ParseVideoKbpsTest(unittest.TestCase):
    def test_uses_the_video_stream_bitrate(self):
        probe = {"streams": [{"codec_type": "video", "bit_rate": "4236692"}, {"codec_type": "audio", "bit_rate": "128000"}],
                 "format": {"bit_rate": "4370541"}}
        self.assertEqual(parse_video_kbps(probe), 4237)

    def test_falls_back_to_container_bitrate_minus_audio(self):
        # Matroska and some MP4s leave the stream bit_rate out.
        probe = {"streams": [{"codec_type": "video"}, {"codec_type": "audio", "bit_rate": "128000"}], "format": {"bit_rate": "4370541"}}
        self.assertEqual(parse_video_kbps(probe), 4243)

    def test_unknown_when_nothing_is_reported(self):
        self.assertIsNone(parse_video_kbps({"streams": [{"codec_type": "video"}], "format": {}}))


if __name__ == "__main__":
    unittest.main()
