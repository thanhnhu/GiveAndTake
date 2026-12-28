from conftest import PASSWORD

from core.rate_limit import LIMIT


def sign_in(client, user, password=PASSWORD, **kwargs):
    return client.post("/api/auth/", json={"username": user.username, "password": password}, **kwargs)


def signed_in(client, user, token=None):
    headers = {"Authorization": f"Token {token or user.token}"}
    return client.get(f"/api/users/{user.id}/", headers=headers).status_code == 200


def test_wrong_password(client, account):
    assert sign_in(client, account(), "wrong").status_code == 400


def test_two_devices_share_the_token(client, account):
    user = account()
    assert sign_in(client, user).json()["token"] == user.token


def test_token_expires(client, db, account):
    user = account()
    db.execute("UPDATE authtoken_token SET created = NOW() - INTERVAL '31 days' WHERE key = %s", (user.token,))
    assert not signed_in(client, user)
    fresh = sign_in(client, user).json()["token"]
    assert fresh != user.token
    assert signed_in(client, user, fresh)


def test_old_token_is_replaced_at_sign_in(client, db, account):
    user = account()
    db.execute("UPDATE authtoken_token SET created = NOW() - INTERVAL '16 days' WHERE key = %s", (user.token,))
    assert signed_in(client, user)
    assert sign_in(client, user).json()["token"] != user.token


def test_closed_account_is_signed_out(client, db, account):
    user = account()
    db.execute("UPDATE auth_user SET is_active = FALSE WHERE id = %s", (user.id,))
    assert not signed_in(client, user)
    assert sign_in(client, user).status_code == 400


def test_new_password_signs_out(client, account):
    user = account()
    client.patch(f"/api/users/{user.id}/", json={"password": "another"}, headers=user.headers)
    assert not signed_in(client, user)
    assert sign_in(client, user).status_code == 400
    assert sign_in(client, user, "another").status_code == 200


def test_sign_in_is_limited_per_visitor(client, account):
    user = account()
    first, second = {"CF-Connecting-IP": "192.0.2.1"}, {"CF-Connecting-IP": "192.0.2.2"}
    for _ in range(LIMIT):
        # An empty name is refused before the slow check of the password
        client.post("/api/auth/", json={"username": "", "password": "x"}, headers=first)
    assert sign_in(client, user, headers=first).status_code == 429
    assert sign_in(client, user, headers=second).status_code == 200
