"""LR3: own scenarios of team members (one or more per member, written without AI)."""


def test_team_kuznetsov_list_order_preserved_after_patch(client, make_issue):
    """AC-02-02, D-06: list without filters stays in creation order even after PATCH on second issue. Автор: Кузнецов Герман."""
    first = make_issue("First issue")
    second = make_issue("Second issue")

    r = client.patch(f"/issues/{second['id']}", json={"title": "Second updated", "priority": "high"})
    assert r.status_code == 200

    items = client.get("/issues").json()
    assert [i["id"] for i in items] == [first["id"], second["id"]]
    assert items[1]["title"] == "Second updated"
