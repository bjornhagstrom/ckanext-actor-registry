import json

from flask import g
from markupsafe import Markup

import ckan.plugins.toolkit as toolkit

from ckanext.actor_registry import language, model
from ckanext.actor_registry.rdf import telephone_uri


def contactpoints_choices(field=None):
    # Inactive contact points are valid choices for Scheming, so a dataset that
    # already has one can still be saved; actor_registry_contactpoints_exist
    # stops new use of them, with a message that names them.
    return [
        {"value": item.id, "label": item.display_name}
        for item in model.all_contact_points(include_inactive=True)
    ]


def contactpoints_unavailable(selected):
    """The selected contact points the form cannot offer as normal choices:
    ``{"id", "name", "state"}`` with state ``inactive`` or ``missing``."""
    result = []
    for contact_id in _id_list(selected):
        item = model.get_contact_point(contact_id)
        if item is None:
            result.append({"id": contact_id, "name": "", "state": "missing"})
        elif not item.active:
            result.append({"id": contact_id, "name": item.display_name, "default_name": item.name, "state": "inactive",
                           "record": item.as_dict()})
    return result


def contactpoints_grouped_choices():
    user = getattr(g, "userobj", None)
    recent = model.recent_contact_points(getattr(user, "id", None), limit=3)
    recent_ids = {item.id for item in recent}
    return {
        "recent": [item.as_dict() for item in recent],
        "alphabetical": [
            item.as_dict() for item in model.all_contact_points() if item.id not in recent_ids
        ],
    }


def contactpoints_resolve(ids):
    return [item.as_dict() for contact_id in _id_list(ids) if (item := model.get_contact_point(contact_id))]


def actors_choices(field=None):
    # Inactive publishers are valid choices for Scheming, so a dataset that
    # already has one can still be saved; actor_registry_actor_exists stops
    # new use of them. The form lists only active ones.
    return [{"value": item.id, "label": item.display_name} for item in model.all_actors(include_inactive=True)]


def active_actors_choices():
    """Active publishers only, for pickers that offer new choices."""
    return [{"value": item.id, "label": item.display_name} for item in model.all_actors()]


def actor_unavailable(selected):
    """The selected publisher if the form cannot offer it as a normal choice:
    ``{"id", "name", "state"}`` with state ``inactive`` or ``missing``, or None."""
    if not selected:
        return None
    item = model.get_actor(selected)
    if item is None:
        return {"id": selected, "name": "", "state": "missing"}
    if not item.active:
        return {"id": selected, "name": item.display_name, "default_name": item.name, "state": "inactive",
                "record": item.as_dict()}
    return None


def actors_resolve(ids):
    return [item.as_dict() for actor_id in _id_list(ids) if (item := model.get_actor(actor_id))]


def _id_list(value):
    """Normalise a stored multi-value field (list, JSON string or bare id)."""
    if not value:
        return []
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith("["):
            try:
                value = json.loads(stripped)
            except ValueError:
                return []
        else:
            value = [stripped]
    return [str(item) for item in value if item]


def actor_display(actor_id):
    """The publisher a dataset shows AND exports (the DCAT profile uses this
    too: what visitors see is what is exported), or None.

    A merged publisher is followed to the one it was merged into. An inactive
    publisher is still the dataset's publisher until someone replaces it, so
    it is shown and exported. A missing reference yields None (the DCAT export
    then falls back to the organization).
    """
    seen = set()
    actor = model.get_actor(actor_id) if actor_id else None
    while actor and not actor.active and actor.merged_into_id and actor.id not in seen:
        seen.add(actor.id)
        target = model.get_actor(actor.merged_into_id)
        if target is None:
            break
        actor = target
    return actor.as_dict() if actor else None


def contactpoints_display(ids):
    """The contact points a dataset shows AND exports (see actor_display).

    An inactive contact point stays until someone replaces it, so it is shown
    and exported; missing ones are skipped. Never returns ids.
    """
    return contactpoints_resolve(ids)


def preferred_publisher_actor_id():
    user = getattr(g, "userobj", None)
    actor = model.preferred_publisher(getattr(user, "id", None))
    return actor.id if actor else ""


def contactpoints_tel_uri(phone):
    return telephone_uri(phone)


def can_migrate():
    """Whether the current user may use "Migrate to Actor Registry" (a tab)."""
    from ckanext.actor_registry import contact_migration
    user = getattr(g, "user", None)
    return bool(user) and contact_migration.can_migrate(user)


LEGACY_CONTACT_FIELDS_OPTION = "ckanext.actor_registry.legacy_contact_fields"


def legacy_contact_fields_in_use():
    """Whether CKAN's own contact fields (Maintainer, Author) are still in use.

    False once the migration to the registry is closed: the fields are then
    hidden (in schemas that use the legacy_contact.html snippets) and not
    exported. A declared bool option, also changeable at runtime by "Close
    the migration" (config_option_update), so the value can be a bool, a
    string saved at runtime, or "" (see below).
    """
    value = toolkit.config.get(LEGACY_CONTACT_FIELDS_OPTION, True)
    if isinstance(value, bool):
        return value
    if value is None:
        return True
    # CKAN's app_globals.reset() turns a false ini value into "" when nothing
    # has been saved at runtime, so an empty value means false here. Anything
    # else follows CKAN's rule for booleans (only these words are true).
    return str(value).strip().lower() in ("true", "yes", "t", "y", "1", "on")


# The old free-text fields that `ckan actor-registry schema` keeps beside the registry's fields, by their snippet, and the
# registry field that takes over from each. CKAN's own contact fields and ckanext-dcat's contact go with the contact
# points, ckanext-dcat's publisher with the registry's publisher.
LEGACY_PUBLISHER_SNIPPET = "legacy_dcat_publisher.html"


def _filled(value):
    if isinstance(value, dict):
        return any(_filled(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return any(_filled(item) for item in value)
    return value is not None and str(value).strip() != ""


def legacy_has_value(field, data):
    """Whether an old free-text field holds anything: its value, or the flattened keys a repeating field is sent as
    (``contact-0-name``) after a form with an error."""
    data = data or {}
    name = field.get("field_name")
    if _filled(data.get(name)):
        return True
    prefix = "%s-" % name
    return any(_filled(value) for key, value in data.items() if isinstance(key, str) and key.startswith(prefix))


def legacy_registry_has_value(field, data):
    """Whether the registry field that takes over from this old field has a value on the dataset."""
    data = data or {}
    if field.get("form_snippet") == LEGACY_PUBLISHER_SNIPPET or field.get("display_snippet") == LEGACY_PUBLISHER_SNIPPET:
        return bool(actor_display(data.get("publisher_actor_id")))
    return bool(contactpoints_display(data.get("contact_point_ids")))


def legacy_editable(field, data, errors=None):
    """Whether the form shows an old free-text field to edit. Only to correct a stored value that fails validation, or
    while the migration is open, the registry field is empty and the old field holds something: then the editor is asked
    to move it. Otherwise the field is hidden (its stored value is sent along unchanged); a dataset without old details
    only gets the registry's field."""
    if (errors or {}).get(field.get("field_name")):
        return True
    return legacy_contact_fields_in_use() and not legacy_registry_has_value(field, data) and legacy_has_value(field, data)


def has_contact_points(data):
    """Whether the dataset has registry contact points (they then replace ckanext-dcat's contact on the page, as in the
    export)."""
    return bool(contactpoints_display((data or {}).get("contact_point_ids")))


def legacy_shown_on_page(field, data):
    """Whether the dataset page (and so the export) shows an old free-text field: while the migration is open and the
    registry field is empty."""
    return legacy_contact_fields_in_use() and not legacy_registry_has_value(field, data)


def is_sysadmin():
    user = toolkit.current_user
    return bool(user and getattr(user, "is_authenticated", False) and getattr(user, "sysadmin", False))


def legacy_notice_once(kind):
    """True the first time in a request for ``kind`` (``contact``, ``publisher``): CKAN's four own contact fields share one
    notice, shown at the first of them the form shows."""
    shown = g.__dict__.setdefault("_actor_registry_legacy_notices", set())
    if kind in shown:
        return False
    shown.add(kind)
    return True


def _once_per_request(key, compute):
    """The navigation asks for the same counts on every registry page, and some pages ask twice. The migration and the
    clean-up page hand over what they computed themselves (prime_counts), so those two pages do not survey twice for it."""
    cache = g.__dict__.setdefault("_actor_registry_counts", {})
    if key not in cache:
        cache[key] = compute()
    return cache[key]


def cleanup_count():
    """Entries on the clean-up page for the current user (0 when not allowed)."""
    from ckanext.actor_registry import cleanup, contact_migration
    user = getattr(g, "user", None)
    if not user or not contact_migration.can_migrate(user):
        return 0
    return _once_per_request("cleanup", lambda: cleanup.count(user))


def prime_counts(**counts):
    """A page that has just computed its own survey hands the numbers to the navigation, which would compute them again."""
    cache = g.__dict__.setdefault("_actor_registry_counts", {})
    cache.update(counts)


def migration_counts():
    """The migration's numbers for the current user: ``{"remaining", "skipped", ...}`` as in
    ``contact_migration.survey`` (all 0 when not allowed)."""
    from ckanext.actor_registry import contact_migration
    user = getattr(g, "user", None)
    if not user or not contact_migration.can_migrate(user):
        return {"remaining": 0, "skipped": 0}
    return _once_per_request("migration", lambda: contact_migration.survey(user)["counts"])


def migration_remaining_count():
    """Datasets that still wait to be migrated, for the current user (0 when not allowed)."""
    return migration_counts()["remaining"]



def contact_point_label(item):
    """A contact point in a list of choices: its name, with its email in brackets only when the email says something the
    name does not. A contact point named after its address read "desk@example.org (desk@example.org)" (2026-12-06)."""
    name, email = (item.display_name or "").strip(), (item.email or "").strip()
    return "{} ({})".format(name, email) if email and email.casefold() != name.casefold() else name


def todo_count():
    """Datasets the current user may edit that lack a publisher or a contact point, for the
    number next to "To do" (0 when they may edit none)."""
    from ckanext.actor_registry import contact_migration
    user = getattr(g, "user", None)
    if not user or not contact_migration.can_migrate(user):
        return 0

    def count():
        all_datasets, org_ids = contact_migration.editable_scope(user)
        from ckanext.actor_registry import cleanup
        return model.linked_datasets("either", [], is_sysadmin=True, per_page=1,
                                     only_org_ids=None if all_datasets else org_ids,
                                     field_types=cleanup.field_types())[1]
    return _once_per_request("todo", count)


def nav_item(endpoint, prefix, label, icon, count=0, pills=False):
    """One entry of a navigation. It is active on its own page and on the pages under it (whose endpoint names start
    with ``prefix``), and has a small number next to the label when something waits. ``pills`` makes an entry of
    the submenu (Bootstrap pills) instead of an Administration tab."""
    from flask import request
    # ``prefix`` may be a tuple: To do also covers the clean-up page, Contact points the migration (0.6.0).
    active = (request.endpoint or "").startswith(tuple(prefix) if isinstance(prefix, (list, tuple)) else prefix)
    badge = Markup(' <span class="badge text-bg-warning" data-nav-count>{}</span>').format(count) if count else ""
    link = Markup('<i class="fa fa-{}"></i> {}{}').format(icon, label, badge)
    if pills:
        return Markup('<li class="nav-item"><a class="nav-link{}" href="{}"{}>{}</a></li>').format(
            " active" if active else "", toolkit.url_for(endpoint),
            Markup(' aria-current="page"') if active else "", link)
    return Markup('<li{}><a href="{}">{}</a></li>').format(
        Markup(' class="active"') if active else "", toolkit.url_for(endpoint), link)


def admin_tab_enabled():
    """Whether Administration (/ckan-admin) has one tab that leads to the registry."""
    return toolkit.asbool(toolkit.config.get("ckanext.actor_registry.admin_tab", True))


def default_language():
    """The portal's default language code, the language of a record's default name (0.7.0)."""
    return language.default_language()


def translation_languages():
    """``[(code, name)]``: the languages a name can be translated into in the dataset form's quick panels (0.7.0)."""
    return [(code, language.language_name(code)) for code in language.offered_languages()]
