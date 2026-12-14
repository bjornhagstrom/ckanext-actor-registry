"""The extension's own pages check CKAN's CSRF token themselves, the same on CKAN 2.10, 2.11 and 2.12."""
import pytest
from werkzeug.datastructures import ImmutableMultiDict

import ckan.plugins.toolkit as toolkit

pytestmark = [
    pytest.mark.ckan_config("ckan.plugins", "actor_registry"),
    pytest.mark.ckan_config("WTF_CSRF_ENABLED", "true"),
    pytest.mark.usefixtures("with_plugins"),
]


def test_the_pages_check_the_csrf_token_themselves(app):
    """The blueprint checks the CSRF token itself, for a form sent with the browser's cookie; not for a GET, nor for a
    request signed in with an API token, as in CKAN."""
    from flask import g
    from flask_wtf.csrf import CSRFError, generate_csrf

    from ckanext.actor_registry.views import _form_token_checked

    flask_app = app.flask_app
    assert _form_token_checked in flask_app.before_request_funcs.get("actor_registry", [])   # registered for every page
    with flask_app.test_request_context("/actors/new", method="POST"):
        with pytest.raises(CSRFError):
            _form_token_checked()
        g.login_via_auth_header = True
        assert _form_token_checked() is None
    with flask_app.test_request_context("/actors/new", method="GET"):
        assert _form_token_checked() is None
    if toolkit.check_ckan_version(max_version="2.10.99"):
        pytest.skip("CKAN 2.10 keeps the session in Beaker, which a bare request context does not have")
    with flask_app.test_request_context("/actors/new", method="POST") as context:
        token = generate_csrf()   # the token of this session, sent as the forms send it
        context.request.form = ImmutableMultiDict({flask_app.config.get("WTF_CSRF_FIELD_NAME", "csrf_token"): token})
        assert _form_token_checked() is None


def test_a_site_that_turned_the_check_off_is_not_checked(app, monkeypatch):
    from ckanext.actor_registry.views import _form_token_checked

    monkeypatch.setitem(app.flask_app.config, "WTF_CSRF_ENABLED", False)
    with app.flask_app.test_request_context("/actors/new", method="POST"):
        assert _form_token_checked() is None
