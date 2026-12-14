"""Which datasets To do, its number, the clean-up page and the migration hold for a user (contact_migration.edit_scope,
2026-12-14): CKAN's own rule for editing a dataset, never wider than what the user may read."""

import pytest
from bs4 import BeautifulSoup
from sqlalchemy import text

from ckan import model as ckan_model
from ckan.tests import factories, helpers

from ckanext.actor_registry import cleanup
from ckanext.actor_registry import contact_migration as cm
from ckanext.actor_registry.tests.test_cleanup import _actor, _deactivate, _show
from ckanext.actor_registry.tests.test_contact_migration import _dataset, _get, _mark, _org, _page_mark

TODO = "/actor-registry/todo"
UNOWNED = pytest.mark.ckan_config("ckan.auth.create_unowned_dataset", "true")
COLLABORATORS = pytest.mark.ckan_config("ckan.auth.allow_dataset_collaborators", "true")


def _listed(app, user):
    page = BeautifulSoup(_get(app, user, TODO), "html.parser")
    badge = page.select_one("[data-nav-count]")
    return ([a.get_text(strip=True) for a in page.select("table tbody td.todo-title > a")],
            int(badge.get_text(strip=True)) if badge else 0)


def _orphan(dataset):
    """As CKAN 2.10 and 2.11's organization_delete leaves a dataset: no organisation, ``private`` untouched. The new
    modification time makes package_show read the database rather than the search index's copy, which still has
    the organisation (organization_delete does not reindex either; until it is, a save of such a dataset fails)."""
    ckan_model.Session.execute(text("UPDATE package SET owner_org = NULL, metadata_modified = now() WHERE id = :id"),
                               {"id": dataset["id"]})
    ckan_model.Session.commit()


def _collaborate(user, dataset, capacity="editor"):
    ckan_model.Session.add(ckan_model.PackageMember(package_id=dataset["id"], user_id=user["id"], capacity=capacity))
    ckan_model.Session.commit()


def _old_contact(org, title, **fields):
    """A dataset the migration offers (an old contact in Maintainer) with an inactive publisher (the clean-up page)."""
    return _dataset(org, title=title, maintainer="Desk", maintainer_email="desk@example.org", **fields)


@UNOWNED
@_page_mark
def test_a_private_dataset_left_without_an_organisation_is_only_for_sysadmins(app):
    # Editing never widens seeing: a private dataset without an organisation is readable only by its creator (and
    # sysadmins), and CKAN refuses to save it (a private dataset needs an organisation), so no editor, its creator
    # included, has it on any page or in any number; a sysadmin still sees it.
    creator, other = factories.UserWithToken(), factories.UserWithToken()
    first, second = _org(users=[(creator, "editor")]), _org(users=[(other, "editor")])
    _dataset(second, title="Mine")
    board = _actor("Old Board")
    secret = helpers.call_action(
        "package_create", context={"user": creator["name"]}, name="orphan-secret", title="Orphan secret",
        notes="Description.", owner_org=first["id"], private=True, maintainer="Desk",
        maintainer_email="desk@example.org", publisher_actor_id=board.id)
    _deactivate(board)
    before = _listed(app, other)
    _orphan(secret)
    assert _listed(app, other) == before == (["Mine"], 1)
    for user in (other, creator):
        for url in (TODO, "/actor-registry/migrate", "/actor-registry/cleanup"):
            assert "Orphan secret" not in _get(app, user, url), (user["name"], url)
    assert "Orphan secret" in _listed(app, factories.SysadminWithToken())[0]


@pytest.mark.ckan_config("ckan.auth.create_unowned_dataset", "false")
@_page_mark
def test_without_unowned_datasets_on_an_unowned_dataset_is_not_in_scope(app):
    # CKAN would let an editor edit it, but a save fails without an organisation, so To do leaves it out.
    editor = factories.UserWithToken()
    _org(users=[(editor, "editor")])
    left = _dataset(_org(), title="Left without")
    _orphan(left)
    assert _listed(app, editor) == ([], 0)
    assert "Left without" in _listed(app, factories.SysadminWithToken())[0]


@COLLABORATORS
@_page_mark
def test_a_collaborator_as_member_is_not_in_scope(app):
    reader = factories.UserWithToken()
    _collaborate(reader, _dataset(_org(), title="Read only"), capacity="member")
    assert _listed(app, reader) == ([], 0)
    assert not cm.can_migrate(reader["name"])


@COLLABORATORS
@_page_mark
def test_a_collaborator_on_a_deleted_dataset_has_nothing(app):
    collaborator = factories.UserWithToken()
    gone = _dataset(_org(), title="Gone")
    _collaborate(collaborator, gone)
    helpers.call_action("package_delete", context={"user": factories.Sysadmin()["name"]}, id=gone["id"])
    assert not cm.can_migrate(collaborator["name"])


@UNOWNED
@COLLABORATORS
@_page_mark
def test_a_collaborator_and_an_editor_save_from_to_do(app, monkeypatch):
    from ckan.plugins import toolkit
    said = []
    for name in ("flash_success", "flash_notice", "flash_error"):
        monkeypatch.setattr(toolkit.h, name, lambda message, *args, **kwargs: said.append(message))
    board = _actor("City Board")
    collaborator, editor = factories.UserWithToken(), factories.UserWithToken()
    shared = _dataset(_org(), title="Shared", private=True)
    _collaborate(collaborator, shared)
    _org(users=[(editor, "editor")])
    unowned = _dataset(_org(), title="Unowned")
    _orphan(unowned)
    for user, dataset in ((collaborator, shared), (editor, unowned)):
        assert dataset["title"] in _listed(app, user)[0]
        app.post(TODO + "/assign", headers={"Authorization": user["token"]}, follow_redirects=False,
                 data={"missing": "either", "page": "1", "assign_from": "top",
                       f"publisher_for_{dataset['id']}": board.id})
        assert _show(dataset).get("publisher_actor_id") == board.id, (dataset["title"], said)


@UNOWNED
@COLLABORATORS
@_mark
def test_the_migration_and_the_clean_up_hold_unowned_and_collaborator_datasets():
    user = factories.User()
    _org(users=[(user, "editor")])
    board = _actor("Old Board")
    shared = _old_contact(_org(), "Shared", publisher_actor_id=board.id)
    _collaborate(user, shared)
    unowned = _old_contact(_org(), "Unowned", publisher_actor_id=board.id)
    _orphan(unowned)
    _old_contact(_org(), "Someone else's", publisher_actor_id=board.id)
    _deactivate(board)
    offered = {item["title"] for candidate in cm.survey(user["name"])["candidates"] for item in candidate["datasets"]}
    assert offered == {"Shared", "Unowned"}
    entry = cleanup.survey(user["name"])["publishers"][0]
    assert {item["title"] for item in entry["datasets"]} == {"Shared", "Unowned"} and entry["total"] == 3


@_mark
def test_a_skip_writes_nothing_for_a_dataset_the_user_may_not_edit(monkeypatch):
    from ckan.plugins import toolkit
    editor = factories.User()
    org = _org(users=[(editor, "editor")])
    kept, refused = _old_contact(org, "Kept"), _old_contact(org, "Refused")
    real = toolkit.check_access

    def check_access(action, context, data_dict=None):
        if action == "package_update" and (data_dict or {}).get("id") == refused["id"]:
            raise toolkit.NotAuthorized("no")
        return real(action, context, data_dict)
    monkeypatch.setattr(toolkit, "check_access", check_access)
    done, failures, _ = cm.apply(editor["name"], "skip", [kept["id"], refused["id"]])
    assert [item["title"] for item in done] == ["Kept"] and [title for title, _ in failures] == ["Refused"]
    assert set(cm.latest_decisions([kept["id"], refused["id"]])) == {kept["id"]}


def _refuse(monkeypatch, dataset_id):
    """toolkit.check_access refuses package_update on one dataset, as CKAN would for one the user may not edit."""
    from ckan.plugins import toolkit
    real = toolkit.check_access

    def check_access(action, context, data_dict=None):
        if action == "package_update" and (data_dict or {}).get("id") == dataset_id:
            raise toolkit.NotAuthorized("no")
        return real(action, context, data_dict)
    monkeypatch.setattr(toolkit, "check_access", check_access)


@_mark
def test_an_undo_of_a_skip_writes_nothing_for_a_dataset_the_user_may_not_edit(monkeypatch):
    editor = factories.User()
    dataset = _old_contact(_org(users=[(editor, "editor")]), "Skipped")
    cm.apply(editor["name"], "skip", [dataset["id"]])
    decision = cm.latest_decisions([dataset["id"]])[dataset["id"]]
    _refuse(monkeypatch, dataset["id"])
    assert not cm.unskip(editor["name"], dataset["id"])
    assert cm.latest_decisions([dataset["id"]])[dataset["id"]].id == decision.id
    monkeypatch.undo()
    assert cm.unskip(editor["name"], dataset["id"])


@_page_mark
def test_the_migration_page_says_which_skips_and_undos_were_refused(app, monkeypatch):
    from ckan.plugins import toolkit
    said = []
    for name in ("flash_success", "flash_error"):
        monkeypatch.setattr(toolkit.h, name, lambda message, *args, _name=name, **kwargs: said.append((_name, message)))
    editor = factories.UserWithToken()
    dataset = _old_contact(_org(users=[(editor, "editor")]), "Refused")
    _refuse(monkeypatch, dataset["id"])
    headers = {"Authorization": editor["token"]}
    app.post("/actor-registry/migrate/apply", headers=headers, follow_redirects=False,
             data={"action": "skip", "dataset_ids": [dataset["id"]]})
    # Nothing was skipped: no "0 datasets skipped." as a success, only the reason.
    assert said == [("flash_error", "Could not skip Refused: You may not edit this dataset.")]
    assert not cm.latest_decisions([dataset["id"]])
    del said[:]
    app.post("/actor-registry/migrate/unskip", headers=headers, follow_redirects=False,
             data={"dataset_id": dataset["id"]})
    assert said == [("flash_error", "The dataset could not be put back among the remaining ones.")]
