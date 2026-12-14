# Test strategy

The registry stores shared metadata that is rendered in CKAN and serialized as
RDF. Tests therefore need to cover more than the HTML forms.

## Automated suite

| Area | Assertions |
| --- | --- |
| RDF contact points | `dcat:contactPoint`, `vcard:Kind`, name, email, URL and telephone triples use the configured stable contact URI. |
| RDF publishers | `dct:publisher` resolves to a separate `foaf:Agent` with name, identifier and homepage. |
| RDF reuse | Two datasets referring to the same contact produce the same RDF contact resource, not two unrelated blank nodes. |
| URI safety | A publisher URI and a contact-point URI cannot be reused across the two registries. Editing a record may retain its own URI. |
| Web security | Management routes reject anonymous and ordinary users, POST requests require CSRF tokens, and URI collisions return HTTP 409. |
| Dataset projection | Stored registry IDs are resolved to the `contact` and `publisher` structures expected by ckanext-dcat. Missing references do not crash dataset display. |
| Preferences | The latest publisher and three most recent active contacts are returned in the intended order. |
| Lists | Inactive records are hidden from choices and ordinary choices are alphabetical. |
| Telephone links | Human-readable values are converted conservatively to `tel:` URIs for HTML and RDF. |
| Complete DCAT export | A dataset created through CKAN's Action API is exported through `dcat_dataset_show`; Turtle, RDF/XML and JSON-LD are parsed back and checked for the same actor and contact resources. |
| Database migration | The suite downgrades to the unpublished contact-point prototype, inserts a legacy record, upgrades to the actor registry and verifies that the record and all new tables survive; rerunning the current upgrade is harmless; migration 009 drops the page language only from the URIs the registry made. |
| Input validation | Every field has a length limit that matches its database column (too long is a message, not an error page); emails are checked with CKAN's own validator, web addresses and URIs must be absolute; a value unchanged from what is stored is not re-validated, so older records stay editable; the merge action applies the same rules and changes nothing when they fail. |
| Unique identifiers | An identifier and its scheme must be given together and are unique among active publishers, in the forms, the inline dialogs and the database; retired publishers do not count. |
| Dataset display | The dataset page shows a publisher and contact points by name and details, never by ID; a merged publisher shows as its survivor; inactive or missing records are left out; a stored `javascript:` or other non-http(s) address is never rendered as a link. |
| Dataset lists | Publisher and contact point pages, their "Show all" pages, the delete confirmations and the *To do* page read datasets from the database (not the search index), paginate, sort A-Z and never show a private dataset to someone who may not see it. |
| To do | The *Show datasets that lack* choices (either, both, publisher, contact point) list the right datasets, and pagination keeps the choice; the search and the tag and organisation filters narrow the list and ride along on links and saves; rows name what is set; the tabs (Missing, Inactive or removed) and the three-entry menu; the old addresses redirect. One Save, in the bar above or below the list, sets every row's own choices and the bar's choice on the ticked rows; it sets only what a dataset lacks, only on datasets the user may edit, never overwrite (also under a race: the row is locked), and the menu shows how many wait. The list, its heading and its filters hold only the datasets the user may edit by CKAN's own rule (a sysadmin all; also an unowned dataset an editor may edit while unowned datasets are allowed, and a collaborator-editor's dataset while collaborators are on, but never a private dataset left without an organisation, which only a sysadmin sees); the clean-up page and the migration hold the same datasets, and a skip, or its undo, is written only where the user may edit (a refused one is said). A dataset that deleting its organisation leaves without one cannot be saved until the search index is rebuilt (`ckan search-index rebuild`), since CKAN reads the old organisation from the index; the tests give it a new modification time instead, so CKAN reads the database, so they agree with that number; on a narrow screen each row is a block whose cells name their column. |
| Translations | English, `sv` and `sv_SE` render help texts and messages; the `sv` and `sv_SE` catalogues stay identical; extraction finds every template string. |
| Names in several languages | A record's translations are saved from its form (a language no longer offered is shown and can be emptied, a description needs a name), saved from the dataset form's quick panels only when changed (a name the panel did not show is kept) and removed with the record; `pt-BR` and `pt_BR` are one language and a translation in the default language is not kept; pages, lists and pickers show the visitor's language or the default name; a variant of the default language gets no row of its own and a variant falls back to its language; the export has every name with its language tag and a record without translations is exported as before; a merge keeps the survivor's languages and adds the others, refuses translations in the wrong shape, and the merge page offers a choice per language; the dataset form's options carry the default name for the quick edit; migration 010 can be removed and added again. |
| CKAN 2.10, 2.11 and 2.12 | Queries that read a dataset's extras work with both storage layouts (`package_extra` on 2.10 and 2.11, `package.extras` on 2.12). |
| Example schema | The shipped example schema loads and works. |
| Schema copy | `ckan actor-registry schema` puts the registry field where ckanext-dcat's free-text contact point was in `dcat_ap_full` and keeps that one as a legacy field; in CKAN the form shows an old field only while the migration is open, the registry field is empty and the old field holds something (with a request to move it; page and export show the old value until a contact point or publisher is chosen), hides it once one is chosen or the migration is closed (a sysadmin reads it under a fold), and a form save keeps the old value in every case. The same for ckanext-dcat's free-text publisher, with the registry's publisher put before it. |
| Migration from dcat | ckanext-dcat's free-text contact point is read before Maintainer and Author, grouped and linked like them; datasets linked before without a stored dcat contact point keep their fingerprint. |
| Contact fields of your own | `ckanext.actor_registry.migrate.contact_fields` is read as sets in order, a mistake in it is named and stops CKAN at start, and an empty setting reads nothing; its fields are read after ckanext-dcat's contact and before Maintainer, the first set with a name or an email wins, and the fingerprint is unchanged without values; the most common valid phone wins and an address the URL parser refuses is left out. |
| Free-text contact points in the export | The profile builds every free-text contact point from what the dataset page shows: registry contact points replace them, the old fields are exported while the migration is open and never once it is closed, the same contact is exported once with every detail, a contact with only a URI is kept, a hidden `dcat_` extra never stands in for a shown field, and without a schema a field is read as ckanext-dcat reads it. |
| Page equals export | Active, inactive, merged and missing registry records, and old fields the schema does not show, are on the dataset page and in the export alike, or on neither. |
| Closing the migration | Closing needs a confirmation that says how much work is left and how much was skipped, only sysadmins may close or reopen it, and once closed the old fields are hidden in the form and on the page, kept in the database and not exported. |
| Merging and cleanup | Merging two publishers moves their contact points, keeps the chosen fields, retires the source, repoints remembered choices and is for sysadmins only; the survey lists inactive and missing records in use, editors see only their own datasets, and replacing or removing a reference changes only those datasets. |
| Navigation | Visitors see no registry navigation, editors the submenu, sysadmins the Administration tab (which can be turned off); To do and the migration tab show how many wait. |
| JavaScript | The quick-create and quick-edit dialogs (and the two together: a new or renamed publisher is offered at once, in A-Z order, in the contact point panel, the note on a preselected publisher goes when another is chosen, the note about editing everywhere shows only when editing), the links and Save bar on To do, the migration's selection, the merge page's values following the publisher kept, the table of contents and the translated texts, through CKAN's jQuery/Select2 event path (`tests/js`, run with Node). |

The supported, reproducible test run builds an isolated CKAN environment with
PostgreSQL, Solr and Redis. It also downloads the official DCAT-AP 3.0.1 SHACL
shapes into the disposable test image. The CKAN release line, and the
ckanext-scheming and ckanext-dcat versions, are build arguments; the defaults are
CKAN 2.12 with ckanext-scheming 3.1.0 and ckanext-dcat 2.4.4:

```console
# CKAN 2.12 (the default)
docker compose -f docker-compose.test.yml up \
  --build --abort-on-container-exit --exit-code-from tests
docker compose -f docker-compose.test.yml down -v

# CKAN 2.11 (the newest patch), or a specific release such as the oldest supported, 2.11.1.
# The Solr image only has a tag per release line, so a specific patch needs SOLR_VERSION too.
CKAN_VERSION=2.11.1 SOLR_VERSION=2.11 docker compose -p ar-tests-2111 -f docker-compose.test.yml up \
  --build --abort-on-container-exit --exit-code-from tests
CKAN_VERSION=2.11.1 SOLR_VERSION=2.11 docker compose -p ar-tests-2111 -f docker-compose.test.yml down -v

# CKAN 2.10 (the newest patch)
CKAN_VERSION=2.10 SOLR_VERSION=2.10 docker compose -p ar-tests-210 -f docker-compose.test.yml up \
  --build --abort-on-container-exit --exit-code-from tests
CKAN_VERSION=2.10 SOLR_VERSION=2.10 docker compose -p ar-tests-210 -f docker-compose.test.yml down -v

# CKAN 2.12 against ckanext-scheming's unreleased master
SCHEMING_SPEC="ckanext-scheming @ https://codeload.github.com/ckan/ckanext-scheming/tar.gz/refs/heads/master" \
  docker compose -p ar-tests-master -f docker-compose.test.yml up \
  --build --abort-on-container-exit --exit-code-from tests
```

Each run must exit with status 0 and report all tests as passed. The `down -v`
command removes the disposable containers, network and database volume. Give
runs of different CKAN versions different project names (`-p`) so they do not
share containers. No production configuration or data is mounted into this
environment. GitHub Actions runs the same combinations plus the oldest supported
CKAN (`.github/workflows/test.yml`); the scheming-master one is allowed to fail.

The contact-point and publisher previews also have dependency-free JavaScript
regression tests for CKAN's jQuery/Select2 event path:

```console
node --test ckanext/actor_registry/tests/js/*.test.js
```

For contributors who already have a CKAN development environment, the same
suite can be run against an isolated PostgreSQL test database with:

```console
pip install -r dev-requirements.txt
pytest --ckan-ini=test.ini ckanext/actor_registry/tests
```

To validate the generated graph with another local copy of the official
DCAT-AP 3 SHACL file:

```console
DCAT_AP_3_SHACL_PATH=/path/to/dcat-ap-SHACL.ttl \
  pytest --ckan-ini=test.ini \
  ckanext/actor_registry/tests/test_rdf_endpoint.py
```

The test is skipped when the shapes path is not supplied. Keeping the official
shapes outside this MIT-licensed repository avoids silently vendoring a moving
third-party specification artifact.

National profiles based on DCAT-AP often have their own validators. Validate
the deployed catalog export with the one for the profile you target before
claiming conformance with it. For example, the Swedish DCAT-AP-SE is maintained
through DIGG's RDForms specification and validated with the toolkit at
`https://sandbox.admin.dataportal.se/toolkit`. This complements, rather than
replaces, the automated DCAT-AP 3 SHACL test.

Fast tests that do not alter the database can be selected with:

```console
pytest --ckan-ini=test.ini -m "not integration" ckanext/actor_registry/tests
```

Never point CKAN tests at a production or development database containing data.

## Next automated tests before a stable release

1. Browser tests: previews update after selection, inline creation selects the
   new item, email/telephone links are correct, keyboard operation and focus
   management work, and recent groups do not duplicate alphabetical choices.
2. RDF import/reconciliation tests if import is implemented: match stable URIs,
   never silently create duplicates, and require review for ambiguous matches.
3. A wider compatibility matrix in CI (Python versions, more Scheming and
   ckanext-dcat versions); the newest CKAN 2.10, 2.11.1, the newest 2.11 patch and 2.12 are covered.

## Manual release checks

- Create and edit publishers and contact points with Swedish characters.
- Select one publisher and several contacts while creating a dataset.
- Confirm recent choices are private to each CKAN user.
- Deactivate a selected registry record and verify existing dataset pages still
  resolve it while new forms do not offer it.
- Export the same dataset from the live DCAT endpoint and validate it with the
  DCAT-AP 3 SHACL shapes and the validator of any national profile you target.
- Verify that publisher and contact URIs remain distinct even when the contact
  belongs to that publisher.
- Run `examples/ckan-2.12` and its `smoke_check.py` from a clean state on the oldest
  and the newest supported CKAN releases.
