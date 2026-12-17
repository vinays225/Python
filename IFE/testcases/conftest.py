import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test-ife.db")
os.environ.setdefault("SECRET_KEY", "test-secret-key-with-more-than-thirty-two-characters")

import pytest
from fastapi.testclient import TestClient

from src.database.base import Base
from src.database.session import engine
from src.main import app


@pytest.fixture(autouse=True)
def database():
    Base.metadata.drop_all(engine); Base.metadata.create_all(engine)
    yield


@pytest.fixture
def client():
    with TestClient(app) as value: yield value


@pytest.fixture
def auth_client(client):
    page = client.get("/auth/register/"); token = page.text.split('name="csrf" value="')[1].split('"')[0]
    response = client.post("/auth/register/", data={"email": "analyst@example.com", "display_name": "Analyst", "password": "CorrectHorseBattery1!", "csrf": token}, follow_redirects=False)
    assert response.status_code == 303
    return client

