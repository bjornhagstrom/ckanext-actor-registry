(function () {
  'use strict';

  function start() {
    document.querySelectorAll('[data-contactpoints-widget]').forEach(function (root) {
      if (root.dataset.ready === 'true') return;
      root.dataset.ready = 'true';

      var i18n = {
        edit: root.dataset.i18nEdit || 'Edit',
        emailLabel: root.dataset.i18nEmailLabel || 'Email',
        phoneLabel: root.dataset.i18nPhoneLabel || 'Phone',
        urlLabel: root.dataset.i18nUrlLabel || 'URL',
        selectHint: root.dataset.i18nSelectHint || 'Select a contact point to see its details here.',
        createTitle: root.dataset.i18nCreateTitle || 'New contact point',
        editTitle: root.dataset.i18nEditTitle || 'Edit contact point',
        saveCreate: root.dataset.i18nSaveCreate || 'Save and select',
        saveEdit: root.dataset.i18nSaveEdit || 'Save changes',
        nameRequired: root.dataset.i18nNameRequired || 'Name or role is required.',
        sessionExpired: root.dataset.i18nSessionExpired || 'Your session has expired. Open a new tab, log in again and try again.',
        unexpectedResponse: root.dataset.i18nUnexpectedResponse || 'The server responded unexpectedly. Reload the page and try again.',
        saveFailed: root.dataset.i18nSaveFailed || 'The contact point could not be saved.'
      };

      var select = root.querySelector('select[name="contact_point_ids"]');
      var preview = root.querySelector('[data-contactpoints-preview]');
      var panel = root.querySelector('[data-contactpoints-panel]');
      var panelTitle = root.querySelector('[data-contactpoints-panel-title]');
      var toggle = root.querySelector('[data-contactpoints-toggle]');
      var cancel = root.querySelector('[data-contactpoints-cancel]');
      var save = root.querySelector('[data-contactpoints-save]');
      var form = root.querySelector('[data-contactpoints-form]');
      var error = root.querySelector('[data-contactpoints-error]');
      var editNote = root.querySelector('[data-contactpoints-edit-note]');
      if (!select || !preview) return;

      function row(label, value, href) {
        if (!value) return '';
        var safe = document.createElement('div');
        var strong = document.createElement('strong');
        strong.textContent = label + ': ';
        safe.appendChild(strong);
        // Only web, mail and phone links are made clickable; a stored value with any
        // other scheme (e.g. javascript:) is shown as plain text.
        if (href && /^(https?:|mailto:|tel:)/i.test(href)) {
          var link = document.createElement('a');
          link.href = href;
          link.textContent = value;
          safe.appendChild(link);
        } else {
          safe.appendChild(document.createTextNode(value));
        }
        return safe;
      }

      function render() {
        preview.replaceChildren();
        Array.from(select.selectedOptions).forEach(function (option) {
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
          var email = option.dataset.email || '';
          var phone = option.dataset.phone || '';
          var url = option.dataset.url || '';
          [row(i18n.emailLabel, email, email ? 'mailto:' + email : ''),
           row(i18n.phoneLabel, phone, phone ? 'tel:' + phone.replace(/[^0-9+]/g, '') : ''),
           row(i18n.urlLabel, url, url)].forEach(function (item) { if (item) card.appendChild(item); });
          preview.appendChild(card);
        });
        if (!select.selectedOptions.length) {
          var hint = document.createElement('p');
          hint.className = 'help-block';
          hint.textContent = i18n.selectHint;
          preview.appendChild(hint);
        }
      }

      select.addEventListener('change', render);
      // CKAN's autocomplete widget uses jQuery/Select2 and may trigger a
      // jQuery change without dispatching a native DOM event. Listen to both
      // event systems so the preview is updated for mouse and keyboard use.
      if (window.jQuery) {
        window.jQuery(select).on(
          'change.actorRegistryPreview select2:select.actorRegistryPreview select2:unselect.actorRegistryPreview',
          render
        );
      }
      select.addEventListener('input', render);
      render();
      if (!toggle || !panel || !form || !save) return;

      // A publisher made or renamed in the publisher panel (actor-quick-create.js) is offered under "Belongs to
      // organization" at once, in its place in the A-Z order after "No link".
      document.addEventListener('actor-registry:publisher-saved', function (event) {
        var detail = event.detail || {};
        if (!detail.id || !detail.name) return;
        Array.prototype.forEach.call(root.querySelectorAll('select[data-field="actor_id"]'), function (choice) {
          // A renamed one moves to its new place, and stays chosen if it was.
          var chosen = choice.value === detail.id;
          var option = Array.prototype.filter.call(choice.options, function (item) { return item.value === detail.id; })[0];
          if (option) choice.removeChild(option);
          else { option = document.createElement('option'); option.value = detail.id; }
          option.textContent = detail.name;
          var after = Array.prototype.filter.call(choice.options, function (item) {
            return item.value && item.textContent.trim().localeCompare(detail.name, undefined, {sensitivity: 'base'}) > 0;
          })[0];
          choice.insertBefore(option, after || null);
          if (chosen) choice.value = detail.id;
        });
      });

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
        // "Editing here updates the contact point everywhere it is used" is about editing, not about a new one.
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
        form.querySelector('[data-field="email"]').value = option.dataset.email || '';
        form.querySelector('[data-field="phone"]').value = option.dataset.phone || '';
        form.querySelector('[data-field="url"]').value = option.dataset.url || '';
        var actorField = form.querySelector('[data-field="actor_id"]');
        if (actorField) actorField.value = option.dataset.actorId || '';
        panel.hidden = false;
        toggle.hidden = true;
        form.querySelector('[data-field="name"]').focus();
      }

      // Note: the quick-create panel's own fields use data-field (not name)
      // so they are never picked up by the browser when the *outer* CKAN
      // dataset form is submitted natively. Using name="name"/"url" here
      // previously collided with the dataset form's own fields that share
      // those exact names, corrupting the dataset form submission (the
      // server received a list instead of a single value).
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
            if (response.redirected || response.url.indexOf('/user/login') !== -1) {
              throw new Error(i18n.sessionExpired);
            }
            var body;
            try { body = JSON.parse(raw); }
            catch (parseError) { throw new Error(i18n.unexpectedResponse); }
            if (!response.ok || !body.success) throw new Error(body.error || i18n.saveFailed);
            return body.contact_point;
          });
        }).then(function (contact) {
          if (editingId) {
            var existing = select.querySelector('option[value="' + CSS.escape(editingId) + '"]');
            if (existing) {
              existing.textContent = contact.display_name || contact.name;
              existing.dataset.name = contact.name || '';
              existing.dataset.translations = JSON.stringify(contact.translations || {});
              existing.dataset.email = contact.email || '';
              existing.dataset.phone = contact.phone || '';
              existing.dataset.url = contact.url || '';
              existing.dataset.actorId = contact.actor_id || '';
            }
          } else {
            var option = new Option(contact.display_name || contact.name, contact.id, true, true);
            option.dataset.name = contact.name || '';
            option.dataset.translations = JSON.stringify(contact.translations || {});
            option.dataset.email = contact.email || '';
            option.dataset.phone = contact.phone || '';
            option.dataset.url = contact.url || '';
            option.dataset.actorId = contact.actor_id || '';
            select.appendChild(option);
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
