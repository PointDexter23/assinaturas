import json

import api as api_module


def test_subscription_can_be_marked_as_favorite(tmp_path, monkeypatch):
    db_path = tmp_path / "subscriptions_test.db"
    monkeypatch.setattr(api_module, "DB_FILE", str(db_path))

    api_module.init_db()

    with api_module.app.test_client() as client:
        user_response = client.post(
            "/users/register",
            json={"email": "favorito@example.com", "password": "12345678"},
        )
        assert user_response.status_code == 201

        response = client.post(
            "/subscriptions",
            json={
                "user": "favorito@example.com",
                "servico": "Netflix",
                "valor": "19.90",
                "vencimento": "2030-01-10",
                "categoria": "Streaming",
                "status": "Ativa",
                "favorito": True,
            },
        )

        assert response.status_code == 201

        list_response = client.get("/subscriptions?user=favorito@example.com")
        assert list_response.status_code == 200

        data = json.loads(list_response.data)
        assert len(data) == 1
        assert data[0]["favorito"] is True
