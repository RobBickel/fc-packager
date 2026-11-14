"""MPD rewrites for delivery: one BaseURL per CDN plus a DASH-IF ContentSteering element (architecture §1.3)."""
import re


def add_cdns(mpd: str, cdns, steering_url: str) -> str:
    """cdns: [(service_location, base_url)] in default priority order."""
    steering = f'\t<ContentSteering defaultServiceLocation="{cdns[0][0]}" queryBeforeStart="true">{steering_url}</ContentSteering>\n'
    bases = "".join(f'\t<BaseURL serviceLocation="{loc}">{url}</BaseURL>\n' for loc, url in cdns)
    return re.sub(r"(\s*)<Period", lambda m: "\n" + steering + bases + m.group(1).lstrip("\n") + "<Period", mpd, count=1)
