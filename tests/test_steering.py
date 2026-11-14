"""Multi-CDN delivery (architecture §1.3): BaseURL per CDN + DASH-IF content steering."""
import unittest
from fcpack.manifest import add_cdns
from fcpack.steering import priority, steering_response

MPD = '<?xml version="1.0"?>\n<MPD xmlns="urn:mpeg:dash:schema:mpd:2011" type="static">\n\t<Period id="0">\n\t</Period>\n</MPD>\n'
CDNS = [("cdn-a", "http://a.test/frog/"), ("cdn-b", "http://b.test/frog/")]

class ManifestTest(unittest.TestCase):
    def test_every_cdn_becomes_a_base_url_with_its_service_location(self):
        out = add_cdns(MPD, CDNS, steering_url="http://steer.test/v1/steer")
        self.assertIn('<BaseURL serviceLocation="cdn-a">http://a.test/frog/</BaseURL>', out)
        self.assertIn('<BaseURL serviceLocation="cdn-b">http://b.test/frog/</BaseURL>', out)

    def test_content_steering_points_at_the_steering_service_and_defaults_to_the_first_cdn(self):
        out = add_cdns(MPD, CDNS, steering_url="http://steer.test/v1/steer")
        self.assertIn('<ContentSteering defaultServiceLocation="cdn-a" queryBeforeStart="true">http://steer.test/v1/steer</ContentSteering>', out)
        self.assertLess(out.index("<ContentSteering"), out.index("<Period"))

class SteeringTest(unittest.TestCase):
    def test_healthy_cdns_keep_configured_order(self):
        self.assertEqual(priority(["cdn-a", "cdn-b", "cdn-c"], healthy={"cdn-a", "cdn-b", "cdn-c"}), ["cdn-a", "cdn-b", "cdn-c"])

    def test_unhealthy_cdns_move_to_the_back_but_stay_listed(self):
        # Kept as last resort: a CDN whose health check is failing may still serve some segments.
        self.assertEqual(priority(["cdn-a", "cdn-b", "cdn-c"], healthy={"cdn-b", "cdn-c"}), ["cdn-b", "cdn-c", "cdn-a"])

    def test_response_follows_the_dash_if_steering_format(self):
        r = steering_response(["cdn-b", "cdn-a"], ttl=30, reload_uri="http://steer.test/v1/steer")
        self.assertEqual(r["VERSION"], 1); self.assertEqual(r["TTL"], 30); self.assertEqual(r["RELOAD-URI"], "http://steer.test/v1/steer")
        self.assertEqual(r["SERVICE-LOCATION-PRIORITY"], ["cdn-b", "cdn-a"])   # DASH-IF spelling (dash.js)

    def test_response_also_carries_the_hls_spelling_that_shaka_reads_for_dash_too(self):
        # Found in the E2E: Shaka 4.16 ignored SERVICE-LOCATION-PRIORITY and kept requesting the failed CDN.
        r = steering_response(["cdn-b", "cdn-a"], ttl=30, reload_uri="http://steer.test/v1/steer")
        self.assertEqual(r["PATHWAY-PRIORITY"], ["cdn-b", "cdn-a"])

if __name__ == "__main__":
    unittest.main()
