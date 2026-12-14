# Changelog

All notable changes to this project will be documented in this file. The format
is based on Keep a Changelog, and the project follows Semantic Versioning.

## [Unreleased]

## [0.10.0] - 2026-12-14

### Changed

- **CKAN 2.10 is supported**: the suite runs on the newest 2.10 in CI next to 2.11.1, the newest 2.11 and 2.12. On
  CKAN 2.10 the publisher merge page (`/actors/merge`) was taken for a publisher named "merge"; its route now comes
  before the publisher pages, as CKAN orders `/dataset/new` before `/dataset/<id>`.
- The forms on this extension's own pages are checked the same way on CKAN 2.10, 2.11 and 2.12. The quick-create
  panels send the form token under the field name the site has set (`WTF_CSRF_FIELD_NAME`), as CKAN's own
  scripts do.
- **The JavaScript tests ship with the package**, like the Python tests, so `node --test` runs them from an installed
  copy too. `TESTING.md` lists what the suite covers since 0.8.0: contact fields of your own, free-text contact points
  in the export, page equals export, closing the migration, merging and cleanup, navigation and the JavaScript tests.
- **To do lists only the datasets you may edit** (a sysadmin still sees all): the list, its heading, the counts of the
  *Show datasets that lack* choices and the filters now agree with the number next to To do. Before, an editor also saw
  other organisations' datasets, without a box, so the page said 5 where the menu said 4. What you may edit follows
  CKAN's own rule for editing a dataset (`package_update`): besides the datasets of organisations where you may edit,
  datasets without an organisation when CKAN lets you edit those and `ckan.auth.create_unowned_dataset` is on (without
  it such a dataset cannot be saved), and datasets you are a collaborator on as editor or admin when
  `ckan.auth.allow_dataset_collaborators` is on. It never shows more than you may read, and never a private dataset
  without an organisation (deleting an organisation can leave one behind): only its creator may read it and CKAN
  refuses to save it, so it is left to sysadmins.
  The number next to To do, the clean-up page and the migration of contact points use the same rule, so they now
  include those datasets too, and a skip in the migration is written only for a dataset you may edit (it was written
  for any dataset on the page).

### Fixed

- **The dataset form's publisher and contact point panels**: a publisher created or renamed with *Create new publisher*
  is offered at once under the contact point panel's *Belongs to organization*, in its place in the A-Z order, without
  reloading the page (also in the note on a dataset page that lacks them). The note *Preselected from the publisher you
  used last* goes once another publisher is chosen or a new one is created. *Editing here updates ... everywhere it is
  used* shows only when you edit a publisher or a contact point, not when you create one.
- **CKAN 2.10 and 2.11**: the number next to To do and on the tabs was white on white, read only by a screen reader:
  the badges used Bootstrap 5.2's `text-bg-*`, which these versions (Bootstrap 5.1.3) lack. They use `bg-* text-dark`
  now. The searchable publisher and contact point lists in the dataset form no longer carry `form-control`, which
  Select2 3.5 (CKAN 2.10 and 2.11) copied to its own box and gave it a second frame and arrow; CKAN's own searchable
  lists have no class either.
- **To do on a narrow screen**: below 576 px each row is a block, its cells one under the other with the column's name,
  so nothing is cut off and nothing needs scrolling sideways. The wide table is unchanged.
- **Merging publishers**: when you chose which publisher remains, the values in the field table stayed on the first
  publisher, so the one you kept could end up with the other's name. They now follow the publisher you keep (or take
  the other's value where the kept one has none), except a field you picked or typed yourself. The placeholder of the
  own-value column, cut off in Swedish, is shorter ("Replaces the choice", "Ersätter valet").
- The Swedish note on a dataset that lacks a contact point carried a leftover sentence asking an editor who is
  already signed in to sign in.

## [0.9.0] - 2026-12-07

### Added

- **The migration reads contact details in fields of your own**: the setting
  `ckanext.actor_registry.migrate.contact_fields` names them, as extras or fields of a Scheming schema, for example
  `name:contact_point_name email:contact_point_email phone:contact_point_phone`. Several sets can be given, separated by
  `;`, and the first with a name or an email on a dataset is used. They are read after ckanext-dcat's `contact` and before
  Maintainer and Author; a new contact point also gets the most common valid phone and web address of the selected
  datasets (shown in the form), and an address is shown next to the dataset. In the extension's DCAT profile they
  follow the page: exported as a contact point while the page shows them, left out once a dataset has a contact point
  or the migration is closed. `ckan actor-registry schema` keeps them as legacy fields (`--contact-fields`), a text
  area as a text area. Empty by default, so nothing changes until it is set.

### Changed

- **The extension's DCAT profile builds every contact point from free text itself**, instead of ckanext-dcat's base
  profile: ckanext-dcat's `contact`, the fields of `ckanext.actor_registry.migrate.contact_fields`, and one from the
  first of `contact_*`, Maintainer and Author with a name or an email (its name and email together; ckanext-dcat took
  the name and the email from different fields). Only fields the dataset page shows count, in the order the migration reads them,
  and the same contact is exported once with every detail any of them has. A contact point from Maintainer or Author
  is now a `vcard:Kind` (was `vcard:Organization`), like the registry's. ckanext-dcat's `dcat_` prefixed extras are no
  longer exported beside registry contact points or once the migration is closed, and `dct:creator` has only the parts
  of Author the page shows. A contact with only a URI is kept, as ckanext-dcat links it, and a hidden `dcat_` extra
  never stands in for a shown schema field without a value.
- **ckanext-dcat's contact gives way to registry contact points on the page too**, also without the legacy snippet of
  `ckan actor-registry schema` (a plain field that happens to be called `contact` is left alone, on the page and by the
  schema tool): the export already gave only the registry's contact points.

### Fixed

- **A web address that Python cannot parse** (such as `https://[example.org`) is refused as invalid instead of
  raising an error, in the forms and in the migration.

## [0.8.1] - 2026-12-06

### Changed

- **A contact point named after its email is listed once** in the lists of contact points on the migration page and
  in To do, also one just made with *Create new…*: its email in brackets only when it differs from the name, not
  "desk@example.org (desk@example.org)". A candidate's heading compares the two regardless of case.
- **Closing the migration says how many of the datasets without a contact point were skipped**: "Of these, 44 were
  skipped in the migration."
- **To do says how many of the datasets that lack a contact point were skipped in the migration**, with a link to
  them, so its number no longer seems to contradict a migration with nothing left. It is shown where the list holds
  them all (*Either* and *Contact point*, without filters), and not once the migration is closed.

## [0.8.0] - 2026-11-29

### Added

- **The registry's publisher in `ckan actor-registry schema`.** Where the source has ckanext-dcat's free-text
  `publisher`, the copy gets `publisher_actor_id` before it and keeps `publisher` as *Publisher (free text)*
  (`legacy_dcat_publisher.html`), shown and exported by the same rules as the old contact point. Run the tool again to
  get it. `--with-publisher` adds the registry's publisher to a schema without ckanext-dcat's publisher too.

### Changed

- **The note that a dataset lacks a publisher or contact point is only shown to someone who may edit it**, with the
  form to fix it on the page. A visitor, and a signed-in user who may not edit the dataset, no longer see "Contact
  point missing. Log in with permission to edit …".
- **A publisher's and a contact point's own page has an Edit button** for everyone who may edit (signed in), as the
  lists do.
- **The registry's tables scroll sideways in their own box on a narrow screen**, instead of pushing Status and Edit
  outside the page.
- **To do's choices for several datasets fit a narrow screen**: a long contact point (name and email) no longer
  pushes the choice past the edge.
- **The old free-text fields in the form only where they hold something.** A dataset without old contact details (or
  an old publisher) gets only the registry's fields, also a new dataset; one with old details shows them, with a
  request to move them to the registry, while the migration is open and the registry field is empty. Otherwise they
  are hidden and kept as before; a sysadmin can read what they hold under a fold (*Show the old details*).
- The dataset page leaves out an empty *Publisher* or *Contact points* row (the registry's fields), as it does the old
  ones.

### Fixed

- **A publisher or contact point created after a failed save got a URI that led nowhere.** The form showed the URI
  made from the failed attempt's id, and the next save kept it under another id. The form now shows what was
  entered, and the URI is made from the id that is saved.
- **"Create new publisher" in the dataset form left Kind empty**, so the save failed with "The kind must be either
  organization or person" on a field that does not look required. Kind starts at Organization again, as in the
  full form; the contact point panel's organization starts at "No link".
- **A page of the registry that a visitor may not open said so only in English** ("You don't have the permission
  to access the requested resource"), also on a Swedish page. It now says why, in the visitor's language: log in to see
  the publishers and contact points, only sysadmins can use the page, or you may not edit the dataset.
- **The README's CSRF setting is for CKAN 2.11** (`ckan.csrf_protection.ignore_extensions = false`); CKAN 2.12 has no
  such option and protects every form.
- **Language codes written with a dash** (`pt-BR` in `ckan.locales_offered`) are the same as CKAN's `pt_BR`, so a
  language is not offered twice. A contact point's name migrated from `name_translated` is read in the default
  language by `language.match` (`sv_SE` finds `sv`, and the other way round), the rule of `language_codes.py` in our
  other extensions.

- **The package imports where no other extension declares the `ckanext` namespace.** It now declares it the legacy way,
  as CKAN and most extensions do (`namespace_packages` and `declare_namespace`), so the wheel installs a `-nspkg.pth`
  file. Before, a CKAN whose `ckanext` package uses `pkg_resources` did not see an installed (not editable) copy unless
  another extension such as ckanext-scheming declared the namespace.

## [0.7.0] - 2026-11-18

Upgrade from 0.6.0: install the package, run `ckan db upgrade -p actor_registry` (migration 010, two new tables) and
restart CKAN.

### Added

- Names in several languages. A publisher's or contact point's name, and a publisher's description, can be given in
  each language the portal offers besides its default one: one field per language in the form and in the dataset
  form's quick panels, labelled with its code (*SV Name*, *EN Name*) as ckanext-fluent does. A quick panel sends
  only the names the editor changed. Pages, lists, pickers
  and the dataset page show the visitor's language, falling back to the default name; the DCAT export carries every
  language with its language tag (`foaf:name`, `vcard:fn`). Merging two publishers offers a choice per language.
  A record without translations is shown and exported as before. `as_dict()` has the new keys `display_name`,
  `translations` and `name_translated` (and `display_description` for a publisher); the existing keys are unchanged.
  A language code is stored as CKAN writes it (`pt-BR` is kept as `pt_BR`), and a translation in the default language
  is not kept: the default name is the name in that language, also in the export.

### Changed

- `actor_registry_actor_merge` takes `translations`, a choice per language, and the contact point migration also matches
  a contact point on a name in another language.
- *To do*: arrow keys in the tag and organisation lists no longer apply a filter at every step (some browsers change
  a closed list's value at once); a choice made with the keyboard applies on Enter or when the list is left.

### Fixed

- Editing a selected publisher or contact point that had become inactive, from the dataset form's quick panel,
  emptied its details: kind, identifier, identifier scheme and URL of a publisher, email, phone, URL and organization
  of a contact point. The form now carries the record's details for such a choice too.
- A network error in a quick panel showed the browser's own message in English; it is now shown in the page's language.
- The merge page showed a publisher's stored kind (`organization`); it now shows its label.
- `__version__` in the package said 0.5.0; it now follows the release.

## [0.6.0] - 2026-11-17

Upgrade from 0.5.0: take a backup, install the package, run `ckan db upgrade -p actor_registry` (migration 009, which cannot
be undone) and restart CKAN.

### Added

- A *To do* page (`/actor-registry/todo`), first in the registry's menu with the number of datasets the user may edit that lack
  a publisher or a contact point, plus what there is to clean up. It lists the datasets that lack one (*Show datasets that lack*,
  *Either* by default), and on each row the user may edit, a choice of publisher and of contact point where one is missing, shown
  so that it stands out; what is already set is shown by name, with an Edit link that opens the dataset's form at that field. A bar above and below the
  list holds what the ticked rows should get, with *Select all*. One Save, in either bar, saves it all: each row's own choices and
  the bar's choices on the ticked rows (a row's own choice first); its button says how many datasets that is, or what is missing.
  A search (title, name, description) and filters on tags (a dataset has all of them) and organisations (any of them) narrow the
  list, so datasets on one theme can get the same at once; a tag or organisation applies as soon as it is chosen, and each chosen
  one is shown with a link that removes it. A save, a filter and the page links come back to the list, not to the top of the page,
  and the messages are shown at the list. Each list has *Create new…*, which saves a new publisher or contact point (name, and kind
  or email) and chooses it. Ticked rows are shaded and rows with a choice that is not saved are marked *Not saved*; leaving the
  page with anything ticked or chosen asks first, saying what would be lost. Every change goes through `package_patch`; a
  publisher or contact point that is already set is never overwritten (the dataset row is locked while it is read and saved), and
  the messages say how many datasets got each publisher and contact point, how many kept theirs, that a dataset which no longer
  lacks what the list shows leaves it, and how many ticked rows got nothing. A dataset only lacks a publisher or a contact point
  when its type's schema has that field, so with a schema without the publisher field the page asks only for contact points.
- *Publisher or organization?* in the left column of Publishers: why a publisher is set besides the organisation. The dataset
  form's publisher field links to it.
- A table of contents in the left column of the registry's pages that have one: the page's headings, shown when there are two or
  more, kept in view while scrolling on a wide screen, with the heading being read in bold (a heading chosen in the list, and
  at the bottom of the page the last one).

### Changed

- The registry's menu is To do, Publishers and Contact points. *Cleanup* is the second tab of To do (*Inactive or removed*), and
  the migration is the second tab of Contact points (*Create contact points from the datasets*). While the migration is open, the
  tab is shown while datasets wait or skipped ones are left, and always for a sysadmin. While datasets wait, *Contact points*
  in the menu opens on the tab; with only skipped ones left it opens on the list, and the tab opens on the skipped ones. A sysadmin reopens a closed migration from a link under the
  contact points. The addresses of both pages are unchanged. Publishers says that publishers are
  not taken from the datasets.
- The list of datasets that lack a publisher or a contact point moved from the *Publishers* page to *To do*. The old addresses
  (`/actors?missing=…`, `/actors/unlinked-datasets`) redirect there, and the Administration tab, the dashboard tab and the
  migration page's link lead there. A theme that overrides `actor_registry/actors_index.html` or
  `actor_registry/linked_datasets.html` must drop the list from its copy: those templates no longer get its variables.
- A publisher or contact point created on a page in another language than the default got that language in its URI
  (`…/sv/actors/<id>`). New records get a URI without it, and migration 009 removes it from the URIs the registry made
  (one segment that is a language CKAN knows, then the record's page and its own id). Any other URI is left as it is.
- A dataset with a registry contact point hides the old contact fields (Maintainer, Author, ckanext-dcat's contact point) in the form
  too, as the page and the export already did, also while the migration is open. Their values are still sent along with every save.
  If a hidden value fails validation (an old "n/a" in a schema that validates the email fields), the field is shown again with its
  error, so the editor can correct it instead of being unable to save the dataset.
- Migration page: the overview shows the datasets whose contact details are only in the free-text fields (of which skipped) and the
  datasets linked to a contact point (all of them, also those linked in the form), instead of a total that never changes once datasets are linked and a "remaining" row.
- Publishers page: the "Show merged/retired publishers too" box and its help text only appear when there are such publishers, and
  merging only when there are at least two active publishers. Contact points page: the same for "Show inactive contact points too".

### Removed

- Migration page: *Changed since linking* and its choices (update the contact point, link another one, create a new one, keep it).
  With the old fields hidden on a linked dataset there is nothing left to follow up; decisions stored by earlier versions are kept.

## [0.5.0] - 2026-11-14

No database migration. To move a catalogue's existing schema over to the registry, use the new schema tool
(`docs/INSTALLATION.md`).

### Added

- `ckan actor-registry schema SOURCE` (or `python -m ckanext.actor_registry.schema_tool SOURCE` without a CKAN configuration) writes
  your own copy of a Scheming schema, such as ckanext-dcat's `dcat_ap_full`, with the registry's contact points (`contact_point_ids`)
  where the free-text contact point was. The old field is kept as a legacy field (`legacy_dcat_contact.html`), like Maintainer and Author in
  the migration example: shown while the migration is open, hidden but sent along with every save once it is closed, because CKAN clears a
  stored value that a save does not send. Translated subfields (ckanext-fluent, such as `name_translated` in `dcat_ap_multilingual`) are
  sent along too. Nothing from the source schema ships with the extension.
  CKAN's own Author, Maintainer and their emails are kept the same way (`legacy_contact.html`), so the tool is the standard path for a
  catalogue without ckanext-dcat too, from its own schema or from `ckanext.scheming:ckan_dataset.yaml`.
  A legacy field loses `required` (it is hidden once the migration is closed), and the source may also be a `file:///` URL.
  A source URL with a user name or password is refused (urllib does not send them) without quoting them.
- `docs/INSTALLATION.md` starts with a table of the choices to make (Scheming or not, ckanext-dcat or not, existing contact details,
  publisher), and `AGENTS.md` gives an AI assistant installing the extension the same choices and what not to guess.
  `AGENTS.md` and `TESTING.md` are included in the source distribution.
- The migration page reads ckanext-dcat's free-text contact point (the field `contact`) before Maintainer and Author, as ckanext-dcat's
  export does; a second one is shown as "also mentioned". Datasets linked or skipped before keep their fingerprint unless they also have a
  stored dcat contact point: those are listed once more (as changed, or as remaining) so that an editor sees the new source.
  A contact point with only a translated name (`name_translated`, as in ckanext-dcat's multilingual schema) is read in the site's
  default language, and a change to any of its translations counts as a change since linking.
- The registry is one tab, "Actor registry", in Administration; its pages show the Administration tabs (for sysadmins) and, under them, a
  submenu: Publishers, Contact points and, for those who may migrate, Migration and Cleanup, with a small number when something waits.
  The new setting `ckanext.actor_registry.admin_tab = false` turns the Administration tab off for portals that link to the registry
  from their own header.
- A tab "Actor registry" on the user's dashboard (for those who may edit at least one dataset) and a "Manage publishers" / "Manage contact
  points" link next to the two fields in the dataset form (opens in a new tab).
- The choices of "Missing:" on the publishers page show how many datasets each lists.
- The migration example schema (`actor_registry_migration_schema.yaml`) has a Landing page field (CKAN's own `url`).

### Changed

- The DCAT profile leaves out a value stored in ckanext-dcat's `contact` field when the page does not show it: the schema has no such
  field, or it is the legacy field and the migration is closed. A dataset whose only contact point was such a value has none in the
  export after the upgrade; link it to a contact point in the registry (the migration page lists it).
- The migration page counts a dataset linked through it as linked even when its old value is gone since.
- Migration page: the texts about closing and reopening, and the status lines, speak of the old contact fields (Maintainer, Author and
  ckanext-dcat's free-text contact point) instead of Maintainer and Author only (new translations).
- Migration page texts: the overview counts "Datasets with contact details in free-text fields", and *Changed since linking* speaks of the
  free-text contact details (both strings have new translations).
- Migration page: every group uses the same table, large or small. The datasets are ticked when they are included, one box in the heading
  ticks all or none (in between when some are ticked), and the headings sort the rows (dataset, organisation, source, name, email; a second
  click reverses) in the page's language. The ones that are not ticked are sent as the datasets to leave out. Without JavaScript the
  "Leave out" boxes work as before. Labels of checkboxes and radio buttons no longer get a colon from CKAN's stylesheet, nor do
  the "Show merged/retired publishers too" and "Show inactive contact points too" boxes.
- Migration page: the button says how many datasets it will act on ("Apply to 42 datasets") and cannot be pressed for none.
- The migration and cleanup pages also answer with a trailing `/` in the address.

### Fixed

- The documentation said that Scheming cannot read a schema from a file path; a `file:///` URL works (a bare path does not).
- `docs/INSTALLATION.md`: `actor_registry` before `scheming_datasets` is also what hides the old contact fields on the dataset page
  once the migration is closed.
- README: a value in a field the schema lacks was said to stay in the database; the next form save clears it (CKAN's own columns too).
- Migration page: linking or skipping the last group on the last page showed "Nothing remains to migrate." although groups
  were left; it now shows the last page that exists.

## [0.4.1] - 2026-10-08

No code or database changes since 0.4.0.

### Changed

- README: links the overview video on YouTube (90 seconds), at the top and in the documentation list.

## [0.4.0] - 2026-10-08

First beta. No code or database changes since 0.3.1.

### Changed

- The extension leaves alpha: the development status is now Beta (PyPI classifier, README, SECURITY.md,
  CONTRIBUTING.md). Still no formal security audit.
- README: migrating existing contact details (CKAN's Maintainer and Author fields) is now a section of its own near
  the top, with screenshots of the migration page and the cleanup page, and it is the first item in the feature list.
  A new "Languages" section says how to add your own language.
- Documentation: sixteen screenshots (all in English) and a GIF of merging two publishers in `docs/images/`.
  The README's captions and its text about the "missing" prompt match them.

## [0.3.1] - 2026-10-07

### Changed

- The package is on PyPI: `pip install ckanext-actor-registry` is the documented way to install it.
- The two i18n extraction tests are skipped when run from an installed package, which has no
  `babel.cfg`, instead of failing.

## [0.3.0] - 2026-10-07

### Upgrading from 0.2.x

- Run `ckan db upgrade -p actor_registry` (new tables, migrations 007 and 008).
- **List `actor_registry` before `scheming_datasets` in `ckan.plugins`.** 0.2.x
  documented the opposite order. CKAN takes a template from the plugin listed
  first, and the new `additional_info.html` override only applies when
  `actor_registry` comes first. In the old order the dataset page keeps showing
  Maintainer and Author while the DCAT export leaves them out, so the page and the
  export disagree.

### Added

- A shown Author is exported as `dct:creator` (DCAT-AP-SE: *producent*), so
  the export says what the dataset page says.
- *Cleanup* page (`/actor-registry/cleanup`): inactive publishers and contact
  points still used by datasets, and references to records that no longer
  exist; replace or remove them on the datasets you may edit.
- "Migrate to Actor Registry" (`/actor-registry/migrate`, a new tab): turns the
  contact details in CKAN's Maintainer and Author fields into shared contact
  points. Groups by email address, shows name variants and matching contact
  points; create, link to existing or skip, in rounds. Original fields are
  never changed; editors migrate their own datasets. Decisions are logged in
  a new table (migration `actor_registry_007`).
- The migration page shows a group of more than 25 datasets compactly: all of them are included, and
  the datasets to leave out are ticked in a scrollable list. Only those are posted, so a group of
  thousands of datasets is not refused by the web framework's form-size limit.
- Migration: *Changed since linking* lists linked datasets whose Maintainer or
  Author changed afterwards, with old and new values; update the contact
  point, link another, create a new one or keep it (migration
  `actor_registry_008` stores the values a decision was made on).
- Migration: *Close the migration* (sysadmins) hides Maintainer and Author in
  forms and on dataset pages and stops exporting them, at runtime and without
  deleting anything; it can be reopened. Asks for confirmation while datasets
  still lack a contact point. New `legacy_contact.html` form and display
  snippets for those fields.
- Setting `ckanext.actor_registry.legacy_contact_fields` (default `true`):
  when `false`, the DCAT export never uses CKAN's free-text contact fields
  (Maintainer, Author, ckanext-dcat's `contact_*` extras). Stored values are
  not changed.
- `docs/CATALOGUE_SETUPS.md`: common ways catalogues relate organizations,
  publishers and contact points, with a recommendation for each.
- A second example schema, `contact_points_only_schema.yaml`: organization and
  contact points without a publisher field, for catalogues where the owner
  organization is the publisher. With tests, including that the DCAT export
  then uses the organization as publisher.
- README section "Choosing your fields": why and how to choose between
  organization, publisher and contact points, how CKAN's own Author/Maintainer
  fields map, and that the schema decides which fields a dataset has (the
  optional legacy contact snippets can hide Maintainer and Author).

### Changed

- What visitors see is what is exported: the dataset page now shows an
  inactive publisher or contact point (the export already contained it), the
  export follows a merged publisher to its target (as the page did), and
  Maintainer/Author are not shown when the dataset has registry contact
  points (they were not exported). README: "What visitors see is what is
  exported", with the deliberate exceptions.
- The publisher is optional in `actor_registry_schema.yaml`. When it is
  optional and empty, the form explains that the organization is given as
  publisher in the DCAT export; the dataset page shows no publisher.
- The "missing" prompt on a dataset page follows the schema: it asks for a
  publisher only when the schema requires one, never for a field the schema
  lacks, and its heading names what is missing.
- The Edit and Delete buttons in the publisher and contact point lists are
  spaced, kept on one line, aligned with the row and identical in both lists;
  Delete is outlined instead of filled. Identifiers no longer wrap.
- The publisher and contact point pages are tidier: empty fields are no longer
  shown as "–", the dataset counts use real plural forms ("Linked to 1
  dataset", "Linked to 4 datasets", also on the delete and merge pages), each
  linked dataset shows its organization and when it was last updated, and the
  contact point breadcrumb names the contact point. The pages use the full
  width.

### Fixed

- Maintainer and Author that the schema does not show on the dataset page are
  no longer exported (ckanext-dcat used them as a contact point anyway).
- A deactivated publisher no longer locks the datasets that use it, the same
  way as for contact points; the form shows it marked inactive, and choosing
  an inactive or missing publisher gives a message that names it. Inactive
  publishers are no longer offered as "Belongs to organization" for a new
  contact point.
- A deactivated contact point no longer locks the datasets that use it: they
  can be saved, and the form shows it, marked inactive, instead of dropping it
  silently. Choosing an inactive contact point anew, or one that no longer
  exists, gives a message that names it.
- `ckanext.actor_registry.legacy_contact_fields` set to false in the ini file
  is read correctly after CKAN reloads its runtime settings (it can then be an
  empty string).
- A dataset with a broken stored `contact_point_ids` value (invalid JSON, as old
  imports can have) no longer makes the Publishers page and the worklist fail;
  such a value counts as no contact point, and a bare id as one.
- The DCAT export no longer adds Maintainer or Author as a second contact point
  when a dataset has registry contact points.
- Contact point and publisher references stored as JSON text are resolved like
  lists.
- Visitors who are not logged in no longer see the administration tabs
  (Sysadmins, Config, Trash) or the registry tabs on a publisher's or contact
  point's public page; logged-in users see only the registry tabs, sysadmins
  see all.

## [0.2.3] - 2026-10-01

### Changed

- The phone help text no longer refers to DCAT-AP-SE: "Include the country code, e.g. +46
  or +49, so the number works from other countries too." The README and the profile
  describe the telephone export as the usual vCard form, which ckanext-dcat itself lacks.
- The documentation speaks of DCAT-AP and national profiles based on it, with the Swedish
  DCAT-AP-SE only as an example of a national validator.
- A new language needs only its catalogue: the plugin offers every locale with a compiled
  `.mo` file in `i18n/` instead of a fixed list. A contributed language may be partial
  (untranslated strings show in English); only the maintained Swedish catalogues must be
  complete. A test checks that every `.mo` matches its `.po`, and CONTRIBUTING.md says how
  to contribute a language.

## [0.2.2] - 2026-10-01

### Fixed

- Swedish translations for the 13 strings added with contact point deletion
  (confirmation page, list filter, messages). They were missing from the
  `.pot` and `.po` files and showed in English on Swedish pages.
- New test: every string a fresh extraction finds must be translated in every
  shipped catalogue.

## [0.2.1] - 2026-09-22

### Fixed

- `examples/ckan-2.12/smoke_check.py`: the resource-creation step's POST response was
  discarded, so a server error there could still end in "All checks passed." The
  underlying cause was in the script itself: its hidden-field parser assumed
  `type="hidden"` came first in the tag, which is not true of CKAN 2.12's resource
  form, so the required (and CKAN-mandated) `id` field was silently dropped from the
  submission, causing a real HTTP 500 (`KeyError: 'id'` in CKAN core). The parser is
  now attribute-order independent, and the step's response is checked like every
  other step.
- `examples/ckan-2.12/smoke_check.py`: `CKAN_SITE_URL` is now read from the process
  environment first, falling back to `.env`, so a one-off `CKAN_SITE_URL=... python3
  smoke_check.py` (for a non-default port) is honoured instead of silently testing
  the wrong server.

### Added

- a regression test confirming that migration `006` fails clearly, and does not drop
  data, when a database already has active publishers with a duplicate
  (identifier_scheme, identifier) pair -- the behaviour the migration's own docstring
  and this changelog already documented, now exercised.

## [0.2.0] - 2026-09-21

The first tagged release. It follows the initial source-only snapshot (0.1.0, below) and contains
breaking changes: translation keys changed with the UI text ("actor" is now "publisher"), migration
`006` adds a unique index, and CKAN 2.11.0 and older are not supported.

### Added

- an initial automated test suite for registry behavior, dataset projection and
  DCAT-AP 3 RDF serialization;
- a migration rehearsal that preserves records from the unpublished contact
  point prototype;
- Action API end-to-end tests for Turtle, RDF/XML and JSON-LD plus optional
  validation with the official DCAT-AP 3 SHACL shapes;
- documented RDF and interoperability design decisions;
- cross-registry validation preventing actors and contact points from sharing a
  URI.
- a GitHub Actions CI workflow running the automated test suite and the
  dependency-free JS regression tests on every push and pull request;
- a README section documenting how to activate the extension on an existing
  installation that already has datasets (the `/actors` worklist and the
  inline per-dataset fix-it prompt);
- `setup.py` project metadata (`url`, `author`, `project_urls`) now that the
  project has a public repository.
- permanent actor deletion (`actor_registry_actor_delete`, sysadmin-only),
  for actors -- active or already merged/retired -- that are no longer
  needed. Clears the actor as publisher on any dataset that had it, and
  decouples (does not delete) any contact points it owned;
- merged/retired actors are now hidden by default on `/actors`, with a
  checkbox to show them again.
- permanent contact point deletion (`actor_registry_contactpoint_delete`,
  sysadmin-only), mirroring actor deletion: removes the contact point
  from any dataset's `contact_point_ids`, leaves an owning actor
  unaffected;
- inactive contact points are now hidden by default on `/contactpoints`,
  with a checkbox to show them again.
- public dataset display snippets (`actor.html`, `contactpoints.html`) showing
  readable publisher and contact point details instead of stored ids; merged
  actors resolve to their survivor, inactive or missing references render
  nothing;
- `(identifier_scheme, identifier)` uniqueness among active actors, with
  server-side validation in forms and inline dialogs, a localised conflict
  message naming the existing actor, and a partial unique index (migration
  `006`; upgrading fails if duplicates already exist);
- email, URL, phone and kind validation/normalisation in every form and dialog. Emails are
  checked with CKAN's own `email_validator` (plus a dot in the domain, which CKAN itself does
  not require); a value that is unchanged from what is stored is not re-validated, so records
  saved before a rule existed can still be edited;
- opt-in validators `actor_registry_actor_exists` and
  `actor_registry_contactpoints_exist` for dataset schemas;
- localised field help texts shared by the admin forms and inline dialogs,
  a `sv_SE` catalogue, and a localised example schema
  (`ckanext/actor_registry/examples/`);
- `docs/INSTALLATION.md`, an install and compatibility guide for CKAN 2.11 and 2.12;
- `docs/TRANSLATIONS.md`, a guide to the translation catalogues and how to change or add strings;
- `examples/ckan-2.12/`, a runnable Docker Compose example (CKAN 2.11 or 2.12, PostgreSQL,
  Solr, Redis, ckanext-scheming 3.1.0 and this extension) with a smoke test;
- supported CKAN releases: 2.11.1 and later 2.11 patches, and 2.12. CI runs the full suite on
  2.11.1 (the oldest supported), the newest 2.11 patch and 2.12 with ckanext-scheming 3.1.0,
  and on 2.12 against scheming `master` (allowed to fail); `Dockerfile.test` and
  `docker-compose.test.yml` take the CKAN and scheming versions as build arguments.
- Swedish translations for the delete-confirmation pages (they were English-only);
- "Belongs to organization" can now be set in the inline contact point dialog
  (previously only in the admin form), with the same help text; a link must
  point at an existing, active actor.
- a contact point's page lists the datasets it is linked to, and an actor's page
  previews its first 10 (as publisher, and via its contact points) with a
  "Show all N" link to a paginated list (20 per page, A-Z) at
  `/actors/<id>/datasets` and `/contactpoints/<id>/datasets`. The lists are read
  from the database, not the search index, and respect dataset visibility:
  private datasets are shown only to sysadmins and members of the owning
  organisation.

### Changed

- documentation brought up to date for 0.2.0: the README is rewritten for the "publisher"
  wording, with a Documentation index and a note on each screenshot link (the screenshots are
  being retaken); `docs/BACKLOG.md` is now a short English backlog; CONTRIBUTING, SECURITY,
  TESTING, the release notes, the community announcement draft and the catalog submission
  draft are updated;
- validation now lives in ONE shared layer (`validation.py`) instead of in the views: the rules are
  CKAN validators collected in schemas that CKAN's own `navl` machinery runs, giving ordinary CKAN
  error dicts. The full forms, the inline dialogs and the merge action all use it, and an API added
  later would too;
- telephone URI normalization is shared by HTML helpers and RDF serialization;
- controlled theme and publisher-type URIs are explicitly typed as
  `skos:Concept` in RDF output;
- `CONTRIBUTING.md`'s development priorities no longer list a full Action API;
  see `docs/BACKLOG.md` for why that was deliberately deprioritized rather
  than deferred.
- the worklist of datasets that lack something, on `/actors`, previews 10 with an exact total and a
  "Show all" link to a paginated page (`/actors/unlinked-datasets`). A *Missing:* choice picks
  which datasets it lists: missing both a publisher and a contact point (the default), only a
  publisher, only a contact point, or either (`?missing=both|publisher|contact_point|either`).
  Like the other registry lists it reads from the database, not the search index;
- the contact point list links each name to the contact point's page, like the publisher list;
- a publisher is no longer presented as a contact point: its page, its "show all"
  page, the delete confirmation and the merge summary list only the datasets it
  publishes, not datasets that merely use a contact point that belongs to it;
- the contact point field "Belongs to actor" is now "Belongs to organization"
  (sv: "Tillhör organisation"), and the row is hidden on the public contact
  point page when no link is set;
- several contact points on a dataset page are visually separated.
- on the dataset page a publisher's type, web address, email and description are
  shown on their own lines under its name (values only, like the contact points)
  instead of the web address in parentheses;
- UI text now says "publisher" instead of "actor" throughout, in English and
  Swedish ("utgivare", not "aktör"), matching the dataset form. Only visible
  text changes; URLs, action names and code identifiers keep "actor". The
  translation catalogue keys change with the English text, so out-of-tree
  translations of the old strings need updating;

### Fixed

- `actor_registry_actor_merge` wrote the chosen field values (email, URL, identifier, ...) onto the
  surviving publisher without validating them, and an identifier that clashed with a third
  publisher's surfaced as a database error. The chosen values now pass the same rules as any other
  edit, and a violation is a `ValidationError` on `fields`, with nothing changed;
- an input longer than its database column (a name or identifier over 255 characters, an email
  over 320, a phone number over 100) crashed with a database error, i.e. an HTTP 500. Every
  field now has a maximum length and shows a translated message instead;
- the Persistent URI and Type fields of a publisher, and the URI of a contact point, were not
  validated on the server; they must now be absolute URIs (`http://`, `https://` or `urn:`);
- stored web addresses and URIs are only turned into links when CKAN's own `h.is_url` accepts
  them (also in the JavaScript previews, which allow only http(s)); anything else, e.g. a `javascript:` value from a
  row saved before validation existed, is shown as plain text instead of a clickable link;
- the queries that find the datasets linked to a publisher or contact point read the
  dataset's extras from `package.extras`, a jsonb column that only exists in CKAN 2.12;
  on CKAN 2.11 (where extras live in the `package_extra` table) they failed with
  `column "extras" does not exist`. Both layouts are now supported;
- the test image no longer needs `wget` (it is gone from the CKAN 2.12 images) and no
  longer depends on the host's file modes.
- merging actors would have failed to hand the surviving actor the merged
  actor's identifier once identifiers became unique; the merged actor is now
  retired first;
- `MANIFEST.in` now packages the translation catalogues and the example schema.

### Known limitations

- the dataset lists on publisher and contact point pages only include private datasets
  that the visitor may see as a sysadmin or as a member of the dataset's organization.
  Users who can see a private dataset only as a CKAN *dataset collaborator*
  (`ckan.auth.allow_dataset_collaborators`, off by default) do not see it in these lists;
  nothing is revealed to anyone who should not see it.

## [0.1.0] - 2026-09-18

Published as source only (the initial standalone snapshot); no release or tag was created.

### Added

- reusable actor and contact point registries;
- sysadmin management pages and inline creation from Scheming forms;
- publisher and contact point selectors with record previews;
- per-user latest-publisher and recent-contact-point convenience choices;
- stable dataset references resolved at display and export time;
- optional European DCAT-AP 3 profile extension with VCARD telephone output;
- Alembic migrations for all extension-owned tables;
- documentation for installation, integration, security and contribution;
- English source strings throughout templates, Python and JavaScript, with a
  compiled Swedish translation catalog using CKAN's own gettext-based
  translation mechanism (`ITranslation`).

### Known limitations

- automated verification covers CKAN 2.11.1 and later 2.11 patches and CKAN 2.12 (see
  `docs/INSTALLATION.md`; this line said "2.11.6 only" before CI was extended);
- browser and multi-version compatibility tests and a formal security review
  remain work for a later release. A full registry Action API was
  deliberately deprioritized rather than deferred -- see
  `docs/BACKLOG.md` and `CONTRIBUTING.md`.

[Unreleased]: https://github.com/bjornhagstrom/ckanext-actor-registry/compare/v0.10.0...HEAD
[0.10.0]: https://github.com/bjornhagstrom/ckanext-actor-registry/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/bjornhagstrom/ckanext-actor-registry/compare/v0.8.1...v0.9.0
[0.8.1]: https://github.com/bjornhagstrom/ckanext-actor-registry/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/bjornhagstrom/ckanext-actor-registry/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/bjornhagstrom/ckanext-actor-registry/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/bjornhagstrom/ckanext-actor-registry/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/bjornhagstrom/ckanext-actor-registry/compare/v0.4.1...v0.5.0
[0.4.1]: https://github.com/bjornhagstrom/ckanext-actor-registry/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/bjornhagstrom/ckanext-actor-registry/compare/v0.3.1...v0.4.0
[0.3.1]: https://github.com/bjornhagstrom/ckanext-actor-registry/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/bjornhagstrom/ckanext-actor-registry/compare/v0.2.3...v0.3.0
[0.2.3]: https://github.com/bjornhagstrom/ckanext-actor-registry/releases/tag/v0.2.3
[0.2.2]: https://github.com/bjornhagstrom/ckanext-actor-registry/releases/tag/v0.2.2
[0.2.1]: https://github.com/bjornhagstrom/ckanext-actor-registry/releases/tag/v0.2.1
[0.2.0]: https://github.com/bjornhagstrom/ckanext-actor-registry/releases/tag/v0.2.0
[0.1.0]: https://github.com/bjornhagstrom/ckanext-actor-registry/tree/df14240
