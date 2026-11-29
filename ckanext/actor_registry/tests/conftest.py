import pytest


@pytest.fixture
def actor_registry_db(clean_db, migrate_db_for):
    """Create the extension tables in CKAN's isolated test database."""
    migrate_db_for("actor_registry")


@pytest.fixture(scope="session", autouse=True)
def _migration_open_at_the_start():
    """CKAN applies the options saved in the database when the test app starts, before clean_db: a run that ended with
    the migration closed (a row in system_info) would start the next one closed, and tests that expect it open fail
    depending on what ran before. Remove that row and apply the configuration again, once."""
    try:
        from ckan import model
        from ckan.lib import app_globals

        from ckanext.actor_registry.helpers import LEGACY_CONTACT_FIELDS_OPTION

        if model.get_system_info(LEGACY_CONTACT_FIELDS_OPTION) is not None:
            model.delete_system_info(LEGACY_CONTACT_FIELDS_OPTION)
        app_globals._CONFIG_CACHE.pop(LEGACY_CONTACT_FIELDS_OPTION, None)
        app_globals.reset()
    except Exception:
        pass   # no database yet: then nothing is left over either
    yield


@pytest.fixture
def restore_option():
    """Reset the setting that closes the migration around a test:
    config_option_update changes the running config, and CKAN keeps the
    first value it saw in a process-wide cache."""
    from ckan.common import config
    from ckan.lib import app_globals

    from ckanext.actor_registry.helpers import LEGACY_CONTACT_FIELDS_OPTION

    def reset():
        app_globals._CONFIG_CACHE.pop(LEGACY_CONTACT_FIELDS_OPTION, None)
        try:
            config.pop(LEGACY_CONTACT_FIELDS_OPTION, None)
        except KeyError:
            # CKAN's config also deletes the key from Flask's config, where an option applied from the database at start
            # may not be: then it is gone from CKAN's own store already.
            pass

    reset()
    yield
    reset()
