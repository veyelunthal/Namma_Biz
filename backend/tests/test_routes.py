from backend.main import app


def test_expected_api_routes_are_registered():
    paths = {route.path for route in app.routes}

    assert "/api/products" in paths
    assert "/api/customers" in paths
    assert "/api/auth/profile" in paths
