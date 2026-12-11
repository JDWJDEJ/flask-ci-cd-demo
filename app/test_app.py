import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import main


def setup_module(module):
    main.app.config.update(TESTING=True)
    module.client = main.app.test_client()


def test_index():
    resp = client.get("/")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["service"] == "flask-ci-cd-demo"
    assert "version" in data


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "healthy"
