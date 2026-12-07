"""0.9.0: a catalogue's own contact fields (ckanext.actor_registry.migrate.contact_fields) in "Migrate to Actor
Registry": the setting, the order of the sources, the fingerprint, linking with phone and web address, extras without a
schema and fields of a Scheming schema, and the page and the export once a dataset has a contact point."""

import json
import uuid

import pytest

from ckan import model as ckan_model
from ckan.tests import factories, helpers

from ckanext.actor_registry import contact_fields, contact_migration as cm, schema_tool
from ckanext.actor_registry.plugin import ActorRegistryPlugin

SETTING = "name:contact_point_name email:contact_point_email phone:contact_point_phone url:contact_point_url " \
          "address:contact_point_address ; name:contact_name email:contact_email"
SETS = contact_fields.parse(SETTING)


def _row(fields=None, **values):
    return dict({field: "" for field in cm.SOURCE_FIELDS}, **values, **{cm.FIELD_VALUES: fields or {}})


# --- The setting ---------------------------------------------------------------------------


def test_the_setting_is_read_as_sets_in_order():
    assert SETS == [
        {"name": "contact_point_name", "email": "contact_point_email", "phone": "contact_point_phone",
         "url": "contact_point_url", "address": "contact_point_address"},
        {"name": "contact_name", "email": "contact_email"}]
    assert contact_fields.field_names(SETS)[-2:] == ["contact_name", "contact_email"]


@pytest.mark.parametrize("value", ["", "   ", " ; ", None])
def test_an_empty_setting_reads_no_fields(value):
    assert contact_fields.parse(value) == []


@pytest.mark.parametrize("value, message", [
    ("contact_point_name", "is not detail:field"),
    ("title:contact_point_name", "is not detail:field"),
    ("name:contact'point", "is not a field name"),
    ("name:a name:b", "given twice"),
    ("phone:contact_point_phone", "neither a name nor an email"),
    ("name:maintainer phone:contact_phone", "CKAN's own dataset fields"),
    ("name:contact", "a field of the registry or ckanext-dcat"),
    ("name:desk email:contact_point_ids", "a field of the registry or ckanext-dcat"),
])
def test_a_mistake_in_the_setting_is_named(value, message):
    with pytest.raises(contact_fields.ContactFieldsError, match=message):
        contact_fields.parse(value)


def test_a_mistake_in_the_setting_stops_ckan_at_start():
    with pytest.raises(contact_fields.ContactFieldsError):
        ActorRegistryPlugin().update_config({contact_fields.OPTION: "phone:contact_point_phone"})


# --- The rules, without a database -----------------------------------------------------------


def test_the_fields_are_the_source_after_dcat_and_before_maintainer():
    fields = {"contact_point_name": "Open Data Desk", "contact_point_email": "Desk@Example.org",
              "contact_point_phone": "+46 40 34 10 00", "contact_point_url": "https://example.org/desk",
              "contact_point_address": "Main Street 1"}
    details = cm.contact_source(_row(fields, maintainer="GIS Support"), SETS)
    assert (details["source"], details["source_field"], details["name"], details["email"]) == (
        "contact_fields", "contact_point_name", "Open Data Desk", "desk@example.org")
    assert (details["phone"], details["url"], details["address"]) == (
        "+46 40 34 10 00", "https://example.org/desk", "Main Street 1")
    assert details["also"] is None
    dcat = json.dumps([{"name": "Dcat Desk", "email": "dcat@example.org"}])
    assert cm.contact_source(_row(fields, contact=dcat), SETS)["source"] == "contact"


def test_the_first_set_with_a_name_or_an_email_is_used():
    details = cm.contact_source(_row({"contact_point_phone": "+46 40 34 10 00", "contact_email": "old@example.org"}),
                                SETS)
    assert (details["source_field"], details["email"], details["phone"]) == ("contact_email", "old@example.org", "")


def test_without_values_in_the_fields_maintainer_is_the_source():
    details = cm.contact_source(_row({"contact_point_name": " "}, maintainer="Desk"), SETS)
    assert details["source"] == "maintainer" and details["phone"] == "" and details["source_field"] == ""


def test_without_the_setting_the_fields_are_not_read():
    assert cm.contact_source(_row({"contact_point_name": "Desk"}), []) is None


def test_the_fingerprint_follows_the_fields_and_is_unchanged_without_values():
    before = cm.fingerprint(_row(maintainer="Desk"), [])
    assert cm.fingerprint(_row({"contact_point_name": ""}, maintainer="Desk"), SETS) == before
    named = cm.fingerprint(_row({"contact_point_name": "Desk"}, maintainer="Desk"), SETS)
    assert named != before
    assert cm.fingerprint(_row({"contact_point_name": "Desk", "contact_point_phone": "1"}, maintainer="Desk"),
                          SETS) != named


def test_the_most_common_valid_phone_wins_over_invalid_ones():
    items = [{"phone": "n/a"}, {"phone": "n/a"}, {"phone": "+46 40  34 10 00"}, {"phone": "+46 40 34 10 00"},
             {"phone": ""}, {"url": "https://example.org"}]
    assert cm.most_common_usable(items, "phone") == "+46 40 34 10 00"
    assert cm.most_common_usable(items, "url") == "https://example.org"
    assert cm.most_common_usable([{"phone": "n/a"}], "phone") == ""
    too_long = "1" * 101   # a valid phone format, but longer than a contact point keeps
    assert cm.most_common_usable([{"phone": too_long}, {"phone": too_long}, {"phone": "040-34 10 00"}],
                                 "phone") == "040-34 10 00"


def test_an_address_the_url_parser_refuses_is_left_out_not_raised():
    from ckan.plugins import toolkit
    from ckanext.actor_registry import validation
    assert cm.most_common_usable([{"url": "https://[example.org"}], "url") == ""
    with pytest.raises(toolkit.Invalid):
        validation.valid_url("https://[example.org", {})
    with pytest.raises(toolkit.Invalid):
        validation.valid_uri("https://[example.org", {})


def test_a_label_is_taken_from_the_datasets_own_type(monkeypatch):
    import ckanext.scheming.helpers as scheming_helpers
    monkeypatch.setattr(scheming_helpers, "scheming_dataset_schemas", lambda: {
        "dataset": {"dataset_fields": [{"field_name": "contact_name", "label": "Customer service"}]},
        "service": {"dataset_fields": [{"field_name": "contact_name", "label": "Press contact"}]},
        "other": {"dataset_fields": [{"field_name": "title", "label": "Title"}]}})
    labels = cm._field_labels(["dataset", "service", "other"])
    assert labels["dataset"]["contact_name"] == "Customer service"
    assert labels["service"]["contact_name"] == "Press contact"
    assert "contact_name" not in labels["other"]


def test_the_values_of_the_fields_are_stored_with_a_decision():
    values = cm.source_values(_row({"contact_point_name": "Desk", "contact_point_phone": "+46 1"}), SETS)
    assert values == ["", "", "", "", "", "contact_point_name: Desk; contact_point_phone: +46 1"]
    decision = cm.MigrationDecision(source_values=json.dumps(cm._values_list(cm._values_dict(values))))
    assert decision.values()["contact_fields"] == "contact_point_name: Desk; contact_point_phone: +46 1"
    assert decision.values()["contact"] == ""


def test_the_schema_tool_keeps_the_fields_as_legacy_fields():
    source = {"dataset_type": "dataset", "dataset_fields": [
        {"field_name": "title"}, {"field_name": "contact_point_name", "required": True},
        {"field_name": "contact_point_email"}, {"field_name": "notes"}]}
    schema, note = schema_tool.with_registry_contact_points(
        source, contact_fields=schema_tool.contact_field_names(SETTING))
    names = [field["field_name"] for field in schema["dataset_fields"]]
    assert names == ["title", "contact_point_name", "contact_point_email", "contact_point_ids", "notes"]
    name_field = schema["dataset_fields"][1]
    assert name_field["display_snippet"] == name_field["form_snippet"] == "legacy_contact.html"
    assert "required" not in name_field
    assert "contact_point_name, contact_point_email" in note


def test_the_schema_tool_keeps_a_text_area_as_a_text_area():
    source = {"dataset_type": "dataset", "dataset_fields": [
        {"field_name": "title"}, {"field_name": "desk_name"},
        {"field_name": "postal_address", "form_snippet": "textarea.html"}]}
    schema, _note = schema_tool.with_registry_contact_points(
        source, contact_fields=schema_tool.contact_field_names("name:desk_name address:postal_address"))
    address = schema["dataset_fields"][2]
    assert (address["form_snippet"], address["legacy_form_snippet"]) == ("legacy_contact.html", "textarea.html")
    assert "legacy_form_snippet" not in schema["dataset_fields"][1]


def test_the_schema_tool_names_a_mistake_in_the_setting():
    with pytest.raises(schema_tool.SchemaToolError, match="neither a name nor an email"):
        schema_tool.contact_field_names("phone:contact_point_phone")


# --- With a database -------------------------------------------------------------------------

integration = [
    pytest.mark.integration,
    pytest.mark.ckan_config("ckan.plugins", "dcat actor_registry scheming_datasets"),
    pytest.mark.ckan_config(
        "scheming.dataset_schemas", "ckanext.actor_registry.tests.fixtures:contact_fields_schema.yaml"),
    pytest.mark.ckan_config("scheming.presets", "ckanext.scheming:presets.json"),
    pytest.mark.ckan_config("ckanext.dcat.rdf.profiles", "actor_registry_euro_dcat_ap_3"),
    pytest.mark.ckan_config(contact_fields.OPTION, SETTING),
    pytest.mark.usefixtures("with_plugins", "clean_db", "actor_registry_db", "restore_option"),
]


def _page_mark(test):
    """Integration marks for tests that go through the test client."""
    for mark in reversed(integration):
        test = mark(test)
    return test


def _mark(test):
    """Integration marks for tests that call the module directly (they need a request context for url_for)."""
    return _page_mark(pytest.mark.usefixtures("with_request_context")(test))


def _dataset(**fields):
    sysadmin = factories.Sysadmin()
    org = factories.Organization()
    return helpers.call_action(
        "package_create", context={"user": sysadmin["name"]}, name=f"d-{uuid.uuid4().hex[:12]}",
        title=fields.pop("title", "Bathing sites"), notes="Water samples.", owner_org=org["id"], **fields)


def _set_extras(dataset_id, **values):
    """Extras outside the schema, written straight into the database, as a harvester or an old import may have."""
    package = ckan_model.Package.get(dataset_id)
    package.extras = dict(package.extras, **values)
    ckan_model.Session.commit()
    from ckan.lib.search import rebuild
    rebuild(dataset_id)


@_mark
def test_fields_of_the_schema_are_migrated_with_phone_and_never_changed():
    sysadmin = factories.Sysadmin()
    first = _dataset(contact_point_name="Open Data Desk", contact_point_email="desk@example.org",
                     contact_point_phone="+46 40 34 10 00", maintainer="GIS Support")
    second = _dataset(contact_point_name="Opendata", contact_point_email="DESK@example.org")
    [candidate] = cm.survey(sysadmin["name"])["candidates"]
    assert candidate["email"] == "desk@example.org" and len(candidate["datasets"]) == 2
    assert {item["source"] for item in candidate["datasets"]} == {"contact_fields"}
    linked, failures, contact = cm.apply(sysadmin["name"], "create", [first["id"], second["id"]],
                                         name="Open Data Desk", email="desk@example.org")
    assert failures == [] and len(linked) == 2
    assert (contact.email, contact.phone) == ("desk@example.org", "+46 40 34 10 00")
    shown = helpers.call_action("package_show", id=first["id"])
    assert shown["contact_point_ids"] == [contact.id]
    assert (shown["contact_point_name"], shown["contact_point_phone"]) == ("Open Data Desk", "+46 40 34 10 00")


@_mark
def test_extras_outside_the_schema_and_a_second_set_are_read():
    sysadmin = factories.Sysadmin()
    dataset = _dataset()
    _set_extras(dataset["id"], contact_name="Water Office", contact_email="water@example.org",
                contact_point_phone="+46 40 34 10 00")
    [candidate] = cm.survey(sysadmin["name"])["candidates"]
    [item] = candidate["datasets"]
    assert (item["source_field"], item["name"], item["email"], item["phone"]) == (
        "contact_name", "Water Office", "water@example.org", "")
    assert item["source_label"] is None   # outside the schema: the page shows the field's name
    linked, failures, _contact = cm.apply(sysadmin["name"], "create", [dataset["id"]],
                                          name="Water Office", email="water@example.org")
    assert failures == [] and len(linked) == 1
    stored = ckan_model.Package.get(dataset["id"]).extras
    assert (stored["contact_name"], stored["contact_email"]) == ("Water Office", "water@example.org")


@_mark
def test_an_unusable_phone_is_left_out_of_the_new_contact_point():
    sysadmin = factories.Sysadmin()
    dataset = _dataset(contact_point_name="Desk", contact_point_email="desk@example.org", contact_point_phone="n/a")
    _linked, _failures, contact = cm.apply(sysadmin["name"], "create", [dataset["id"]],
                                           name="Desk", email="desk@example.org")
    assert contact is not None and contact.phone == ""


@_mark
def test_a_phone_that_is_too_long_is_left_out_rather_than_stopping_the_contact_point():
    contact = cm._new_contact_point("Desk", "", phone="040-34 10 00 / " * 8)
    assert contact.name == "Desk" and contact.phone == ""


@_mark
def test_a_change_in_the_fields_lists_a_skipped_dataset_again():
    sysadmin = factories.Sysadmin()
    dataset = _dataset(contact_point_name="Desk", contact_point_email="desk@example.org")
    cm.apply(sysadmin["name"], "skip", [dataset["id"]])
    assert cm.survey(sysadmin["name"])["counts"]["skipped"] == 1
    helpers.call_action("package_patch", context={"user": sysadmin["name"]}, id=dataset["id"],
                        contact_point_phone="+46 40 34 10 00")
    counts = cm.survey(sysadmin["name"])["counts"]
    assert (counts["skipped"], counts["remaining"]) == (0, 1)


@_page_mark
def test_the_page_shows_the_field_and_its_details(app):
    sysadmin = factories.SysadminWithToken()
    _dataset(title="Bathing sites", contact_point_name="Open Data Desk", contact_point_email="desk@example.org",
             contact_point_phone="+46 40 34 10 00")
    html = app.get("/actor-registry/migrate", headers={"Authorization": sysadmin["token"]}).get_data(as_text=True)
    assert 'data-source="contact_fields"' in html and "<td>Contact name</td>" in html   # the schema's label
    assert '<small class="text-muted" data-contact-detail>+46 40 34 10 00</small>' in html
    assert "data-new-details" in html


def _exported_contacts(dataset_id):
    """The dataset's contact points in the DCAT export, as sorted (name, email, phone, url) tuples."""
    from rdflib import Graph
    from rdflib.namespace import RDF
    from ckanext.dcat.profiles import DCAT
    from ckanext.actor_registry.profiles import VCARD
    graph = Graph().parse(data=helpers.call_action("dcat_dataset_show", id=dataset_id, format="ttl"), format="ttl")
    dataset_ref = next(graph.subjects(RDF.type, DCAT.Dataset))

    def one(node, predicate):
        return str(next(graph.objects(node, predicate), "")) if node is not None else ""

    return sorted((one(contact, VCARD.fn), one(contact, VCARD.hasEmail),
                   one(next(graph.objects(contact, VCARD.hasTelephone), None), VCARD.hasValue),
                   one(contact, VCARD.hasURL))
                  for contact in graph.objects(dataset_ref, DCAT.contactPoint))


@_page_mark
def test_before_linking_the_shown_fields_are_exported_as_a_contact_point(app):
    dataset = _dataset(contact_point_name="Water Desk", contact_point_email="water@example.org",
                       contact_point_phone="+46 40 34 10 00", maintainer="GIS Support")
    assert _exported_contacts(dataset["id"]) == [   # as the page shows both
        ("GIS Support", "", "", ""), ("Water Desk", "mailto:water@example.org", "tel:+4640341000", "")]


@_page_mark
def test_a_field_the_page_does_not_show_is_not_exported(app):
    dataset = _dataset(contact_point_name="Water Desk", contact_point_url="https://example.org/hidden")
    assert _exported_contacts(dataset["id"]) == [("Water Desk", "", "", "")]


@_page_mark
def test_the_same_contact_in_own_fields_and_maintainer_is_exported_once(app):
    dataset = _dataset(contact_point_name="Water Desk", contact_point_email="water@example.org",
                       maintainer="water desk", maintainer_email="Water@example.org")
    assert len(_exported_contacts(dataset["id"])) == 1


@_page_mark
def test_an_own_contact_with_no_usable_detail_is_not_exported(app):
    dataset = _dataset(contact_point_email="n/a")
    assert _exported_contacts(dataset["id"]) == []


@_page_mark
def test_a_set_with_a_dcat_extra_is_exported_as_one_contact_point(app, ckan_config, monkeypatch):
    monkeypatch.setitem(ckan_config, contact_fields.OPTION, "name:contact_point_name email:contact_email")
    without_email = _dataset(contact_point_name="Water Desk")
    assert _exported_contacts(without_email["id"]) == [("Water Desk", "", "", "")]
    with_email = _dataset(contact_point_name="Water Desk", contact_email="water@example.org")
    assert _exported_contacts(with_email["id"]) == [("Water Desk", "mailto:water@example.org", "", "")]


@_page_mark
def test_a_multi_line_address_is_edited_in_a_text_area(app):
    sysadmin = factories.SysadminWithToken()
    dataset = _dataset(contact_point_name="Desk", contact_point_address="Main Street 1\nRiverton")
    html = app.get("/dataset/edit/" + dataset["name"], headers={"Authorization": sysadmin["token"]}).get_data(as_text=True)
    from bs4 import BeautifulSoup
    area = BeautifulSoup(html, "html.parser").find("textarea", attrs={"name": "contact_point_address"})
    assert area is not None and area.get_text().strip() == "Main Street 1\nRiverton"


@_page_mark
def test_once_linked_the_fields_leave_the_page_and_the_export(app):
    from rdflib import Graph
    sysadmin = factories.SysadminWithToken()
    dataset = _dataset(contact_point_name="Open Data Desk", contact_point_email="desk@example.org")
    _set_extras(dataset["id"], contact_name="Water Office")

    def page():
        return app.get("/dataset/" + dataset["name"], headers={"Authorization": sysadmin["token"]}).get_data(as_text=True)

    assert "data-legacy-contact-row" in page() and "Open Data Desk" in page()
    with app.flask_app.test_request_context():
        cm.apply(sysadmin["name"], "create", [dataset["id"]], name="Data Desk", email="desk@example.org")
    assert "data-legacy-contact-row" not in page() and "Open Data Desk" not in page()
    shown = helpers.call_action("package_show", id=dataset["id"])
    assert shown["contact_point_name"] == "Open Data Desk"   # stored as it was
    from ckanext.actor_registry.profiles import _without_free_text_contacts
    left = _without_free_text_contacts(dict(shown, extras=[{"key": "contact_name", "value": "Water Office"}]))
    assert "contact_point_name" not in left and "contact_point_email" not in left and left["extras"] == []
    turtle = helpers.call_action("dcat_dataset_show", id=dataset["id"], format="ttl")
    assert "Data Desk" in turtle and "Open Data Desk" not in turtle and len(Graph().parse(data=turtle, format="ttl")) > 0


# --- The export, straight through the profile (0.9.0: the profile builds every free-text contact point) -------------


def _profile_contacts(monkeypatch, setting, schema=None, registry=(), in_use=True, **fields):
    """The contact points the profile exports for a dataset, as sorted (name, email, phone, url, node) tuples, with
    ``schema`` as the dataset's Scheming fields (None: no schema, as CKAN's own page)."""
    from rdflib import Graph, URIRef
    from ckanext.dcat.profiles import DCAT
    from ckanext.actor_registry import profiles
    from ckanext.actor_registry.profiles import VCARD
    monkeypatch.setattr(cm, "field_sets", lambda: contact_fields.parse(setting))
    monkeypatch.setattr(profiles, "_schema_fields", lambda dataset_dict: schema)
    monkeypatch.setattr(profiles, "legacy_contact_fields_in_use", lambda: in_use)
    registry_items = [{"name": "Registry Desk", "email": "registry@example.org", "url": "", "phone": "",
                       "uri": "https://example.org/contact-points/registry"}] if registry else []
    monkeypatch.setattr(profiles.helpers, "contactpoints_display", lambda ids: registry_items if ids else [])
    monkeypatch.setattr(profiles.helpers, "actor_display", lambda actor_id: None)
    profile = profiles.ActorRegistryEuropeanDCATAP3Profile(Graph(), compatibility_mode=False)
    dataset_ref = URIRef("https://example.org/dataset/1")
    dataset = {"id": "1", "name": "bathing-sites", "title": "Bathing sites", "notes": "", "resources": [], "tags": [],
               "extras": [], "contact_point_ids": list(registry)}
    dataset.update(fields)
    profile.graph_from_dataset(dataset, dataset_ref)
    g = profile.g

    def one(node, predicate):
        return str(next(g.objects(node, predicate), "")) if node is not None else ""

    contacts = sorted((one(node, VCARD.fn), one(node, VCARD.hasEmail),
                       one(next(g.objects(node, VCARD.hasTelephone), None), VCARD.hasValue),
                       one(node, VCARD.hasURL), str(node) if isinstance(node, URIRef) else "")
                      for node in g.objects(dataset_ref, DCAT.contactPoint))
    return contacts, g.serialize(format="ttl")


def _shown(*names, hidden=()):
    fields = {name: {"field_name": name, "display_snippet": "legacy_contact.html"} for name in names}
    if "contact" in fields:   # ckanext-dcat's contact is a repeating field
        fields["contact"]["repeating_subfields"] = [{"field_name": "name"}, {"field_name": "email"}]
    fields.update({name: {"field_name": name, "display_snippet": None} for name in hidden})
    return fields


def test_a_hidden_field_is_exported_nowhere(monkeypatch):
    contacts, turtle = _profile_contacts(
        monkeypatch, "name:desk_name email:contact_email", schema=_shown("desk_name", hidden=["contact_email"]),
        desk_name="Water Desk", contact_email="hidden@example.org")
    assert contacts == [("Water Desk", "", "", "", "")] and "hidden@example.org" not in turtle


def test_ckanext_dcats_prefixed_extras_are_never_exported_beside_the_registry_or_once_closed(monkeypatch):
    extras = [{"key": "dcat_contact_email", "value": "old@example.org"}]
    contacts, turtle = _profile_contacts(monkeypatch, "", schema=_shown("title"), registry=["desk"], extras=extras)
    assert [item[0] for item in contacts] == ["Registry Desk"] and "old@example.org" not in turtle
    contacts, turtle = _profile_contacts(monkeypatch, "", schema=None, in_use=False, extras=extras)
    assert contacts == [] and "old@example.org" not in turtle


def test_the_same_contact_is_exported_once_with_every_detail(monkeypatch):
    contacts, _turtle = _profile_contacts(
        monkeypatch, "name:desk_name email:desk_email phone:desk_phone url:desk_url",
        schema=_shown("desk_name", "desk_email", "desk_phone", "desk_url", "maintainer", "maintainer_email"),
        desk_name="Water Desk", desk_email="water@example.org", desk_phone="+46 40 34 10 00",
        desk_url="https://example.org/water", maintainer="Water Desk", maintainer_email="WATER@example.org")
    assert contacts == [("Water Desk", "mailto:water@example.org", "tel:+4640341000", "https://example.org/water", "")]


def test_a_contact_with_only_an_email_is_exported_once(monkeypatch):
    contacts, _turtle = _profile_contacts(
        monkeypatch, "email:desk_email", schema=_shown("desk_email", "maintainer_email", "contact_email"),
        desk_email="desk@example.org", maintainer_email="desk@example.org", contact_email="mailto:desk@example.org")
    assert len(contacts) == 1 and contacts[0][1] == "mailto:desk@example.org"


def test_a_mixed_set_keeps_the_contacts_uri(monkeypatch):
    contacts, _turtle = _profile_contacts(
        monkeypatch, "name:contact_name email:contact_email phone:desk_phone", schema=None,
        extras=[{"key": "contact_uri", "value": "https://example.org/contact(1)"},
                {"key": "contact_name", "value": "Water Desk"}, {"key": "contact_email", "value": "water@example.org"},
                {"key": "desk_phone", "value": "+46 40 34 10 00"}])
    [(name, email, phone, _url, node)] = contacts
    assert (name, email, phone) == ("Water Desk", "mailto:water@example.org", "tel:+4640341000")
    assert node.startswith("https://example.org/contact")   # ckanext-dcat's own cleaning of the URI; phone on it


def test_a_set_with_no_usable_detail_gives_no_contact_point(monkeypatch):
    contacts, turtle = _profile_contacts(monkeypatch, "email:contact_email", schema=None,
                                         extras=[{"key": "contact_email", "value": "n/a"}])
    assert contacts == [] and "n/a" not in turtle


@pytest.mark.parametrize("key", ["dcat_maintainer_email", "dcat_author_email", "dcat_contact_email"])
def test_no_dcat_prefixed_extra_is_exported_beside_the_registry_or_once_closed(monkeypatch, key):
    extras = [{"key": key, "value": "old@example.org"}]
    contacts, turtle = _profile_contacts(monkeypatch, "", schema=None, registry=["desk"], extras=extras)
    assert [item[0] for item in contacts] == ["Registry Desk"] and "old@example.org" not in turtle
    contacts, turtle = _profile_contacts(monkeypatch, "", schema=None, in_use=False, extras=extras)
    assert contacts == [] and "old@example.org" not in turtle


@pytest.mark.parametrize("shown, hidden, expected_name, expected_mbox", [
    ("author", "author_email", "Analysis Unit", None),
    ("author_email", "author", "analysis@example.org", "mailto:analysis@example.org"),
])
def test_the_creator_has_only_the_authors_shown_parts(monkeypatch, shown, hidden, expected_name, expected_mbox):
    from rdflib import URIRef
    from ckanext.dcat.profiles import DCT, FOAF
    _contacts, turtle = _profile_contacts(monkeypatch, "", schema=_shown(shown, hidden=[hidden]),
                                          author="Analysis Unit", author_email="analysis@example.org")
    from rdflib import Graph
    graph = Graph().parse(data=turtle, format="ttl")
    creator = next(graph.objects(URIRef("https://example.org/dataset/1"), DCT.creator))
    assert str(next(graph.objects(creator, FOAF.name))) == expected_name
    assert [str(value) for value in graph.objects(creator, FOAF.mbox)] == ([expected_mbox] if expected_mbox else [])
    assert ("Analysis Unit" in turtle) == (shown == "author")


def test_two_contacts_with_only_translated_names_stay_two(monkeypatch):
    contact = [{"name_translated": {"sv": "Pressjour"}, "uri": "https://example.org/contacts/press"},
               {"name_translated": {"sv": "Vattenjour"}, "uri": "https://example.org/contacts/water"}]
    contacts, turtle = _profile_contacts(monkeypatch, "", schema=_shown("contact"), contact=contact)
    assert sorted(item[4] for item in contacts) == ["https://example.org/contacts/press",
                                                    "https://example.org/contacts/water"]
    assert "Pressjour" in turtle and "Vattenjour" in turtle


def test_a_later_source_names_a_contact_that_only_had_an_email(monkeypatch):
    contacts, _turtle = _profile_contacts(
        monkeypatch, "name:desk_name email:desk_email", schema=_shown("contact", "desk_name", "desk_email"),
        contact=[{"email": "desk@example.org"}], desk_name="Water Service", desk_email="desk@example.org")
    assert [item[:2] for item in contacts] == [("Water Service", "mailto:desk@example.org")]


def test_a_dcat_contact_in_the_extras_is_exported_without_a_schema(monkeypatch):
    contacts, _turtle = _profile_contacts(monkeypatch, "", schema=None,
                                          extras=[{"key": "contact", "value": '[{"name": "Press Desk"}]'}])
    assert [item[0] for item in contacts] == ["Press Desk"]


def test_a_phone_goes_on_a_node_the_dataset_already_links_to():
    from rdflib import Graph, URIRef
    from ckanext.dcat.profiles import DCAT
    from ckanext.dcat.profiles.base import CleanedURIRef
    from ckanext.actor_registry.profiles import ActorRegistryEuropeanDCATAP3Profile, VCARD
    profile = ActorRegistryEuropeanDCATAP3Profile(Graph(), compatibility_mode=False)
    dataset_ref = URIRef("https://example.org/dataset/1")
    node = CleanedURIRef("https://example.org/contact(1)")
    profile.g.add((dataset_ref, DCAT.contactPoint, node))
    profile._add_contact_to_graph(dataset_ref, DCAT.contactPoint,
                                  {"name": "Desk", "uri": "https://example.org/contact(1)", "phone": "+46 40 34 10 00"})
    assert (node, VCARD.hasTelephone, None) in profile.g


def test_a_shown_dcat_prefixed_field_is_exported(monkeypatch):
    contacts, _turtle = _profile_contacts(monkeypatch, "", schema=_shown("dcat_contact_email"),
                                          dcat_contact_email="desk@example.org")
    assert [item[:2] for item in contacts] == [("desk@example.org", "mailto:desk@example.org")]


def test_the_same_contact_keeps_the_translations_of_both(monkeypatch):
    contact = [{"name_translated": {"sv": "Vattenjour"}, "email": "water@example.org"},
               {"name_translated": {"en": "Water desk"}, "email": "water@example.org"}]
    contacts, turtle = _profile_contacts(monkeypatch, "", schema=_shown("contact"), contact=contact)
    assert len(contacts) == 1 and '"Vattenjour"@sv' in turtle and '"Water desk"@en' in turtle


def test_a_translation_only_one_source_has_completes_the_same_contact(monkeypatch):
    contacts, turtle = _profile_contacts(
        monkeypatch, "name:desk_name", schema=_shown("contact", "desk_name"),
        contact=[{"name": "Water Desk", "name_translated": {"sv": "Vattenjour"}}], desk_name="Water Desk")
    assert len(contacts) == 1 and '"Vattenjour"@sv' in turtle


def test_a_contacts_name_and_email_come_from_the_same_field_pair(monkeypatch):
    from rdflib import Graph, URIRef
    from ckanext.dcat.profiles import DCAT
    from ckanext.actor_registry.profiles import VCARD
    contacts, turtle = _profile_contacts(
        monkeypatch, "", schema=_shown("maintainer", "author", "author_email"),
        maintainer="Operations Desk", author="Analysis Unit", author_email="analysis@example.org")
    assert contacts == [("Operations Desk", "", "", "", "")]
    graph = Graph().parse(data=turtle, format="ttl")
    node = next(graph.objects(URIRef("https://example.org/dataset/1"), DCAT.contactPoint))
    assert (node, VCARD.hasEmail, None) not in graph


def test_a_plain_field_called_contact_is_not_ckanext_dcats(monkeypatch):
    from ckanext.actor_registry import profiles
    plain = {"contact": {"field_name": "contact", "display_snippet": "text.html"}}
    monkeypatch.setattr(profiles, "_schema_fields", lambda dataset_dict: plain)
    assert profiles._Shown({"contact": "Quote the case number"}, True).dcat_contacts() == []
    schema, _note = schema_tool.with_registry_contact_points(
        {"dataset_type": "dataset", "dataset_fields": [{"field_name": "title"}, {"field_name": "contact"}]})
    assert [field["field_name"] for field in schema["dataset_fields"]] == ["title", "contact", "contact_point_ids"]
    assert "display_snippet" not in schema["dataset_fields"][1]


def test_a_subfield_without_a_display_snippet_is_exported_as_the_page_shows_it(monkeypatch):
    # ckanext-scheming shows a subfield without a display snippet as text, so the export keeps it.
    schema = _shown("contact")
    schema["contact"]["repeating_subfields"] = [{"field_name": "name"},
                                                {"field_name": "email", "display_snippet": None}]
    contacts, _turtle = _profile_contacts(monkeypatch, "", schema=schema,
                                          contact=[{"name": "Water Desk", "email": "water@example.org"}])
    assert contacts == [("Water Desk", "mailto:water@example.org", "", "", "")]


def test_a_dcat_contact_with_only_a_uri_is_kept(monkeypatch):
    contacts, _turtle = _profile_contacts(
        monkeypatch, "", schema=_shown("contact"),
        contact=[{"uri": "https://example.org/contacts/desk", "url": "https://example.org/desk"}])
    assert contacts == [("", "", "", "https://example.org/desk", "https://example.org/contacts/desk")]


def test_once_closed_no_free_text_field_but_dcats_contact_is_exported(monkeypatch):
    # ckanext.actor_registry.legacy_contact_fields = false: the free-text fields are never exported, whatever their
    # snippet (the documented setting); ckanext-dcat's contact without the legacy snippet still is.
    plain = {name: {"field_name": name, "display_snippet": "text.html"} for name in ("desk_name", "author")}
    plain["contact"] = {"field_name": "contact", "repeating_subfields": [{"field_name": "name"}]}
    contacts, turtle = _profile_contacts(monkeypatch, "name:desk_name", schema=plain, in_use=False,
                                         desk_name="Water Desk", author="Analysis Unit",
                                         contact=[{"name": "Press Office"}])
    assert contacts == [("Press Office", "", "", "", "")] and "Analysis Unit" not in turtle


def test_two_entries_with_one_uri_keep_both_names(monkeypatch):
    _contacts, turtle = _profile_contacts(
        monkeypatch, "", schema=_shown("contact"),
        contact=[{"name": "Press", "uri": "https://example.org/contacts/desk"},
                 {"name": "Water", "uri": "https://example.org/contacts/desk"}])
    assert "Press" in turtle and "Water" in turtle


def test_without_a_schema_an_empty_ckan_field_is_not_replaced_by_a_dcat_extra(monkeypatch):
    contacts, turtle = _profile_contacts(
        monkeypatch, "", schema=None, maintainer=None, maintainer_email=None, author=None, author_email=None,
        extras=[{"key": "dcat_maintainer_email", "value": "old@example.org"}])
    assert contacts == [] and "old@example.org" not in turtle


def test_a_hidden_dcat_extra_does_not_stand_in_for_a_shown_field(monkeypatch):
    contacts, turtle = _profile_contacts(
        monkeypatch, "", schema=_shown("author", "author_email"), author="",
        extras=[{"key": "dcat_author_email", "value": "hidden@example.org"}])
    assert contacts == [] and "hidden@example.org" not in turtle
