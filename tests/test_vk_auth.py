from app.core.config import settings


def test_vk_start_returns_oauth_url(client):
    old_client_id = settings.VKID_CLIENT_ID
    old_redirect = settings.VKID_REDIRECT_URI
    try:
        settings.VKID_CLIENT_ID = "123456"
        settings.VKID_REDIRECT_URI = "http://localhost:5173/auth/vk/callback"
        res = client.get("/api/users/auth/vk/start")
        assert res.status_code == 200
        payload = res.json()
        assert "auth_url" in payload
        assert "state=" in payload["auth_url"]
        assert "code_challenge_method=S256" in payload["auth_url"]
    finally:
        settings.VKID_CLIENT_ID = old_client_id
        settings.VKID_REDIRECT_URI = old_redirect
