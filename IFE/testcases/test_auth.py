from src.authentication.services import validate_password
from src.core.security import create_access_token, decode_access_token, hash_password, verify_password


def test_password_and_jwt():
    hashed = hash_password("CorrectHorseBattery1!")
    assert verify_password("CorrectHorseBattery1!", hashed)
    assert decode_access_token(create_access_token(42)) == 42


def test_registration_and_dashboard(client):
    page = client.get("/auth/register/"); csrf = page.text.split('name="csrf" value="')[1].split('"')[0]
    response = client.post("/auth/register/", data={"email": "one@example.com", "display_name": "One", "password": "CorrectHorseBattery1!", "csrf": csrf})
    assert response.status_code == 200
    assert "Investigation overview" in response.text


def test_short_password_rejected():
    try: validate_password("short")
    except ValueError as exc: assert "at least" in str(exc)
    else: raise AssertionError("short password accepted")

