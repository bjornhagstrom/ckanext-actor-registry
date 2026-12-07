"""The setting ``ckanext.actor_registry.migrate.contact_fields``: other fields that hold a dataset's contact details.

Some catalogues keep the contact in fields of their own (extras, or fields of a
Scheming schema), such as ``contact_point_name`` and ``contact_point_email``.
The setting names them, so that the migration reads them too::

    ckanext.actor_registry.migrate.contact_fields =
        name:contact_point_name email:contact_point_email phone:contact_point_phone ;
        name:contact_name email:contact_email

A set is a list of ``detail:field`` pairs; sets are separated by ``;`` and the
first set with a name or an email on a dataset is used. ``name``, ``email``,
``phone`` and ``url`` are copied to a new contact point; ``address`` is only
shown to the editor, as the registry has no field for it. Every set needs a
``name`` or an ``email``. Empty (the default): no other fields are read.

No CKAN imports here: ``python -m ckanext.actor_registry.schema_tool`` uses this
without a CKAN configuration.
"""

import re

OPTION = "ckanext.actor_registry.migrate.contact_fields"
COPIED = ("name", "email", "phone", "url")
DETAILS = COPIED + ("address",)
_FIELD_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$")
# CKAN's own dataset columns: not extras, so the migration would never read them here. Maintainer and Author are read
# anyway, after the sets.
CKAN_COLUMNS = ("id", "name", "title", "version", "url", "notes", "license_id", "author", "author_email", "maintainer",
                "maintainer_email", "state", "type", "owner_org", "private", "metadata_created", "metadata_modified",
                "creator_user_id", "plugin_data", "extras")
# Fields the registry and ckanext-dcat use themselves: ckanext-dcat's contact is read anyway, and the export builds the
# registry's contact points and publisher under these names.
RESERVED = ("contact", "contact_point_ids", "publisher", "publisher_actor_id")


class ContactFieldsError(ValueError):
    """The setting cannot be read (CKAN does not start with it)."""


def parse(value):
    """The sets of ``value`` in order, as ``[{detail: field}]``; raises ContactFieldsError."""
    sets = []
    for part in str(value or "").split(";"):
        mapping = {}
        for item in part.split():
            detail, separator, field = item.partition(":")
            if not separator or detail not in DETAILS:
                raise ContactFieldsError(
                    "%s: %r is not detail:field, with detail one of %s" % (OPTION, item, ", ".join(DETAILS)))
            if not _FIELD_NAME.match(field):
                raise ContactFieldsError("%s: %r is not a field name" % (OPTION, field))
            if field in CKAN_COLUMNS:
                raise ContactFieldsError(
                    "%s: %s is one of CKAN's own dataset fields, not an extra; Maintainer and Author are read anyway"
                    % (OPTION, field))
            if field in RESERVED:
                raise ContactFieldsError(
                    "%s: %s is a field of the registry or ckanext-dcat, which the extension handles itself"
                    % (OPTION, field))
            if detail in mapping:
                raise ContactFieldsError("%s: %s is given twice in one set" % (OPTION, detail))
            mapping[detail] = field
        if not mapping:
            continue
        if "name" not in mapping and "email" not in mapping:
            raise ContactFieldsError("%s: the set %r has neither a name nor an email" % (OPTION, part.strip()))
        sets.append(mapping)
    return sets


def field_names(sets):
    """Every field the sets name, once, in order."""
    names = []
    for mapping in sets:
        for field in mapping.values():
            if field not in names:
                names.append(field)
    return names
