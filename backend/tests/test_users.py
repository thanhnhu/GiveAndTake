from conftest import PASSWORD


def test_registration_cannot_give_rights(client, db):
    response = client.post(
        "/api/users/",
        json={"username": "sneaky", "password": PASSWORD, "is_staff": True, "is_superuser": True},
    )
    assert response.status_code == 201
    assert db.execute("SELECT is_staff, is_superuser FROM auth_user WHERE username = 'sneaky'").fetchone() == (False, False)


def test_password_hash_is_never_returned(client, account):
    user = account()
    url = f"/api/users/{user.id}/"
    assert "password" not in client.get(url, headers=user.headers).json()
    assert "password" not in client.patch(url, json={"first_name": "An"}, headers=user.headers).json()
    assert "password" not in client.post("/api/users/", json={"username": "fresh", "password": PASSWORD}).json()


def test_same_username_twice(client, account):
    user = account()
    response = client.post("/api/users/", json={"username": user.username, "password": PASSWORD})
    assert response.status_code == 400
    assert response.json()["detail"] == "A user with that username already exists."


def test_very_long_password_is_refused(client):
    response = client.post("/api/users/", json={"username": "long", "password": "x" * 129})
    assert response.status_code == 422


def test_user_cannot_see_or_change_another(client, account):
    user, other = account(), account()
    url = f"/api/users/{other.id}/"
    assert client.get(url, headers=user.headers).status_code == 403
    assert client.patch(url, json={"first_name": "An"}, headers=user.headers).status_code == 403


def test_only_a_superuser_gives_rights(client, account):
    user, staff, admin = account(), account(is_staff=True), account(is_superuser=True, is_staff=True)
    url = f"/api/users/{user.id}/"
    rights = {"is_staff": True, "is_superuser": True}

    for caller in (user, staff):
        body = client.patch(url, json=rights, headers=caller.headers).json()
        assert (body["is_staff"], body["is_superuser"]) == (False, False)

    body = client.patch(url, json={"is_staff": True}, headers=admin.headers).json()
    assert body["is_staff"] is True


def test_staff_cannot_take_over_a_superuser(client, account):
    staff, admin = account(is_staff=True), account(is_superuser=True)
    response = client.patch(f"/api/users/{admin.id}/", json={"password": "mine-now"}, headers=staff.headers)
    assert response.status_code == 403


def test_fields_left_out_or_null_are_kept(client, account):
    user = account()
    body = client.patch(f"/api/users/{user.id}/", json={"first_name": "An", "username": None}, headers=user.headers).json()
    assert (body["first_name"], body["username"]) == ("An", user.username)
