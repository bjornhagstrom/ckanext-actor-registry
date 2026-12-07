from urllib.parse import urlparse

from ckanext.dcat.profiles import DCT, FOAF, EuropeanDCATAP3Profile, SKOS
from ckanext.dcat.profiles.base import CleanedURIRef
from rdflib import BNode, Literal, Namespace, RDF, URIRef

from ckanext.actor_registry import helpers, language
from ckanext.actor_registry.helpers import legacy_contact_fields_in_use
from ckanext.actor_registry.rdf import telephone_uri


VCARD = Namespace("http://www.w3.org/2006/vcard/ns#")

# The free-text fields ckanext-dcat turns into a dcat:contactPoint when they
# have a value: CKAN core's Author/Maintainer, and ckanext-dcat's own legacy
# contact_* extras.
LEGACY_CONTACT_KEYS = (
    "contact_uri", "contact_name", "contact_email",
    "maintainer", "maintainer_email", "author", "author_email",
)
# The display snippets of ``ckan actor-registry schema`` for the free-text contact fields: the page shows them only while
# the migration is open.
LEGACY_SNIPPETS = ("legacy_contact.html", "legacy_dcat_contact.html")


def _legacy_keys():
    """LEGACY_CONTACT_KEYS plus the fields of ckanext.actor_registry.migrate.contact_fields: they go with the free-text
    contact fields, so a profile that reads them from the dataset does not export a second contact point next to the
    registry's."""
    from ckanext.actor_registry import contact_migration
    from ckanext.actor_registry.contact_fields import field_names
    return LEGACY_CONTACT_KEYS + tuple(key for key in field_names(contact_migration.field_sets())
                                       if key not in LEGACY_CONTACT_KEYS)


class ActorRegistryEuropeanDCATAP3Profile(EuropeanDCATAP3Profile):
    """DCAT-AP 3 plus vCard telephone serialization (vcard:Voice with a tel: URI)."""

    def graph_from_dataset(self, dataset_dict, dataset_ref):
        # ckanext-dcat's scheming profile (which we inherit) expects
        # "contact"/"publisher" vcard/foaf-shaped dicts directly on
        # dataset_dict. The registry only stores contact_point_ids/
        # publisher_actor_id on the dataset itself, so resolve those to full
        # dicts here, on a *copy* of dataset_dict, rather than mutating the
        # shared dict (see plugin.py for why: an earlier version injected
        # these in after_dataset_show, which leaked back into resource-form
        # validation and caused a "__junk" error for any dataset with a
        # contact point or publisher assigned).
        #
        # The contact points from free text (ckanext-dcat's contact, the catalogue's own fields of
        # ckanext.actor_registry.migrate.contact_fields, Maintainer and Author) are built here, all in one place, and
        # never by ckanext-dcat's base profile: only those the dataset page shows, in the order the migration reads
        # them, and the same contact once with all its details. None when the dataset has registry contact points.
        registry_contacts = bool(helpers.contactpoints_display(dataset_dict.get("contact_point_ids")))
        shown = _Shown(dataset_dict, legacy_contact_fields_in_use())
        free_text = [] if registry_contacts else _free_text_contacts(shown)
        author = None if registry_contacts else _author(shown)
        dataset_dict = self._with_resolved_contact_and_publisher(
            _without_unshown_dcat_publisher(_without_free_text_contacts(dataset_dict)))
        if free_text:
            dataset_dict["contact"] = free_text

        super().graph_from_dataset(dataset_dict, dataset_ref)

        # The dataset page shows Author while the old fields are in use (the
        # legacy_contact.html snippets), so the export says it too: CKAN's
        # author is who created the data, dct:creator (DCAT-AP-SE: producent).
        # What visitors see is what is exported.
        if author and not dataset_dict.get("creator"):
            self._add_author_as_creator(dataset_ref, author)

        # DCAT-AP 3 requires controlled vocabulary values such as themes and
        # agent types to be SKOS concepts. ckanext-dcat emits their links but
        # deliberately does not dereference vocabularies, so provide the local
        # type assertions required for standalone SHACL validation.
        for theme in dataset_dict.get("theme") or []:
            if _is_uri(theme):
                self.g.add((URIRef(theme), RDF.type, SKOS.Concept))

        for publisher in dataset_dict.get("publisher") or []:
            actor_type = publisher.get("type")
            if _is_uri(actor_type):
                self.g.add((URIRef(actor_type), RDF.type, SKOS.Concept))

    @staticmethod
    def _with_resolved_contact_and_publisher(dataset_dict):
        contacts = helpers.contactpoints_display(dataset_dict.get("contact_point_ids"))
        # The same resolution as the dataset page (helpers.actor_display):
        # what visitors see is what is exported.
        publisher = helpers.actor_display(dataset_dict.get("publisher_actor_id"))
        actors = [publisher] if publisher else []
        if not contacts and not actors:
            return dataset_dict

        dataset_dict = dict(dataset_dict)

        def names(item):
            # Every language the record has a name in, as ckanext-dcat reads it (one foaf:name or vcard:fn per
            # language, 0.7.0). A record without translations gets no key, so its export is as before.
            translated = {language.bcp47(lang): name for lang, name in (item.get("name_translated") or {}).items()}
            return {"name_translated": translated} if translated else {}

        if contacts:
            dataset_dict["contact"] = [
                {
                    "name": item["name"],
                    "email": item["email"],
                    "url": item["url"],
                    "uri": item["uri"],
                    "phone": item["phone"],
                    **names(item),
                }
                for item in contacts
            ]

        if actors:
            item = actors[0]
            dataset_dict["publisher"] = [{
                "name": item["name"], "identifier": item["identifier"],
                "uri": item["uri"], "url": item["url"],
                "email": item["email"], "type": item["type"],
                **names(item),
            }]

        return dataset_dict

    def _add_author_as_creator(self, dataset_ref, author):
        creator = BNode()
        self.g.add((creator, RDF.type, FOAF.Agent))
        self.g.add((dataset_ref, DCT.creator, creator))
        self.g.add((creator, FOAF.name, Literal(author["name"] or author["email"])))
        if author["email"]:
            self.g.add((creator, FOAF.mbox, URIRef("mailto:" + author["email"])))

    def _add_contact_to_graph(self, subject, predicate, contact):
        before = set(self.g.objects(subject, predicate))
        super()._add_contact_to_graph(subject, predicate, contact)
        phone = contact.get("phone")
        if not phone:
            return

        # The node ckanext-dcat just linked (its own URI cleaning, or a blank node); a contact the subject already had
        # is the one with this URI.
        added = set(self.g.objects(subject, predicate)) - before
        if len(added) == 1:
            contact_ref = added.pop()
        elif contact.get("uri"):
            cleaned = CleanedURIRef(contact["uri"])   # as ckanext-dcat made the node
            contact_ref = next((node for node in self.g.objects(subject, predicate) if node == cleaned), None)
        else:
            contact_ref = None
        if contact_ref is None:
            return

        phone_uri = telephone_uri(phone)
        if not phone_uri:
            return
        telephone = BNode()
        self.g.add((contact_ref, VCARD.hasTelephone, telephone))
        self.g.add((telephone, RDF.type, VCARD.Voice))
        self.g.add((telephone, VCARD.hasValue, URIRef(phone_uri)))


class _Shown:
    """What the dataset page shows of the free-text contact fields, read as the page reads them.

    With a Scheming schema: the fields with a display snippet, the legacy snippets of ``ckan actor-registry schema`` only
    while the migration is open, and only the field itself (a hidden ``dcat_`` extra under the same name stands in for
    nothing). Without one, CKAN's own page shows the extras: ckanext-dcat's contact, and the other free-text fields while
    the migration is open. Once it is closed, only ckanext-dcat's contact is read at all (``in_use``), see the
    documentation of ckanext.actor_registry.legacy_contact_fields."""

    def __init__(self, dataset_dict, in_use):
        self.data = dataset_dict
        self.in_use = in_use
        self.fields = _schema_fields(dataset_dict)
        if self.fields is None:
            self.names = (set(_legacy_keys()) if in_use else set()) | {"contact"}
        else:
            self.names = {name for name, field in self.fields.items()
                          if field.get("display_snippet", "") is not None
                          and (in_use or field.get("display_snippet") not in LEGACY_SNIPPETS)}

    def shown(self, key):
        return key in self.names or "dcat_" + key in self.names

    def value(self, key):
        """The shown value of ``key`` (the field ``key`` or ``dcat_key``), or ""."""
        if self.fields is not None:
            return next((self.data.get(name) or "" for name in (key, "dcat_" + key)
                         if name in self.names and self.data.get(name)), "")
        if key not in self.names:
            return ""
        # As ckanext-dcat reads it: the field, or else the extra key or dcat_key.
        if key in self.data:
            return self.data.get(key) or ""
        if "dcat_" + key in self.data:
            return self.data.get("dcat_" + key) or ""
        return next((extra.get("value") or "" for extra in self.data.get("extras") or []
                     if extra.get("key") in (key, "dcat_" + key)), "")

    def dcat_contacts(self):
        """ckanext-dcat's contact as the page shows it: its repeating field (in a schema, not a plain field that happens
        to be called contact). Every subfield is kept: ckanext-scheming shows a subfield without a display snippet as
        text."""
        from ckanext.actor_registry.contact_migration import _dcat_entries
        if "contact" not in self.names:
            return []
        if self.fields is not None and not (self.fields.get("contact") or {}).get("repeating_subfields"):
            return []
        return _dcat_entries(self.value("contact"))


def _contact(name="", email="", phone="", url="", uri="", **extra):
    """A contact for ckanext-dcat, or None without a name, a usable email and a URI. ``mailto:`` and letter case of the email
    are normalised as ckanext-dcat exports them; a phone or web address that fails the registry's checks is left out."""
    from ckanext.actor_registry import contact_migration
    raw = contact_migration.clean(email)
    if raw.lower().startswith("mailto:"):
        raw = raw[len("mailto:"):]
    email, valid = contact_migration.normalise_email(raw)
    email = email if valid else ""
    name = contact_migration.clean(name)
    uri = contact_migration.clean(uri)
    if not (name or email or extra.get("name_translated") or uri):
        return None   # ckanext-dcat links a contact that has only a URI, so the export keeps it
    item = dict(extra, name=name, email=email, phone=contact_migration._usable("phone", phone),
                url=contact_migration._usable("url", url))
    if uri:
        item["uri"] = uri
    return item


def _own_contact(shown):
    """``(contact, fields)``: the contact in the shown fields of ckanext.actor_registry.migrate.contact_fields (the first
    set with a shown name or email, as the migration reads it) and the shown fields of that set; ``(None, ())`` without
    one."""
    from ckanext.actor_registry import contact_migration
    for mapping in contact_migration.field_sets():
        found = {detail: shown.value(field) for detail, field in mapping.items()}
        if not (contact_migration.clean(found.get("name")) or contact_migration.clean(found.get("email"))):
            continue
        return _contact(**{detail: found.get(detail, "") for detail in ("name", "email", "phone", "url")}), \
            tuple(field for field in mapping.values() if shown.shown(field))
    return None, ()


def _free_text_contacts(shown):
    """The contact points the dataset page shows in free text, for the export: ckanext-dcat's contact, the catalogue's
    own fields, then one from contact_*/Maintainer/Author as ckanext-dcat's base profile builds it (the name from
    contact_name, Maintainer or Author, the email likewise). The same contact (the same email, or the same name
    without one) is given once, with every detail any of them has."""
    contacts = [_contact(**entry) for entry in shown.dcat_contacts()]
    if not shown.in_use:
        return _merged(contacts)
    own, used = _own_contact(shown)

    def first(*keys):
        return next((shown.value(key) for key in keys if key not in used and shown.value(key)), "")
    if own and set(used) & {"contact_name", "contact_email"}:
        # A set made of ckanext-dcat's older extras: their contact_uri is that contact's URI.
        uri = first("contact_uri")
        if uri and not own.get("uri"):
            own["uri"] = uri
        used += ("contact_uri",)
    contacts.append(own)
    # One contact from the first of contact_*, Maintainer and Author that has a name or an email: its name and
    # email together, never one source's name with another's email.
    for name_key, email_key in (("contact_name", "contact_email"), ("maintainer", "maintainer_email"),
                                ("author", "author_email")):
        name, email = first(name_key), first(email_key)
        if name or email:
            contacts.append(_contact(name=name, email=email,
                                     uri=first("contact_uri") if name_key == "contact_name" else ""))
            break
    return _merged(contacts)


def _merged(contacts):
    """The contacts with the same contact given once, with every detail any of them has."""
    merged = []
    for item in contacts:
        if item is None:
            continue
        same = next((kept for kept in merged if _same_contact(kept, item)), None)
        if same is None:
            merged.append(item)
        else:
            for key, value in item.items():
                if key == "name_translated" and value and same.get(key):
                    from ckanext.actor_registry.contact_migration import _translations
                    same[key] = dict(_translations(value), **_translations(same[key]))   # every language, first wins
                elif value and not same.get(key):
                    same[key] = value
    for item in merged:   # a contact with only an email is named by it, once no other source gave it a name
        if not item.get("name") and not item.get("name_translated") and item.get("email"):
            item["name"] = item["email"]
    return merged


def _same_contact(one, other):
    """The same contact: not when both have a URI and they differ; else the same email, or, when neither has one, the
    same name and the same translated names (any letter case)."""
    if one.get("uri") and other.get("uri") and one["uri"] != other["uri"]:
        return False
    if one.get("email") or other.get("email"):
        return bool(one.get("email")) and one.get("email") == other.get("email")

    from ckanext.actor_registry.contact_migration import _translations
    names = [(item.get("name") or "").casefold() for item in (one, other)]
    translated = [{lang: text.casefold() for lang, text in _translations(item.get("name_translated")).items()}
                  for item in (one, other)]
    shared = set(translated[0]) & set(translated[1])
    if any(translated[0][lang] != translated[1][lang] for lang in shared):
        return False   # the same language, another name
    if names[0] or names[1]:
        return names[0] == names[1]   # the same name; a translation only one of them has completes it
    return bool(shared)   # only translated names: the same in at least one language


def _without_free_text_contacts(dataset_dict):
    """A copy of dataset_dict without the free-text contact fields and ckanext-dcat's contact (fields and extras), so
    that ckanext-dcat builds no contact point from them: the profile builds those itself. Stored values never change."""
    keys = set(_legacy_keys()) | {"contact"}
    drop = keys | {"dcat_" + key for key in keys}   # ckanext-dcat also reads every key as dcat_<key> in the extras
    if not any(key in drop for key in dataset_dict) and not any(
            extra.get("key") in drop for extra in dataset_dict.get("extras") or []):
        return dataset_dict
    dataset_dict = {key: value for key, value in dataset_dict.items() if key not in drop}
    if dataset_dict.get("extras"):
        dataset_dict["extras"] = [extra for extra in dataset_dict["extras"] if extra.get("key") not in drop]
    return dataset_dict


def _author(shown):
    """CKAN's Author as ``{"name", "email"}`` (a usable email only, and only the parts the page shows), or None; None
    once the migration is closed."""
    from ckanext.actor_registry.contact_migration import clean, normalise_email
    if not shown.in_use:
        return None
    name = clean(shown.value("author"))
    email, valid = normalise_email(shown.value("author_email"))
    email = email if valid else ""
    return {"name": name, "email": email} if name or email else None


def _schema_fields(dataset_dict):
    """The fields of the dataset's Scheming schema by name, or None without one."""
    try:
        from ckanext.scheming.helpers import scheming_get_dataset_schema
        schema = scheming_get_dataset_schema(dataset_dict.get("type") or "dataset")
    except Exception:
        schema = None
    if not schema:
        return None
    return {field.get("field_name"): field for field in schema.get("dataset_fields", [])}


def _without_unshown_dcat_publisher(dataset_dict):
    """A copy of dataset_dict without ckanext-dcat's free-text ``publisher`` when it is the legacy field made by
    ``ckan actor-registry schema`` (``legacy_dcat_publisher.html``) and the migration is closed: the dataset page does not
    show it then. A registry publisher, resolved afterwards, replaces it anyway."""
    if not dataset_dict.get("publisher") and not any(
            extra.get("key") == "publisher" for extra in dataset_dict.get("extras") or []):
        return dataset_dict
    fields = _schema_fields(dataset_dict)
    field = (fields or {}).get("publisher")
    if field is None or field.get("display_snippet") != helpers.LEGACY_PUBLISHER_SNIPPET or legacy_contact_fields_in_use():
        return dataset_dict
    dataset_dict = {key: value for key, value in dataset_dict.items() if key != "publisher"}
    if dataset_dict.get("extras"):
        dataset_dict["extras"] = [extra for extra in dataset_dict["extras"] if extra.get("key") != "publisher"]
    return dataset_dict


def _is_uri(value):
    return bool(value and urlparse(value).scheme)
