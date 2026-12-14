"""The To do page (/actor-registry/todo, 0.6.0; before, a worklist on /actors) lists the
datasets that lack something: either a publisher or a contact point (the default), both,
only a publisher or only a contact point."""

import uuid

import pytest
from bs4 import BeautifulSoup

from ckan import model as ckan_model
from ckan.tests import factories, helpers

from ckanext.actor_registry import model

pytestmark = [
    pytest.mark.integration,
    pytest.mark.ckan_config("ckan.plugins", "scheming_datasets actor_registry"),
    pytest.mark.ckan_config(
        "scheming.dataset_schemas", "ckanext.actor_registry.tests.fixtures:form_schema.yaml"
    ),
    pytest.mark.ckan_config("scheming.presets", "ckanext.scheming:presets.json"),
    pytest.mark.ckan_config("ckan.locales_offered", "en sv sv_SE"),
    pytest.mark.usefixtures("with_plugins", "clean_db", "actor_registry_db"),
]


def _headers():
    return {"Authorization": factories.SysadminWithToken()["token"]}


def _links(html):
    return sorted(a.get_text(strip=True) for a in BeautifulSoup(html, "html.parser").select("table tbody td.todo-title > a"))


@pytest.fixture
def org():
    return helpers.call_action(
        "organization_create", context={"user": factories.Sysadmin()["name"]},
        name=f"o-{uuid.uuid4().hex}", title="Org",
    )


def _dataset(org, title, private=False, **fields):
    return helpers.call_action(
        "package_create", context={"user": factories.Sysadmin()["name"]},
        name=f"d-{uuid.uuid4().hex}", title=title, owner_org=org["id"], private=private, **fields,
    )


@pytest.fixture
def four_datasets(org):
    """One dataset for each combination of having / lacking the two links."""
    actor_id, contact_id = str(uuid.uuid4()), str(uuid.uuid4())
    ckan_model.Session.add_all([
        model.Actor(id=actor_id, name="Utgivare", actor_kind="organization",
                    uri=f"https://example.org/{actor_id}", active=True),
        model.ContactPoint(id=contact_id, name="Kontakt", uri=f"https://example.org/{contact_id}", active=True),
    ])
    ckan_model.Session.commit()
    _dataset(org, "A saknar utgivare", contact_point_ids=[contact_id])
    _dataset(org, "B saknar kontaktpunkt", publisher_actor_id=actor_id)
    _dataset(org, "C saknar båda")
    _dataset(org, "D har båda", publisher_actor_id=actor_id, contact_point_ids=[contact_id])


@pytest.mark.parametrize(
    "missing, expected",
    [
        (None, ["A saknar utgivare", "B saknar kontaktpunkt", "C saknar båda"]),  # the default: either
        ("both", ["C saknar båda"]),
        ("publisher", ["A saknar utgivare", "C saknar båda"]),
        ("contact_point", ["B saknar kontaktpunkt", "C saknar båda"]),
        ("either", ["A saknar utgivare", "B saknar kontaktpunkt", "C saknar båda"]),
    ],
)
def test_each_filter_lists_the_right_datasets(app, four_datasets, missing, expected):
    query = f"?missing={missing}" if missing else ""

    page = app.get(f"/en/actor-registry/todo{query}", headers=_headers()).get_data(as_text=True)

    assert _links(page) == expected
    assert "D har båda" not in page


def test_the_heading_and_the_active_button_follow_the_choice(app, four_datasets):
    page = app.get("/en/actor-registry/todo?missing=either", headers=_headers()).get_data(as_text=True)
    soup = BeautifulSoup(page, "html.parser")

    assert "Datasets missing a publisher or a contact point (3)" in page
    # (the registry's own submenu is also a list of pills; the filter is the other one)
    active = soup.select("ul.nav-pills:not(.registry-submenu) a.nav-link.active")
    assert [a.get_text(strip=True) for a in active] == ["Either (3)"]  # each choice shows how many datasets it lists
    hrefs = [a["href"] for a in soup.select("ul.nav-pills:not(.registry-submenu) a.nav-link")]
    assert any("missing=publisher" in h for h in hrefs) and any("missing=contact_point" in h for h in hrefs)


def test_each_row_says_which_link_is_set(app, four_datasets):
    soup = BeautifulSoup(app.get("/en/actor-registry/todo", headers=_headers()).get_data(as_text=True), "html.parser")
    rows = {row.select_one("td a").get_text(strip=True): row for row in soup.select("table tbody tr")}
    # A row offers a choice only for what it lacks.
    assert rows["A saknar utgivare"].select('select[name^="publisher_for_"]')
    assert not rows["A saknar utgivare"].select('select[name^="contact_point_for_"]')
    assert not rows["B saknar kontaktpunkt"].select('select[name^="publisher_for_"]')
    assert rows["B saknar kontaktpunkt"].select('select[name^="contact_point_for_"]')
    assert len(rows["C saknar båda"].select("select")) == 2


def test_the_filter_is_translated(app, four_datasets):
    page = app.get("/sv/actor-registry/todo?missing=publisher", headers=_headers()).get_data(as_text=True)

    assert "Datamängder utan utgivare (2)" in page
    assert "Visa datamängder som saknar" in page and "Att åtgärda" in page


def test_an_unknown_filter_is_a_404(app, four_datasets):
    assert app.get("/actor-registry/todo?missing=bogus", headers=_headers(), expect_errors=True).status_code == 404


@pytest.mark.parametrize("old, new", [
    ("/actors?missing=publisher", "/actor-registry/todo?missing=publisher"),
    ("/actors/unlinked-datasets", "/actor-registry/todo?missing=both"),
    ("/actors/unlinked-datasets?missing=contact_point&page=2", "/actor-registry/todo?missing=contact_point&page=2"),
])
def test_the_old_addresses_lead_to_the_new_page(app, old, new):
    response = app.get(old, headers=_headers(), follow_redirects=False)
    assert response.status_code == 301
    assert response.headers["Location"].endswith(new)


def test_pagination_keeps_the_choice(app, org):
    for n in range(25):
        _dataset(org, f"Saknar {n:02d}")

    first = app.get("/en/actor-registry/todo?missing=publisher", headers=_headers()).get_data(as_text=True)
    second = app.get("/en/actor-registry/todo?missing=publisher&page=2", headers=_headers()).get_data(as_text=True)

    assert len(_links(first)) == 20 and len(_links(second)) == 5
    assert "missing=publisher" in first and "page=2" in first  # the pager link carries both


def test_a_page_after_the_last_goes_to_the_last(app, org):
    for n in range(3):
        _dataset(org, f"Saknar {n:02d}")
    response = app.get("/actor-registry/todo?missing=publisher&page=9", headers=_headers(), follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/actor-registry/todo?missing=publisher&page=1#todo-list")


def test_a_user_who_may_edit_none_sees_none_in_every_mode(app, org):
    # To do lists only what the user may edit (2026-12-14): a member who may only read the organisation's datasets,
    # private ones too, and an outsider see none of them, as the number in the menu counts none.
    _dataset(org, "Publik utan allt")
    _dataset(org, "Hemlig utan allt", private=True)
    member = factories.UserWithToken()
    helpers.call_action("organization_member_create", context={"user": factories.Sysadmin()["name"]},
                        id=org["id"], username=member["name"], role="member")
    for user in (factories.UserWithToken(), member):
        for missing in ("both", "publisher", "contact_point", "either"):
            html = app.get(f"/actor-registry/todo?missing={missing}",
                           headers={"Authorization": user["token"]}).get_data(as_text=True)
            assert "Publik utan allt" not in html and "Hemlig utan allt" not in html, missing
            assert "data-assign-links" not in html and "(0)" in html


def test_the_empty_state_says_so(app, org):
    page = app.get("/en/actor-registry/todo?missing=contact_point", headers=_headers()).get_data(as_text=True)
    assert "Nothing to do here." in page


def test_the_publishers_page_no_longer_has_the_list(app, four_datasets):
    page = app.get("/en/actors", headers=_headers()).get_data(as_text=True)
    assert "C saknar båda" not in page and "Missing:" not in page
