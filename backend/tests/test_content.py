import uuid
from io import BytesIO

import pytest
from PIL import Image


def picture(mode="RGB", fmt="JPEG"):
    buffer = BytesIO()
    Image.new(mode, (8, 8)).save(buffer, format=fmt)
    return buffer.getvalue()


def upload(client, user, data, raw, name="a.jpg", content_type="image/jpeg"):
    return client.post("/api/images/", data=data, files={"files": (name, raw, content_type)}, headers=user.headers)


@pytest.fixture
def taker(client, account):
    user = account()
    response = client.post("/api/takers/", json={"name": "An", "city": 1}, headers=user.headers)
    assert response.status_code == 201, response.text
    return user, response.json()["id"]


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_guest_cannot_write(client):
    assert client.post("/api/takers/", json={"name": "An", "city": 1}).status_code == 401
    assert client.post("/api/messages/", json={"subject": "a", "body": "b"}).status_code == 401


def test_only_owner_or_staff_changes_a_taker(client, account, taker):
    owner, taker_id = taker
    url = f"/api/takers/{taker_id}/"
    assert client.patch(url, json={"name": "Binh"}, headers=account().headers).status_code == 403
    assert client.patch(url, json={"name": "Binh"}, headers=owner.headers).json()["name"] == "Binh"
    assert client.patch(url, json={"name": "Chi"}, headers=account(is_staff=True).headers).json()["name"] == "Chi"


def test_only_a_superuser_deletes_a_taker(client, account, taker):
    owner, taker_id = taker
    url = f"/api/takers/{taker_id}/"
    assert client.delete(url, headers=owner.headers).status_code == 403
    assert client.delete(url, headers=account(is_superuser=True).headers).status_code == 200


def test_images_of_a_taker_can_be_sent_back(client, taker):
    owner, taker_id = taker
    images = upload(client, owner, {"id": taker_id, "isTaker": "true"}, picture()).json()
    response = client.patch(f"/api/takers/{taker_id}/", json={"images": images}, headers=owner.headers)
    assert response.status_code == 200
    assert response.json()["images"] == images


def test_upload_is_served(client, taker):
    owner, taker_id = taker
    response = upload(client, owner, {"id": taker_id, "isTaker": "true"}, picture("RGBA", "PNG"), "../../a b.png", "image/png")
    assert response.status_code == 200, response.text
    url = response.json()[0]["web_url"]
    assert url.startswith(f"/media/{taker_id}/web_") and ".." not in url
    assert client.get(url).status_code == 200


@pytest.mark.parametrize("key", ["../../etc", "/tmp", "undefined"])
def test_upload_cannot_leave_its_folder(client, account, key):
    assert upload(client, account(), {"id": key}, picture()).status_code == 400


def test_upload_that_is_no_image(client, account):
    assert upload(client, account(), {"id": str(uuid.uuid4())}, b"no image").status_code == 400
