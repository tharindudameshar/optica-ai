"""Studio API smoke tests."""

from fastapi.testclient import TestClient

from apps.studio.api import app


def test_session_open_and_plot():
    client = TestClient(app)
    r = client.post("/api/session/open", json={"catalog_id": "cooke_triplet"})
    assert r.status_code == 200
    sid = r.json()["session_id"]
    assert r.json()["system"]["surfaces"][0]["radius_mm"] is None  # object at infinity

    plot = client.get(f"/api/session/{sid}/plot/layout")
    assert plot.status_code == 200
    assert plot.headers["content-type"] == "image/png"
    assert len(plot.content) > 10_000

    psf2d = client.get(f"/api/session/{sid}/plot/psf_2d")
    assert psf2d.status_code == 200
    assert len(psf2d.content) > 5_000

    psf3d = client.get(f"/api/session/{sid}/plot/psf_3d")
    assert psf3d.status_code == 200
    assert len(psf3d.content) > 5_000


def test_lde_patch():
    client = TestClient(app)
    r = client.post("/api/session/open", json={"catalog_id": "cooke_triplet"})
    sid = r.json()["session_id"]
    patch = client.patch(
        f"/api/session/{sid}/surface/2",
        json={"radius_mm": "22.0", "thickness_mm": 3.25},
    )
    assert patch.status_code == 200
    assert patch.json()["system"]["surfaces"][2]["radius_mm"] == 22.0
