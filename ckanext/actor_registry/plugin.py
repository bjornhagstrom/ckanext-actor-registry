import os

import ckan.plugins as plugins
import ckan.plugins.toolkit as toolkit
from ckan import model as ckan_model

from ckanext.actor_registry import actions, auth, cli, contact_fields, helpers, model, validators, views


@toolkit.blanket.config_declarations
class ActorRegistryPlugin(plugins.SingletonPlugin):
    plugins.implements(plugins.IConfigurer)
    plugins.implements(plugins.IBlueprint)
    plugins.implements(plugins.ITemplateHelpers)
    plugins.implements(plugins.IPackageController, inherit=True)
    plugins.implements(plugins.IActions)
    plugins.implements(plugins.IAuthFunctions)
    plugins.implements(plugins.ITranslation)
    plugins.implements(plugins.IValidators)
    plugins.implements(plugins.IClick)

    def update_config(self, config):
        # A mistake in the migration's contact fields stops CKAN at start, with the message, rather than at the first
        # visit to the migration page.
        contact_fields.parse(config.get(contact_fields.OPTION, ""))
        toolkit.add_template_directory(config, "templates")
        toolkit.add_resource("assets", "actor_registry")

    # IConfigurer: "Close the migration" switches CKAN's own contact fields off
    # at runtime (config_option_update), with no restart.
    def update_config_schema(self, schema):
        schema[helpers.LEGACY_CONTACT_FIELDS_OPTION] = [
            toolkit.get_validator("ignore_missing"), toolkit.get_validator("boolean_validator")]
        return schema

    # ITranslation. English is the source language of every user-facing string
    # (wrapped in _()); the catalogues are compiled from the .po files in i18n/.
    # Every language with a compiled catalogue there is offered, so adding a
    # language needs only its .po/.mo files. See docs/TRANSLATIONS.md.
    def i18n_directory(self):
        return os.path.join(os.path.dirname(__file__), "i18n")

    def i18n_locales(self):
        directory = self.i18n_directory()
        return sorted(
            locale for locale in os.listdir(directory)
            if os.path.isfile(os.path.join(
                directory, locale, "LC_MESSAGES", self.i18n_domain() + ".mo"))
        )

    def i18n_domain(self):
        return "ckanext-actor-registry"

    def get_commands(self):
        return cli.get_commands()

    def get_blueprint(self):
        return views.blueprint

    def get_helpers(self):
        return {
            "contactpoints_choices": helpers.contactpoints_choices,
            "contactpoints_resolve": helpers.contactpoints_resolve,
            "contactpoints_unavailable": helpers.contactpoints_unavailable,
            "contactpoints_tel_uri": helpers.contactpoints_tel_uri,
            "contactpoints_grouped_choices": helpers.contactpoints_grouped_choices,
            "actors_choices": helpers.actors_choices,
            "actors_resolve": helpers.actors_resolve,
            "actor_unavailable": helpers.actor_unavailable,
            "active_actors_choices": helpers.active_actors_choices,
            "actor_display": helpers.actor_display,
            "contactpoints_display": helpers.contactpoints_display,
            "preferred_publisher_actor_id": helpers.preferred_publisher_actor_id,
            "actor_registry_can_migrate": helpers.can_migrate,
            "actor_registry_cleanup_count": helpers.cleanup_count,
            "actor_registry_migration_remaining_count": helpers.migration_remaining_count,
            "actor_registry_todo_count": helpers.todo_count,
            "actor_registry_contact_point_label": helpers.contact_point_label,
            "actor_registry_nav_item": helpers.nav_item,
            "actor_registry_admin_tab": helpers.admin_tab_enabled,
            "actor_registry_legacy_contact_fields_in_use": helpers.legacy_contact_fields_in_use,
            "actor_registry_legacy_editable": helpers.legacy_editable,
            "actor_registry_legacy_has_value": helpers.legacy_has_value,
            "actor_registry_legacy_shown_on_page": helpers.legacy_shown_on_page,
            "actor_registry_has_contact_points": helpers.has_contact_points,
            "actor_registry_is_sysadmin": helpers.is_sysadmin,
            "actor_registry_legacy_notice_once": helpers.legacy_notice_once,
            "actor_registry_translation_languages": helpers.translation_languages,
            "actor_registry_default_language": helpers.default_language,
        }

    def get_validators(self):
        return {
            "actor_registry_actor_exists": validators.actor_registry_actor_exists,
            "actor_registry_contactpoints_exist": validators.actor_registry_contactpoints_exist,
        }

    def get_actions(self):
        return {
            "actor_registry_actor_merge": actions.actor_registry_actor_merge,
            "actor_registry_actor_delete": actions.actor_registry_actor_delete,
            "actor_registry_contactpoint_delete": actions.actor_registry_contactpoint_delete,
        }

    def get_auth_functions(self):
        return {
            "actor_registry_actor_merge": auth.actor_registry_actor_merge,
            "actor_registry_actor_delete": auth.actor_registry_actor_delete,
            "actor_registry_contactpoint_delete": auth.actor_registry_contactpoint_delete,
        }

    def _remember_user_choices(self, context, pkg_dict):
        actor_id = pkg_dict.get("publisher_actor_id")
        user = context.get("auth_user_obj")
        if user is None and context.get("user"):
            user = ckan_model.User.get(context["user"])
        user_id = getattr(user, "id", None)
        model.remember_publisher(user_id, actor_id)
        model.remember_contact_points(user_id, pkg_dict.get("contact_point_ids"))

    def after_dataset_create(self, context, pkg_dict):
        self._remember_user_choices(context, pkg_dict)

    def after_dataset_update(self, context, pkg_dict):
        self._remember_user_choices(context, pkg_dict)

    # NOTE: this used to also inject "contact"/"publisher" vcard/foaf-shaped
    # dicts into pkg_dict here, for ckanext-dcat's RDF profile to consume.
    # That was wrong: after_dataset_show runs on *every* package_show call,
    # and CKAN's own dataset views reuse that same pkg_dict as the base data
    # for later actions -- most notably the multi-step "add resource" wizard
    # for a dataset still in draft state, which re-validates the *whole*
    # package (existing pkg_dict + the new resource) against the active
    # scheming schema. Since "contact"/"publisher" aren't declared fields in
    # the scheming schema (we use contact_point_ids/publisher_actor_id instead),
    # every dataset that actually has a contact point or publisher assigned
    # would fail to save a new resource with a spurious
    # "__junk: ... was not expected" validation error.
    # The RDF-shaped dicts are only ever needed at RDF-serialization time, so
    # they're now computed locally in profiles.py's graph_from_dataset
    # instead of being written back into the shared pkg_dict here.
