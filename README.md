# ckanext-actor-registry

[![PyPI](https://img.shields.io/pypi/v/ckanext-actor-registry.svg)](https://pypi.org/project/ckanext-actor-registry/)

Reusable publishers and contact points for CKAN metadata.

> **Status: beta.** The documented features are complete and covered by an automated test
> suite that runs against CKAN 2.10, 2.11 and 2.12. The user interface is in English by default,
> with a Swedish translation catalog following the installation's locale settings. The extension
> has not had a formal security audit and the database schema may still change between 0.x
> releases (with migrations). Try it on a test installation first and review it before relying
> on it in production.

**Watch the overview video (90 seconds):** https://youtu.be/QOKnf9N6dPg

## Documentation

- **[Overview video](https://youtu.be/QOKnf9N6dPg)** (90 seconds): the problem, shared contact points and publishers,
  and the migration page;
- **[Migrating existing contact details](#already-have-datasets-migrate-your-contact-details)**:
  turn CKAN's free-text Maintainer and Author fields into shared contact points;
- **[Installation and supported versions](docs/INSTALLATION.md)**: the choices to make
  first, which CKAN and ckanext-scheming versions are tested, configuration, the database
  migration and the pitfalls to avoid ([AGENTS.md](AGENTS.md) has the same for an AI assistant
  doing the installation);
- **[Run it with Docker Compose](examples/ckan-2.12/README.md)**: a complete example (CKAN
  2.11 or 2.12, PostgreSQL, Solr, Redis) with a smoke test, for trying the extension or as
  a starting point;
- [Changelog](CHANGELOG.md) (and the [0.2.0 release notes](docs/RELEASE_NOTES_0.2.0.md));
- [Testing](TESTING.md): how to run the automated suite on each supported CKAN version;
- [RDF and interoperability](docs/RDF_AND_INTEROPERABILITY.md): the optional DCAT-AP profile;
- [Translations](docs/TRANSLATIONS.md): how the English and Swedish catalogues are maintained;
- **[Common setups](docs/CATALOGUE_SETUPS.md)**: how organizations, publishers and
  contact points relate in different catalogues, and what we recommend for each;
- [Choosing your fields](#choosing-your-fields-organization-publisher-and-contact-points):
  organization, publisher and contact points, and what happens to CKAN's own fields;
- [Contributing](CONTRIBUTING.md), [security policy](SECURITY.md) and
  [AI assistance disclosure](AI_ASSISTANCE.md).

## Why this extension exists

CKAN datasets often repeat publisher and contact details. Repetition is easy to
introduce but expensive to maintain: a changed email address or organization
name must be corrected on every affected dataset.

This extension stores publishers and contact points once and lets datasets
reference them by stable internal IDs. Registry changes are resolved when a
dataset is displayed or exported, so one central update can be reflected
wherever the record is used. This isn't just a convenience: DCAT-AP itself
expects a dataset's publisher and contact point to be addressable entities in
their own right, not text -- see "Data model and DCAT-AP mapping" below for how
the registry implements that.

A **publisher** is an organization or a person that publishes datasets. A
**contact point** is a reusable contact function; it can belong to an
organization (a publisher) but doesn't have to. Neither concept replaces a CKAN
organization: CKAN organizations continue to control dataset ownership and
permissions.

> **Terminology.** In the interface these records are called *publishers*. The
> word *actor* survives only in technical places: the URLs (`/actors`), the
> dataset field `publisher_actor_id`, the Python package and the action names
> (`actor_registry_*`).

## Already have datasets? Migrate your contact details

Most catalogues start with contact details typed as free text into CKAN's own *Maintainer* and *Author*
fields, or into the free-text *Contact points* field of ckanext-dcat's schemas, repeated on many datasets.
The **Create contact points from the datasets** tab of *Contact points* (`/actor-registry/migrate`, the migration) turns them into shared contact points:

- it finds the contact details on the datasets you may edit and groups them by email address (or by name
  when there is no valid address), showing the different spellings in use;
- for each group you create a contact point, link to an existing one, or skip (for example a personal
  address); single datasets can be left out for a later round;
- the original fields are never changed. The page counts the datasets whose contact details are only in the
  free-text fields (of which skipped) and the datasets linked to a contact point. Once a dataset has a
  contact point, the old fields are hidden in its form too;
- when you are done, a sysadmin closes the migration: the old fields are then hidden and no longer exported.

Publishers are not migrated automatically. In an older catalogue the publisher is usually free text too, so
you create the publishers once in the registry and choose them on the datasets. The **Inactive or removed** tab of *To do* (`/actor-registry/cleanup`, the clean-up) then finds
publishers and contact points that were deactivated but are still in use. The details are under
[Activating on an existing installation with datasets](#activating-on-an-existing-installation-with-datasets).

![Contact points, tab Create contact points from the datasets (the migration): how many datasets have contact details only in free text, how many are skipped and how many are linked](docs/images/migrate-overview.jpg)

![One group of datasets that share an email address: the spellings used, the datasets, and the choice to create a contact point, link to an existing one or skip](docs/images/migrate-group.jpg)

![A group of 60 datasets in the compact view: all are included unless you leave some out](docs/images/migrate-bulk-group.jpg)

![After two groups have been linked, the overview counts their datasets as linked](docs/images/migrate-linked.jpg)

![To do, tab Inactive or removed (the clean-up): an inactive publisher that datasets still use, with a choice of replacement](docs/images/cleanup.jpg)

## Publishers vs. CKAN organizations

CKAN already has an "Organization" concept, so it's fair to ask why this
extension adds new records instead of extending it.

A CKAN organization is primarily an access-control and ownership unit: every
dataset belongs to exactly one organization, and membership in it determines
who may create, edit or delete the dataset. That's a different question from
who publishes a dataset or who to contact about it. The two often coincide in
practice, but not always: a dataset can be maintained by editors who aren't
themselves the responsible publisher, a single dataset commonly needs more
than one contact point (technical, legal, general enquiries) where an
organization has only the one dataset-to-organization relationship, a publisher
can be a person rather than an organization at all, and the same publisher can
publish datasets that live under different owner organizations on the same
catalog -- none of which map cleanly onto extending the organization model.

Extending CKAN's organization type to carry this metadata would also mean
changing a core concept that already governs permissions, for a purely
descriptive need. Publishers and contact points are deliberately independent
instead: additive tables with no CKAN user account, group membership or
permission of their own, and no effect on how organizations already control
dataset ownership.

## Choosing your fields: organization, publisher and contact points

You do not have to use both registries. Which fields a dataset has is decided
by the [ckanext-scheming](https://github.com/ckan/ckanext-scheming) schema you
configure. The extension does not add or remove a field in the schema; the optional
snippets for CKAN's own contact fields (see "Create contact points from the datasets (the migration)") can hide
Maintainer and Author on forms and pages, and only if your schema uses them.

**Why choose deliberately.** CKAN core stores contact details as free text on
each dataset (Author, Author email, Maintainer, Maintainer email). When the
same contact appears on many datasets, every copy has to be kept up to date
separately, and copies drift apart. The organization, on the other hand, is
mainly about ownership and who may edit, and is often also the right
publisher, but not always (see above). So the two needs are different:

| Your catalogue | Use | Example schema |
|---|---|---|
| The owner organization is the publisher; contact details are repeated across datasets | **Organization + contact points**, no publisher field | `contact_points_only_schema.yaml` |
| The publisher can differ from the owner organization (another organization, a person) | **Organization + publisher + contact points** | `actor_registry_schema.yaml` |

Catalogues differ more than one expects: the organization can be a department
while the city is the publisher, or the other way round. [Common
setups](docs/CATALOGUE_SETUPS.md) describes the setups we know of and how to
handle each one.

Both ship in `ckanext/actor_registry/examples/` and are exercised by the test
suite. Configure one of them (they both define the `dataset` type), or copy
one into your own schema.

**How CKAN's own fields map:**

| CKAN core | With the registry |
|---|---|
| Organization (`owner_org`) | unchanged: ownership and permissions |
| Author, Author email, Maintainer, Maintainer email | replaced by **Contact points** (`contact_point_ids`) if your schema uses that field instead |
| (no equivalent) | **Publisher** (`publisher_actor_id`), optional |

**What happens to CKAN's own fields.** Nothing, by the extension. Without
Scheming the registry still works (its pages, lists and merging), but no
dataset fields appear and CKAN's form is unchanged. With Scheming, the form
and dataset page show exactly the fields in your schema, as with any Scheming
schema: the example schemas leave out Author, Maintainer, licence, tags and
version to stay short, so those do not appear. Add them back to your schema
if you need them, for example during a transition. **A value stored in a
field your schema lacks does not survive the next save of the form:** the
form only sends the fields in the schema, and CKAN then clears the others
(CKAN's own columns such as Maintainer, and extras alike). Until then it is
not shown on the page, but still in the database and in the API. To keep old
values while you migrate, keep the fields in your schema with this
extension's legacy snippets (`ckan actor-registry schema` does this for
Maintainer, Author and ckanext-dcat's contact point and publisher, as does
`actor_registry_migration_schema.yaml` for Maintainer and Author). In the form an old field is shown, with a request to
move its details to the registry, only while the migration is open, the registry field that takes over is empty and the
old field holds something; a dataset without old details gets only the registry's fields. Otherwise it is hidden (a
sysadmin can read it under a fold) but sent along with every save. Old values are **not** copied into the
registry automatically (see "Activating on an existing installation with
datasets" below).

**In the optional DCAT export** (ckanext-dcat with this extension's profile):
a dataset without a publisher record is exported with its organization as
`dct:publisher` (ckanext-dcat's own fallback), and with its registry contact
points as `dcat:contactPoint`; without those, the profile builds the contact points from the free text the page
shows: ckanext-dcat's `contact`, the fields of `ckanext.actor_registry.migrate.contact_fields`, and one from the first
of `contact_*`, Maintainer and Author with a name or an email. A dataset with registry contact points never exports
free-text contacts as well, and the setting `ckanext.actor_registry.legacy_contact_fields = false` stops exporting
Maintainer, Author, `contact_*` and the fields of that setting altogether (see [Installation](docs/INSTALLATION.md#ckans-own-contact-fields-in-the-dcat-export)).
The stored values are never changed.

## What visitors see is what is exported

A ground rule for this extension: the dataset page is designed first, and the
DCAT export follows what the page shows, never the other way round. The page
and the export use the same resolution of publishers and contact points:

- an inactive publisher or contact point is still what the dataset says until
  someone replaces it, so it is shown and exported (the forms no longer offer
  it; see the clean-up, *To do* > *Inactive or removed*);
- a merged publisher is replaced by the one it was merged into, on both;
- a reference to a record that no longer exists is on neither;
- CKAN's own Maintainer and Author are exported only as far as the page
  shows them: never when the dataset has registry contact points or the
  migration is closed, and otherwise only the fields your schema shows
  (without Scheming, CKAN's own page shows all of them). A shown Author is
  exported as `dct:creator`, which DCAT-AP-SE calls *producent*.

Deliberate exceptions, decided and documented:

- **No publisher:** the page shows no publisher (the organization is already
  shown on the page), while ckanext-dcat exports the organization as
  `dct:publisher`.
- **Names in several languages (0.7.0):** the page shows a publisher's or contact
  point's name in the visitor's language (the default name when there is no
  translation), while the export carries every language, each with its language tag.
## Features

- central registries for publishers and contact points;
- **migration of existing contact details**: CKAN's free-text Maintainer and Author fields become shared
  contact points, in rounds and without changing the originals, plus a clean-up (a tab of *To do*) for deactivated records
  that are still in use;
- stable URIs, identifiers (unique per identifier scheme) and optional
  controlled publisher types;
- active/inactive records without breaking existing references; merging of
  duplicates and, for sysadmins, permanent deletion;
- alphabetical selectors with previews;
- inline creation and editing while editing a dataset, available to any
  logged-in editor;
- the current user's last publisher preselected on a new dataset;
- the current user's three most recently used contact points shown first;
- readable display on the dataset page (name and contact details, never internal
  IDs), and a page per publisher and contact point that lists its datasets;
- a *To do* page of datasets that are missing a publisher and/or a contact point, where
  each one can be given what it lacks on its own row, or many in one go;
- one shared validation layer (lengths, email, web addresses, URIs, phone
  numbers) and opt-in validators that keep datasets from pointing at records that
  no longer exist;
- Scheming helpers, form and display snippets, and a localised example schema;
- an English interface with Swedish (`sv`, `sv_SE`) translations, and a simple way to add your own
  language (see "Languages" below);
- names of publishers and contact points, and a publisher's description, in every language the portal
  offers, shown in the visitor's language; the names are exported in every language with their language tags;
- optional DCAT integration: publishers become `foaf:Agent` values and contact
  points become `vcard:Kind` values;
- optional `vcard:hasTelephone` serialization for the European DCAT-AP 3
  profile (a `vcard:Voice` with a `tel:` URI, the usual vCard form);
- validation that prevents a publisher and a contact point from sharing the same
  RDF URI.

## Languages

The interface is in English and comes with Swedish (`sv`, `sv_SE`). Another language is one translation file:
create it from the template with `pybabel init`, translate it and compile it, and the extension offers it
automatically. A partial translation is fine, because text that is not translated stays in English. See
[Translations](docs/TRANSLATIONS.md). Field labels in your own Scheming schema are translated in the schema, per
language.

The interface language is not the same thing as the language of the registry's own records. A publisher's or
contact point's name is written in the portal's default language (`ckan.locale_default`), and may be given in each
other language the portal offers (`ckan.locales_offered`, less `ckan.locales_filtered_out`): the form shows one
field per language, labelled with its code (*SV Name*, *EN Name*), as ckanext-fluent does in the dataset form, and
so do the quick panels in the dataset form; a publisher's description too (shown on its page; the export has no description of a publisher).
`ckan.locales_offered` must be set: when it is empty CKAN offers every language it has, and the form then has
only the default name. A language the portal no longer offers keeps its translation, which is still exported, and the
record's form shows it so that it can be changed or removed. A page shows the visitor's language, falling back from a regional variant to its language
(`sv_SE` to `sv`) and then to the default name; lists are sorted by the names shown. The DCAT export carries
the default name tagged with the default language and every translation with its own tag (`pt_BR` as `pt-BR`), as
one `foaf:name` or `vcard:fn` each. A record without translations is exported exactly as before. When two
publishers are merged, the merge page offers a choice per language; through the action, the survivor keeps its
own languages and gets the ones it lacks.

## Data model and DCAT-AP mapping

None of this matters if you don't use DCAT: the RDF profile is entirely
opt-in (enabled only by setting `ckanext.dcat.rdf.profiles =
actor_registry_euro_dcat_ap_3` after installing ckanext-dcat). Without it,
publishers and contact points work exactly like a plain metadata-management
feature -- centrally maintained records, picked from a dropdown, editable in
place -- and you never need to think about `foaf:Agent` or `vcard:Kind`. The
rest of this section only matters once RDF/DCAT-AP export enters the
picture.

DCAT-AP does not treat a dataset's publisher or contact point as free text:
`dct:publisher` is expected to be a `foaf:Agent` with its own identity, and
`dcat:contactPoint` a `vcard:Kind` -- both addressable, reusable entities, not
strings duplicated on every dataset. This extension's registry gives CKAN
real, database-backed records with stable URIs for exactly that purpose;
`publisher_actor_id` / `contact_point_ids` on the dataset are resolved into
the `foaf:Agent` / `vcard:Kind` RDF shape only when a dataset is serialized
for DCAT export -- nothing is duplicated onto the dataset itself.

A publisher's `Kind` (Organization or Person) determines the specific agent
type used on export. A contact point's phone number is additionally serialized
as a `vcard:hasTelephone` / `vcard:Voice` node carrying a `tel:` URI, the
usual vCard form. ckanext-dcat itself does not export phone numbers. The extension builds on ckanext-dcat's
`EuropeanDCATAP3Profile`, so a DCAT-AP 3 consumer gets correctly typed,
dereferenceable publisher and contact point data without extra configuration.

## Screenshots

Everything below follows from one idea: publishers and contact points are
maintained once, centrally, instead of being retyped on every dataset -- which
is manageable for a handful of datasets and increasingly unmanageable as a
catalog grows.

The screenshots are in English. The interface follows the site language, and Swedish
(`sv`, `sv_SE`) ships with the extension; to use another language, add a translation
catalogue for it (see [docs/TRANSLATIONS.md](docs/TRANSLATIONS.md)).

### Publishers: organizations and people

A publisher can represent either an organization or a person -- the `Kind` field
is the only difference, and everything else in the registry (the dataset
pickers, the quick-create widget, merging) treats both the same way. An
identifier and its scheme (for example `SE:ORGNR`) are optional but must be
given together, and the pair is unique among active publishers: a clash names
the existing publisher instead of failing with a generic error.

![A publisher of kind Organization, showing its kind, identifier and scheme, URI, URL and email](docs/images/actor-kind-organization.jpg)

![A publisher of kind Person, using the same fields](docs/images/actor-kind-person.jpg)

### Contact points

Contact points are a separate, parallel register. A contact point can optionally
belong to an organization ("Belongs to organization"), but doesn't have to -- a
shared mailbox or a role-based contact works just as well as a named person.

![Contact points, with the tabs for the list and Create contact points from the datasets, and the list with name or role, email, status and the edit and delete buttons](docs/images/contactpoints-index.jpg)

### Linking a dataset to the registry

When editing a dataset, the publisher (a single publisher) and one or more
contact points are chosen from the same registry used everywhere else in CKAN:

![A dataset's edit form with the publisher picker and the contact points picker both filled in](docs/images/dataset-edit-pickers.jpg)

If the publisher or contact point you need doesn't exist yet, either can be
created without leaving the dataset form. And if one already exists but needs a
correction, it can be edited from right here too -- the change applies
everywhere it is used, not just on this dataset:

![The dataset edit form with the "Create new publisher" toggle expanded, showing the quick-create fields and their help texts](docs/images/actor-quick-create.jpg)

### What visitors see

On the public dataset page the publisher and each contact point are shown with
their readable details -- name, web address, email and so on, one per line --
never internal IDs. A publisher that has been merged into another shows as the
surviving publisher; inactive or missing records are simply left out.

![A dataset page showing the publisher and two contact points with their details](docs/images/dataset-view.jpg)

Publisher and contact point pages list the datasets they are linked to: the
first ten, with the total and a "Show all" link to a paginated list. The lists
respect dataset visibility, so private datasets are only shown to people who may
see them.

![A publisher's page listing its datasets with a "Show all" link](docs/images/publisher-datasets.jpg)

### Merging two publishers

Merging two duplicate publishers -- select exactly two, choose which value wins
per field, confirm, and the publisher that isn't kept is soft-retired and points
to the remaining record. Datasets that pointed to the retired publisher are
re-pointed automatically, so the surviving publisher's dataset count grows to
reflect the merge:

![Merging two publishers: selecting them, comparing fields, and the result, with the surviving publisher's dataset count increasing](docs/images/actor-merge-flow.gif)

Soft-retiring rather than deleting exists for one reason: a merged publisher's
web address (its URI) may already be linked to, or cached, outside this
catalogue -- in a harvested copy, an external DCAT graph, a bookmark. A retired
publisher's own page keeps responding and points at the record it was merged
into, instead of going dead. Retired publishers are hidden from `/actors` by
default so the list stays focused on what's still in use, with a checkbox to
show them again. From there, a sysadmin can also permanently delete one --
useful for cleaning up test data or duplicates that were never referenced
outside this catalogue -- but doing so gives up that permanent-address
guarantee for good, which is why the extension asks for that decision
explicitly rather than doing it automatically after a merge.

### A dataset with no contact point set

A dataset that lacks what the schema requires shows an inline warning on its own
page, with a picker for each missing field. With the example schema the publisher
is optional (the organization is given as publisher if it is left empty), so the
warning asks for a contact point; where the publisher is required it asks for both.
This is also exactly what an editor sees, dataset by dataset, right after the extension is
activated on a catalog that already has data -- see "Activating on an existing
installation with datasets" below for the full picture, including the separate
worklist view:

![A dataset without a contact point shows an inline "Contact point missing." prompt with a picker, a "Create new contact point" button and Save](docs/images/dataset-no-actor-prompt.jpg)

The same dataset also shows up on the registry's *To do* page, so it can be
found and fixed from either place:

![The To do page listing "A very impressive dataset" under "Datasets missing both a publisher and a contact point": the bar to set the same on selected datasets, and a choice of publisher and of contact point, both missing](docs/images/actors-worklist-entry.jpg)

On *To do*, each dataset you may edit has a choice of publisher and of contact point where one
is missing, and an Edit link to that field of its form next to what is already set. A bar above and below
the list holds what the datasets you tick should get, and one Save saves it all: every row's
own choices and the bar's on the ticked rows. Every change goes through `package_patch`, and
a dataset that already has a publisher is never overwritten.

Saving resolves the warning immediately, without leaving the page:

![After saving, the prompt is replaced by the contact point and its details](docs/images/dataset-resolved.jpg)

## Requirements and compatibility

- CKAN 2.10, CKAN 2.11.1 or later 2.11 releases, or CKAN 2.12; the full automated suite (including
  the official DCAT-AP 3 SHACL validation) runs on all of them;
- PostgreSQL, as required by CKAN;
- `ckanext-scheming` for the included dataset form widgets; 3.1.0 is
  recommended (see [docs/INSTALLATION.md](docs/INSTALLATION.md) for the versions that
  are tested and a known deprecation warning on CKAN 2.12);
- `ckanext-dcat` and RDFLib only when the optional RDF profile is enabled.

CKAN 2.11.0 and 2.9 and older are not supported (2.11.0 could not be tested: its official
image has no working pytest plugin).

## Installation

The quickest way to try the extension is the [Docker Compose example](examples/ckan-2.12/README.md).
For an existing CKAN, follow [docs/INSTALLATION.md](docs/INSTALLATION.md); in short, install
the package from [PyPI](https://pypi.org/project/ckanext-actor-registry/) in the same Python
environment as CKAN:

```console
pip install ckanext-actor-registry
```

To work on the extension, install a source checkout instead: `pip install -e .` in the
checkout.

Add `actor_registry` to `ckan.plugins`:

```ini
ckan.plugins = ... actor_registry
```

Create or upgrade the extension's database tables:

```console
ckan -c /etc/ckan/default/ckan.ini db upgrade -p actor_registry
```

Restart CKAN. Logged-in users can then fill in what datasets lack at `/actor-registry/todo`,
manage publishers at `/actors` and contact points at `/contactpoints`. The registry pages share
a navigation of their own (To do, Publishers and Contact points, with a small number when something
waits). For those who may migrate, To do has a second tab for the clean-up and Contact points one
for taking contact points from the datasets while the migration is open. Administration gets one
"Actor registry" tab for sysadmins, leading to *To do*; set
`ckanext.actor_registry.admin_tab = false` if the portal links to the registry from its own header.

## Scheming integration

The extension supplies choice helpers, two form snippets, two display snippets and
two optional validators. A minimal schema configuration is:

```yaml
- field_name: publisher_actor_id
  label: Publisher
  preset: select
  required: true
  form_snippet: actors_multiple_select.html
  display_snippet: actor.html
  choices_helper: actors_choices
  sorted_choices: true
  validators: scheming_required actor_registry_actor_exists

- field_name: contact_point_ids
  label: Contact points
  preset: multiple_select
  form_snippet: contactpoints_multiple_select.html
  display_snippet: contactpoints.html
  choices_helper: contactpoints_choices
  sorted_choices: true
  validators: ignore_missing scheming_multiple_choice actor_registry_contactpoints_exist
```

A complete, localised (`en`, `sv`, `sv_SE`) example schema ships with the extension
and is used by the tests: `ckanext.actor_registry.examples:actor_registry_schema.yaml`.
It is an integration example, not a universal metadata schema.

**Already have a catalogue?** Then start from the schema it uses, not from
an example. The extension never changes a schema by itself, but it can write
your own copy of one with the registry's contact points:

```console
python -m ckanext.actor_registry.schema_tool ckanext.dcat.schemas:dcat_ap_full.yaml -o /srv/app/dataset_schema.yaml
```

Without ckanext-dcat, the source is your current Scheming schema, or
`ckanext.scheming:ckan_dataset.yaml` (CKAN's own form) if you do not use
Scheming yet. The copy gets the field `contact_point_ids`, and the free-text
contact fields stay in it as legacy fields: ckanext-dcat's repeating `contact`
(right after the new field, as *Contact points (free text)*, snippets
`legacy_dcat_contact.html`) and CKAN's Author, Maintainer and their emails
(snippets `legacy_contact.html`; without dcat's `contact`, the new field goes
after them). Where the source has ckanext-dcat's repeating `publisher`, the copy gets the registry's
`publisher_actor_id` right before it, and `publisher` stays as *Publisher (free text)* (snippets
`legacy_dcat_publisher.html`); a source without it (an organization that is the publisher) gets no publisher field,
unless you add `--with-publisher`, which puts `publisher_actor_id` right before the contact points. A
legacy field is never `required`, since it is hidden once the migration is closed. While the migration is open the form
shows a legacy field that holds something, with a request to move it, as long as the registry field that takes over is
empty, and the page shows and exports it; once the
migration is closed they are hidden and not exported, but sent along with every
save so that the values are never cleared. Everything else is copied as it is.
Nothing from the source schema ships with this extension: the copy is made from
the version installed where you run the command, so run it again after
upgrading the source. If you set `ckanext.actor_registry.migrate.contact_fields`, give the same value with
`--contact-fields` so that those fields become legacy fields too. With a CKAN configuration, `ckan actor-registry schema
SOURCE -o FILE` does the same and reads that setting itself. Point `scheming.dataset_schemas` at the copy
(`file:///srv/app/dataset_schema.yaml`), use the profile
`actor_registry_euro_dcat_ap_3` if you have ckanext-dcat, migrate the old
values on the migration page (*Contact points* > *Create contact points from the datasets*), and close the migration there when you are done.
[docs/INSTALLATION.md](docs/INSTALLATION.md) starts with a table of the choices
to make.

The field names shown above are part of the 0.x data contract. Datasets store
registry UUIDs in these fields (`publisher_actor_id` as a string,
`contact_point_ids` as a list). The display snippets resolve them to readable
details on the dataset page. For RDF export the profile resolves them into the
`publisher` and `contact` shapes that the Scheming profiles in `ckanext-dcat`
expect, at serialization time only; nothing extra is written onto the dataset.
The two `actor_registry_*_exist` validators are opt-in: they make a dataset
refuse a reference to a record that does not exist or is no longer active.

## Optional DCAT profile

The core registry is independent of DCAT, country and organization type. For
RDF export with telephone support, enable the profile entry point after
installing `ckanext-dcat`:

```ini
ckanext.dcat.rdf.profiles = actor_registry_euro_dcat_ap_3
```

The profile subclasses `EuropeanDCATAP3Profile`. It delegates normal publisher
and contact serialization to `ckanext-dcat` and adds telephone values as
`vcard:hasTelephone` / `vcard:Voice` / `vcard:hasValue` with a `tel:` URI.
Theme and publisher-type URIs are also typed as `skos:Concept` so standalone
DCAT-AP 3 validation can identify their intended range. Store publisher types
as controlled-vocabulary URIs rather than local display labels.
This is an interoperability aid, not a claim that installing this extension
alone makes a catalog conformant with DCAT-AP or a national profile based on
it. Conformance also
depends on the complete dataset schema, validation and profile configuration.

## Access control and data handling

- registry list and edit pages, and inline publisher/contact creation, are
  available to any logged-in CKAN user, not just sysadmins -- the registry
  holds shared, catalog-wide data meant for editors generally. With
  self-registration on (`ckan.auth.create_user_via_web = true`; off by
  default) that includes anyone who creates an account;
- merging two publishers is the one exception and stays restricted to CKAN
  sysadmins, since it is destructive and re-points datasets across the
  whole catalog rather than just the acting user's own organization;
- the management and inline forms carry CKAN's CSRF token, and the extension's own
  pages check it themselves, the same on CKAN 2.10, 2.11 and 2.12, whatever
  `ckan.csrf_protection.ignore_extensions` is set to (requests signed in with an API
  token are not checked, as in CKAN);
- individual publisher and contact point display pages are readable wherever
  the CKAN site itself permits access;
- input is validated on the server by one shared layer, for the forms, the inline
  dialogs and the merge action alike: length limits that match the database
  columns, email addresses (checked with CKAN's own validator), web addresses,
  URIs and phone numbers. Stored web addresses and URIs are only rendered as
  links when CKAN's `h.is_url` accepts them; anything else is shown as plain text;
- per-user convenience data stores only CKAN user IDs, the most recent
  publisher ID and recently used contact point IDs;
- the dataset lists on a publisher's or contact point's page and on their "Show
  all" pages only include private datasets that the visitor may see: sysadmins,
  and members of the dataset's organization. The totals shown follow the same
  rule, so a private dataset is never revealed by a count. FYI: a user who was
  given access to a single private dataset through CKAN's *dataset
  collaborators* feature (`ckan.auth.allow_dataset_collaborators`, off by
  default) but is not a member of its organization does not see that dataset in
  these lists; the dataset itself can still be opened directly;
- the *To do* page, its counts and the number next to it hold only the datasets
  the user may edit, by CKAN's own rule for editing a dataset: those of
  organizations where they may edit datasets, datasets without an organization
  when CKAN lets them edit those and `ckan.auth.create_unowned_dataset` is on
  (without it such a dataset cannot be saved, so it could not be fixed there),
  and datasets they are a collaborator on as editor or admin when collaborators
  are on, but never a private dataset without an organization (deleting an
  organization can leave one behind): only its creator may read it, and CKAN
  refuses to save a private dataset without an organization. Sysadmins see all
  of them. The clean-up page and the migration use the same rule, and a skip in
  the migration is only written for a dataset the user may edit. FYI: after an
  organization is deleted, the datasets it leaves without an organization cannot
  be saved, from *To do* or anywhere else, until the search index is rebuilt
  (`ckan search-index rebuild`): CKAN still reads their old organization from
  the index;
- a publisher can also be permanently deleted (`/actors/<id>/delete`), sysadmin-
  only like merging. Datasets that had it as publisher have that field
  cleared; contact points it owned become standalone rather than being
  deleted themselves. This is a real delete, not a soft-retire -- see
  "Merging two publishers" above for why that distinction matters;
- a contact point can likewise be permanently deleted
  (`/contactpoints/<id>/delete`), sysadmin-only. It is removed from the
  `contact_point_ids` of any dataset that listed it (other contact points
  on the same dataset are left alone); an owning publisher, if any, is
  unaffected.

## Activating on an existing installation with datasets

Enabling this extension on a CKAN instance that already has datasets does not
retroactively link anything: every existing dataset starts out with no
publisher and no contact point in the registry, because those are new,
separate fields the extension adds via Scheming (see "Scheming integration"
above). Three features exist specifically to help you find and fix these
datasets afterwards; none runs automatically, so plan to use them as a
one-time cleanup pass after activation.

**Create contact points from the datasets: the migration (`/actor-registry/migrate`).** A tab of *Contact points* while the migration is
open: shown while datasets wait (and then *Contact points* opens on it) or skipped ones are left, and always for a sysadmin, since
datasets harvested or imported later may need it; with only skipped ones left it opens on them. If your datasets
already hold contact details in CKAN's own free-text fields, this page turns
them into shared contact points. It reads ckanext-dcat's free-text contact
point (the field `contact`) when a dataset has one, because ckanext-dcat
exports it before Maintainer; otherwise Maintainer, and Author only when a
dataset has no maintainer. A second dcat contact point is shown as "also
mentioned". It reads them on the datasets that have no contact point yet,
and groups them by email address (or by name when there is no valid
address), showing the spellings used and any existing contact point with the
same address. For each group you create a contact point, link to an existing
one, or skip; clear the datasets that belong elsewhere and they stay for a
later round. One email address may back several contact points. The page
shows how many datasets still have their contact details only in the old
free-text fields (and how many of those you skipped), and how many are linked.

As soon as a dataset has a contact point, its old fields are hidden in the
form too, as on the page and in the export; their values stay stored. A
skipped dataset comes back among the remaining ones when its old contact
details change.

**Contact details in fields of your own.** Some catalogues keep the contact
in fields of their own, as extras or fields of a Scheming schema, such as
`contact_point_name` and `contact_point_email` (the DCAT-AP names), or
ckanext-dcat's older extras `contact_name` and `contact_email`. Name them in
`ckanext.actor_registry.migrate.contact_fields` and the migration reads them
too, after ckanext-dcat's `contact` and before Maintainer and Author:

```ini
ckanext.actor_registry.migrate.contact_fields =
    name:contact_point_name email:contact_point_email phone:contact_point_phone address:contact_point_address ;
    name:contact_name email:contact_email
```

A set is a list of `detail:field` pairs, and sets are separated by `;`; the
first set with a name or an email on a dataset is used, so a catalogue
harvested from several sources can name each source's fields. The details are
`name`, `email`, `phone` and `url`, and `address`. A new contact point gets the
name and email you give and the most common valid phone and web address of the
selected datasets, which the form shows; the address is only shown next to the
dataset, as the registry has no field for it. Every set needs a `name` or an
`email`. CKAN's own dataset fields (such as `maintainer` or `url`) cannot be
named, as they are not extras, and nor can `contact`, `contact_point_ids`,
`publisher` and `publisher_actor_id`, which the extension and ckanext-dcat
handle themselves; Maintainer, Author and ckanext-dcat's `contact` are read
anyway. The
default is empty: no other fields are read. A mistake in the setting stops CKAN
at start with a message that says what is wrong. A change in the fields brings
a skipped dataset back. In the export they follow the page: while the page
shows them, the extension's DCAT profile (`actor_registry_euro_dcat_ap_3`)
exports them as a contact point, and once a dataset has a contact point or the
migration is closed it leaves them out, as it does the old fields. A profile of your own that reads these fields must follow the same
rule itself, as the extension cannot change what another profile reads. To
hide them on the page as well, give them the snippets below; `ckan
actor-registry schema` does that for the fields in the setting, and keeps a
text area (an address on several lines) as a text area while it can be edited
(`legacy_form_snippet: textarea.html`).

**Closing the migration.** When you are done, a sysadmin closes the migration
on the same page. The old contact fields (Maintainer, Author and, in a schema
made by `ckan actor-registry schema`, ckanext-dcat's free-text contact point)
and ckanext-dcat's free-text publisher, are then hidden in forms and on dataset pages (a sysadmin can read what they
hold under a fold in the form) and are no longer exported; their values stay stored, and saving a
dataset keeps them. It takes effect at
once, without a restart, and the migration can be reopened. If datasets are
still without a contact point, the page says how many, and how many of them were
skipped, and asks you to confirm. Closing sets
`ckanext.actor_registry.legacy_contact_fields` to false at runtime (see
[Installation](docs/INSTALLATION.md#ckans-own-contact-fields-in-the-dcat-export)).

Hiding needs one thing in your schema: give the old fields the extension's
snippets for old fields, which show them while the migration is open and the
dataset has no contact point from the registry:
`legacy_contact.html` for CKAN's own fields, `legacy_dcat_contact.html` for
ckanext-dcat's `contact` and `legacy_dcat_publisher.html` for its `publisher`. `ckan actor-registry schema` sets them for you; by
hand, it looks like this:

```yaml
- field_name: maintainer
  label: Maintainer
  form_snippet: legacy_contact.html
  display_snippet: legacy_contact.html
# ... and the same for maintainer_email, author and author_email, and for the fields of
# ckanext.actor_registry.migrate.contact_fields
```

A schema without these fields has nothing to hide. A theme that overrides
Scheming's `additional_info.html` block itself must leave out rows with
`display_snippet: legacy_contact.html`, `legacy_dcat_contact.html` or `legacy_dcat_publisher.html` while the
migration is closed or the dataset has the registry field that takes over (contact points, publisher), as the
extension's own version does; otherwise the page shows what the export leaves
out.

The original fields are never changed: linking only sets the contact points,
through a partial update that checks `package_update` for each dataset. A
dataset that fails your schema's validation is reported and the others are
still linked. Editors see and migrate only the datasets they may edit;
sysadmins all of them. Every decision is logged in the
`actor_registry_migration_decision` table (run `ckan db upgrade -p
actor_registry`).

**A *To do* page (`/actor-registry/todo`).** The first page of the registry's
menu lists the active datasets the user may edit that are missing something
(sysadmins: all of them, others by CKAN's own rule for editing a dataset, as the
number next to *To do* counts them), with a direct link to each one. By default it shows the datasets missing *either* a publisher or a
contact point; the *Show datasets that lack* buttons narrow that to *Both* (the
datasets nobody has touched yet), *Publisher* or *Contact point*. A search and
filters on tags (a dataset has all the chosen ones) and organisations (it
belongs to one of them) find datasets on one theme; a tag or organisation applies
as soon as it is chosen. On each row they choose what it lacks,
and they can tick many rows and choose in the bar above or below the list what
they should all get; one Save saves both, a row's own choice first. What is
missing stands out, and what is set has an Edit link to the dataset's form;
*Create new…* in a list adds a publisher or contact point there and then.
Nothing already set is overwritten, leaving the page with something ticked or
chosen but not saved asks first, and a save or a filter comes back to the list,
not to the top of the page. The list is paginated; on a narrow screen each row
is shown as a block. While the migration is open, the page says how many of the datasets that lack a
contact point were skipped there, with a link to them.

**An inline fix on the dataset's own page.** Opening any dataset that is
missing a publisher and/or a contact point shows a warning box near the top
of the page with the same selector widgets (including "create new...") used
in the full dataset edit form, so editors recognize the control instead of
having to find the right field inside the advanced edit view. Saving it
performs a partial update -- only the field(s) you actually filled in are
touched, the rest of the dataset is left alone -- and requires the normal
`package_update` permission for that dataset, not sysadmin. The prompt
follows your schema: it asks for a contact point when the schema has that
field, and for a publisher only when the schema requires one.

**Deactivating and cleaning up.** Deactivating a publisher or contact point
stops new use of it: it is no longer offered in the forms, and choosing it
anyway gives a message that names it. Datasets that already use it keep it and
can still be saved; the form shows it marked *inactive* instead of dropping
it. The clean-up (`/actor-registry/cleanup`, the *Inactive or removed* tab of *To do*, also hinted on the
registry pages) lists the inactive records still in use, and datasets that
point to records that no longer exist, and replaces or removes such a
reference on the datasets you may edit (editors their own, sysadmins all; a
merged publisher suggests the one it was merged into).

All three rely on `ckanext-scheming`, so they only cover dataset types managed
by Scheming (the migration only those whose schema has the contact points
field).

## Upgrade note for the prototype

The migration history retains the table name
`contactpoints_alembic_version`. This is intentional so installations upgraded
from the earlier, unpublished `ckanext-contactpoints` prototype preserve their
existing data. New installations should use only the `actor_registry` plugin
and migration command.

Upgrading from the 0.1.0 source snapshot? See the "Upgrading" section of the
[0.2.0 release notes](docs/RELEASE_NOTES_0.2.0.md): run the migration, and note that the
translation keys changed with the UI wording.

## Known limitations

- no Action API is provided for registry administration;
- there is no import/export command for registry data;
- browser-based (end-to-end) tests and a formal security review are still
  pending;
- selection and validation of identifier schemes and publisher-type
  vocabularies is left to the deploying catalog;
- the dataset lists on publisher and contact point pages do not include private
  datasets that a user can only see as a *dataset collaborator* (see "Access
  control and data handling").

See [CHANGELOG.md](CHANGELOG.md) for release contents and
[CONTRIBUTING.md](CONTRIBUTING.md) for how to help. Please report security
issues according to [SECURITY.md](SECURITY.md).

The automated and manual test strategy is documented in
[TESTING.md](TESTING.md).

## Development transparency

The implementation and documentation were developed by Björn Hagström with
assistance from OpenAI's ChatGPT and Codex and, from version 0.2.0, from
Anthropic's Claude Code. The human maintainer directs, reviews and accepts
responsibility for the released work, including its correctness, security,
licensing and provenance. See [AI_ASSISTANCE.md](AI_ASSISTANCE.md).

## License

MIT. See [LICENSE](LICENSE).
