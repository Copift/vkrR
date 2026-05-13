from pathlib import Path
import re

from app.modules.events.enums import SportType


def test_frontend_sport_catalog_matches_backend_enum():
    root = Path(__file__).resolve().parents[1]
    sports_ts = root / "frontend" / "src" / "constants" / "sports.ts"
    content = sports_ts.read_text(encoding="utf-8")
    frontend_values = set(re.findall(r'value:\s*"([a-z_]+)"', content))
    backend_values = {item.value for item in SportType}

    assert frontend_values == backend_values
