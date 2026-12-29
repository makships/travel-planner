from road_trip_agent.routing import (
    OsrmClient,
    build_multistop_url,
    build_single_stop_url,
    resolve_district_pin,
)


def test_multistop_url_encodes_pipe_comma_and_avoid_tolls():
    url = build_multistop_url(
        origin="Columbus, OH",
        destination="10300 W Higgins Rd, Rosemont, IL 60018",
        waypoints=[
            "2817 W Belden Ave, Chicago, IL 60647",
            "156 E Chicago Ave, Chicago, IL 60611",
        ],
        avoid_tolls=True,
    )
    assert url.startswith("https://www.google.com/maps/dir/?api=1")
    assert "origin=Columbus%2C%20OH" in url
    assert "destination=10300%20W%20Higgins%20Rd%2C%20Rosemont%2C%20IL%2060018" in url
    assert "waypoints=" in url
    assert "%7C" in url
    assert "%2C" in url
    assert "travelmode=driving" in url
    assert "avoid=tolls" in url
    assert "|" not in url.split("waypoints=")[1]


def test_single_stop_url_omits_origin_and_can_avoid_tolls():
    url = build_single_stop_url("2309 W Devon Ave, Chicago, IL 60659", avoid_tolls=True)
    assert "origin=" not in url
    assert "destination=2309%20W%20Devon%20Ave%2C%20Chicago%2C%20IL%2060659" in url
    assert "avoid=tolls" in url
    assert "travelmode=driving" in url


def test_devon_district_default_pin():
    assert resolve_district_pin(district="Devon Ave") == "2309 W Devon Ave, Chicago, IL 60659"


class _FakeResponse:
    def raise_for_status(self):
        return None

    def json(self):
        return {"routes": [{"distance": 16093.44, "duration": 600}]}


class _FakeClient:
    def get(self, url, timeout=8.0):
        assert "route/v1/driving" in url
        return _FakeResponse()


class _BoomClient:
    def get(self, url, timeout=8.0):
        raise RuntimeError("offline")


def test_osrm_helper_and_offline_fallback():
    client = OsrmClient(client=_FakeClient())
    ok = client.driving_route((-82.99, 39.96), (-87.86, 41.98))
    assert ok["ok"] is True
    assert round(ok["miles"], 1) == 10.0
    assert ok["minutes"] == 10.0

    offline = OsrmClient(client=_BoomClient())
    fallback = offline.driving_route(
        (-82.99, 39.96),
        (-87.86, 41.98),
        fallback_miles=355.0,
        fallback_minutes=390.0,
    )
    assert fallback["ok"] is False
    assert fallback["source"] == "fallback"
    assert fallback["miles"] == 355.0
