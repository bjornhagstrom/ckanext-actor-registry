(function () {
  'use strict';

  function start() {
    document.querySelectorAll('[data-actors-widget]').forEach(function (root) {
      if (root.dataset.ready === 'true') return;
      root.dataset.ready = 'true';
      var i18n = {
        edit: root.dataset.i18nEdit || 'Edit',
        kindLabel: root.dataset.i18nKindLabel || 'Kind',
        kindPerson: root.dataset.i18nKindPerson || 'Person',
        kindOrganization: root.dataset.i18nKindOrganization || 'Organization',
        identifierLabel: root.dataset.i18nIdentifierLabel || 'Identifier',
        descriptionLabel: root.dataset.i18nDescriptionLabel || 'Description',
        urlLabel: root.dataset.i18nUrlLabel || 'URL',
        createTitle: root.dataset.i18nCreateTitle || 'New publisher',
        editTitle: root.dataset.i18nEditTitle || 'Edit publisher',
        saveCreate: root.dataset.i18nSaveCreate || 'Save and select',
        saveEdit: root.dataset.i18nSaveEdit || 'Save changes',
        nameRequired: root.dataset.i18nNameRequired || 'Name is required.',
        sessionExpired: root.dataset.i18nSessionExpired || 'Your session has expired. Open a new tab, log in again and try again.',
        unexpectedResponse: root.dataset.i18nUnexpectedResponse || 'The server responded unexpectedly. Reload the page and try again.',
        saveFailed: root.dataset.i18nSaveFailed || 'The publisher could not be saved.'
      };
      var select = root.querySelector('select[name="publisher_actor_id"]');
      var preview = root.querySelector('[data-actors-preview]');
      var panel = root.querySelector('[data-actors-panel]');
      var panelTitle = root.querySelector('[data-actors-panel-title]');
      var toggle = root.querySelector('[data-actors-toggle]');
      var cancel = root.querySelector('[data-actors-cancel]');
      var save = root.querySelector('[data-actors-save]');
      var form = root.querySelector('[data-actors-form]');
      var error = root.querySelector('[data-actors-error]');
      var editNote = root.querySelector('[data-actors-edit-note]');
      // "Preselected from the publisher you used last": true only while that publisher is still the choice.
      var preselectedHelp = root.querySelector('[data-publisher-preselected-help]');
      var preselected = root.dataset.preselectedValue || '';
      if (!select || !preview) return;

      function render() {
        preview.replaceChildren();
        var option = select.options[select.selectedIndex];
        if (preselectedHelp && (option ? option.value : '') !== preselected) preselectedHelp.hidden = true;
        if (!option || !option.value) return;
        var card = document.createElement('div');
        card.className = 'alert alert-light border mb-2';
        var headingRow = document.createElement('div');
        headingRow.className = 'd-flex justify-content-between align-items-start';
        var heading = document.createElement('strong');
        heading.textContent = option.textContent.trim();
        headingRow.appendChild(heading);
        if (toggle) {
          var editBtn = document.createElement('button');
          editBtn.type = 'button';
          editBtn.className = 'btn btn-link btn-sm p-0 ml-2';
          editBtn.textContent = i18n.edit;
          editBtn.addEventListener('click', function () { openForEdit(option); });
          headingRow.appendChild(editBtn);
        }
        card.appendChild(headingRow);
        [[i18n.kindLabel, option.dataset.kind === 'person' ? i18n.kindPerson : i18n.kindOrganization],
         [i18n.identifierLabel, option.dataset.identifier],
         [i18n.descriptionLabel, option.dataset.description]].forEach(function (pair) {
          if (pair[1]) {
            var line = document.createElement('div');
            line.textContent = pair[0] + ': ' + pair[1];
            card.appendChild(line);
          }
        });
        if (option.dataset.url) {
          var line = document.createElement('div'), link = document.createElement('a');
          line.textContent = i18n.urlLabel + ': ';
          // Stored values are not trusted to be http(s): only those become links.
          if (/^https?:\/\//i.test(option.dataset.url)) {
            link.href = option.dataset.url;
            link.textContent = option.dataset.url;
            line.appendChild(link);
          } else {
            line.appendChild(document.createTextNode(option.dataset.url));
          }
          card.appendChild(line);
        }
        preview.appendChild(card);
      }

      select.addEventListener('change', render);
      if (window.jQuery) {
        window.jQuery(select).on('change.actorRegistryPreview select2:select.actorRegistryPreview select2:unselect.actorRegistryPreview', render);
      }
      select.addEventListener('input', render);
      render();
      if (!toggle || !panel || !form || !save) return;

      // The name in other languages (0.7.0): the option carries them as JSON, the panel's inputs as data-translation.
      function fillTranslations(option) {
        var names = {};
        try { names = JSON.parse((option && option.dataset.translations) || '{}') || {}; } catch (ignored) { names = {}; }
        form.querySelectorAll('[data-translation]').forEach(function (input) {
          var entry = names[input.dataset.translation];
          input.value = (entry && entry.name) || '';
          input.dataset.loaded = input.value;
        });
      }
      // Only the names the editor changed: a name changed meanwhile on another page, or one the panel could not
      // show, stays as it is.
      function appendTranslations(payload) {
        var changed = Array.prototype.filter.call(form.querySelectorAll('[data-translation]'), function (input) {
          return input.value !== (input.dataset.loaded || '');
        });
        if (!changed.length) return;
        payload.append('translations_form', '1');
        changed.forEach(function (input) { payload.append('translation_name-' + input.dataset.translation, input.value); });
      }

      function resetToCreateMode() {
        delete panel.dataset.editingId;
        if (panelTitle) panelTitle.textContent = i18n.createTitle;
        // "Editing here updates the publisher everywhere it is used" is about editing, not about a new one.
        if (editNote) editNote.hidden = true;
        save.textContent = i18n.saveCreate;
        // A select goes back to its first choice (Organization; No link): a blank value would leave it empty,
        // and the save would then fail on a field that does not look required (browser test 2026-11-25).
        form.querySelectorAll('[data-field]').forEach(function (field) {
          if (field.tagName === 'SELECT') field.selectedIndex = 0; else field.value = '';
        });
        fillTranslations(null);
      }

      function openForEdit(option) {
        error.hidden = true;
        panel.dataset.editingId = option.value;
        if (panelTitle) panelTitle.textContent = i18n.editTitle;
        if (editNote) editNote.hidden = false;
        save.textContent = i18n.saveEdit;
        // The default name, not the text shown: that is the name in the page's language, and saving it would
        // replace the default name with a translation (0.7.0).
        form.querySelector('[data-field="name"]').value = option.dataset.name !== undefined && option.dataset.name !== ''
          ? option.dataset.name : option.textContent.trim();
        fillTranslations(option);
        form.querySelector('[data-field="actor_kind"]').value = option.dataset.kind || 'organization';
        form.querySelector('[data-field="identifier"]').value = option.dataset.identifier || '';
        form.querySelector('[data-field="identifier_scheme"]').value = option.dataset.identifierScheme || '';
        form.querySelector('[data-field="url"]').value = option.dataset.url || '';
        panel.hidden = false;
        toggle.hidden = true;
        form.querySelector('[data-field="name"]').focus();
      }

      // Note: the quick-create panel's own fields use data-field (not name)
      // so they are never picked up by the browser when the *outer* CKAN
      // dataset form is submitted natively. Using name="name"/"identifier"/
      // "url" here previously collided with the dataset form's own fields
      // that share those exact names, corrupting the dataset form submission
      // (the server received a list instead of a single value).
      toggle.addEventListener('click', function () {
        resetToCreateMode();
        panel.hidden = false;
        toggle.hidden = true;
        form.querySelector('[data-field="name"]').focus();
      });
      cancel.addEventListener('click', function () {
        resetToCreateMode();
        panel.hidden = true;
        toggle.hidden = false;
        error.hidden = true;
      });
      save.addEventListener('click', function () {
        var name = form.querySelector('[data-field="name"]');
        error.hidden = true;
        if (!name.value.trim()) {
          error.textContent = i18n.nameRequired;
          error.hidden = false;
          name.focus();
          return;
        }
        save.disabled = true;
        var payload = new FormData();
        form.querySelectorAll('[data-field]').forEach(function (field) { payload.append(field.dataset.field, field.value); });
        appendTranslations(payload);
        // The token field's name is the site's (WTF_CSRF_FIELD_NAME), as CKAN's own modules read it.
        var csrfMeta = document.querySelector('meta[name="csrf_field_name"]');
        var csrfField = (csrfMeta && csrfMeta.getAttribute('content')) || '_csrf_token';
        var csrf = form.querySelector('input[name="' + csrfField + '"]');
        if (csrf) payload.append(csrfField, csrf.value);
        var editingId = panel.dataset.editingId || '';
        var endpoint = editingId
          ? root.dataset.editEndpointTemplate.replace('__ID__', encodeURIComponent(editingId))
          : root.dataset.endpoint;
        fetch(endpoint, {
          method: 'POST',
          credentials: 'include',
          headers: {'Accept': 'application/json', 'X-Requested-With': 'XMLHttpRequest'},
          body: payload
        }).then(function (response) {
          return response.text().then(function (raw) {
            if (response.redirected || response.url.indexOf('/user/login') !== -1) throw new Error(i18n.sessionExpired);
            var body;
            try { body = JSON.parse(raw); }
            catch (parseError) { throw new Error(i18n.unexpectedResponse); }
            if (!response.ok || !body.success) throw new Error(body.error || i18n.saveFailed);
            return body.actor;
          });
        }).then(function (actor) {
          if (editingId) {
            var existing = select.querySelector('option[value="' + CSS.escape(editingId) + '"]');
            if (existing) {
              existing.textContent = actor.display_name || actor.name;
              existing.dataset.name = actor.name || '';
              existing.dataset.translations = JSON.stringify(actor.translations || {});
              existing.dataset.kind = actor.kind || '';
              existing.dataset.identifier = actor.identifier || '';
              existing.dataset.identifierScheme = actor.identifier_scheme || '';
              existing.dataset.url = actor.url || '';
              existing.dataset.description = actor.display_description || actor.description || '';
            }
          } else {
            var option = new Option(actor.display_name || actor.name, actor.id, true, true);
            option.dataset.name = actor.name || '';
            option.dataset.translations = JSON.stringify(actor.translations || {});
            option.dataset.kind = actor.kind || '';
            option.dataset.identifier = actor.identifier || '';
            option.dataset.identifierScheme = actor.identifier_scheme || '';
            option.dataset.url = actor.url || '';
            option.dataset.description = actor.display_description || actor.description || '';
            select.appendChild(option);
          }
          // The other lists of publishers on the page (the contact point panel's "Belongs to organization",
          // quick-create.js) take the new or renamed publisher at once, without a reload.
          if (typeof CustomEvent === 'function') {
            document.dispatchEvent(new CustomEvent('actor-registry:publisher-saved', {detail: {
              id: actor.id || editingId, name: actor.display_name || actor.name || '', created: !editingId
            }}));
          }
          if (window.jQuery) window.jQuery(select).trigger('change');
          else select.dispatchEvent(new Event('change', {bubbles: true}));
          resetToCreateMode();
          panel.hidden = true;
          toggle.hidden = false;
        }).catch(function (problem) {
          // fetch fails with a TypeError when the server cannot be reached ("Failed to fetch", in English): say it
          // in the page's language instead.
          error.textContent = problem instanceof TypeError ? i18n.saveFailed : problem.message;
          error.hidden = false;
        }).finally(function () { save.disabled = false; });
      });
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
}());
