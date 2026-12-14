'use strict';

// The dataset form's two quick panels together (browser test on CKAN 2.10, 2026-12-14):
// - "Preselected from the publisher you used last" goes away once another publisher is chosen or a new one is made;
// - a publisher made or renamed in the publisher panel is offered at once under the contact point panel's
//   "Belongs to organization", without a reload;
// - "Editing here updates ... everywhere it is used" shows only when editing, in both panels.

const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function element(extra) {
  const handlers = {};
  return Object.assign({
    children: [], className: '', textContent: '', value: '', hidden: false, disabled: false, dataset: {},
    appendChild(child) { this.children.push(child); },
    insertBefore(child, before) {
      const at = before ? this.children.indexOf(before) : -1;
      if (at < 0) this.children.push(child); else this.children.splice(at, 0, child);
    },
    replaceChildren() { this.children = []; },
    addEventListener(name, handler) { handlers[name] = handler; },
    dispatchEvent(event) { return handlers[event.type] && handlers[event.type](event); },
    click() { return handlers.click && handlers.click(); },
    focus() {}
  }, extra || {});
}

function option(value, text, selected) {
  return element({value: value, textContent: text, selected: !!selected, dataset: {name: text}});
}

// A select whose options are its children; the selected one is the last option marked selected.
function select(options, extra) {
  const el = element(Object.assign({tagName: 'SELECT'}, extra || {}));
  el.children = options;
  Object.defineProperty(el, 'options', {get() { return this.children; }});
  Object.defineProperty(el, 'selectedIndex', {
    get() { return this.children.findIndex(function (item) { return item.selected; }); },
    set(index) { this.children.forEach(function (item, at) { item.selected = at === index; }); }
  });
  Object.defineProperty(el, 'selectedOptions', {get() { return this.children.filter(function (item) { return item.selected; }); }});
  Object.defineProperty(el, 'value', {
    get() { const chosen = this.selectedOptions; return chosen.length ? chosen[chosen.length - 1].value : ''; },
    set(value) { this.children.forEach(function (item) { item.selected = item.value === value; }); }
  });
  // As the DOM: a removed option keeps nothing of the select, and the select falls back to its first option.
  el.removeChild = function (child) {
    this.children.splice(this.children.indexOf(child), 1);
    if (child.selected && this.children.length && !this.selectedOptions.length) this.children[0].selected = true;
    child.selected = false;
  };
  const append = el.appendChild;
  el.appendChild = function (child) {
    if (child.selected) this.children.forEach(function (item) { item.selected = false; });
    append.call(this, child);
  };
  el.querySelector = function () { return null; };
  return el;
}

function form(fields) {
  return element({
    querySelectorAll(selector) {
      if (selector === '[data-field]') return Object.values(fields);
      return [];
    },
    querySelector(selector) {
      const match = /^\[data-field="(.+)"\]$/.exec(selector);
      return match ? fields[match[1]] || null : null;
    }
  });
}

function widget(prefix, selectName, picker, fields, dataset, extraParts) {
  const parts = Object.assign({panel: element({hidden: true}), 'panel-title': element(), toggle: element(),
    cancel: element(), save: element(), form: form(fields), error: element({hidden: true}), preview: element(),
    'edit-note': element({hidden: true})}, extraParts || {});
  return {
    parts: parts, fields: fields, picker: picker,
    root: element({
      dataset: Object.assign({endpoint: '/create', editEndpointTemplate: '/edit/__ID__'}, dataset || {}),
      querySelector(selector) {
        if (selector === 'select[name="' + selectName + '"]') return picker;
        if (selector === '[data-publisher-preselected-help]') return parts['preselected-help'] || null;
        const match = new RegExp('^\\[data-' + prefix + '-(.+)\\]$').exec(selector);
        return match ? parts[match[1]] || null : null;
      },
      querySelectorAll(selector) {
        return selector === 'select[data-field="actor_id"]' && fields.actor_id ? [fields.actor_id] : [];
      }
    })
  };
}

const preselectedHelp = element();
const publishers = widget('actors', 'publisher_actor_id',
  select([option('', 'Select publisher…'), option('p-board', 'City Board', true), option('p-water', 'Water Board')]),
  {name: element({dataset: {field: 'name'}}), actor_kind: select([option('organization', 'Organization', true)], {dataset: {field: 'actor_kind'}}),
   identifier: element({dataset: {field: 'identifier'}}), identifier_scheme: element({dataset: {field: 'identifier_scheme'}}),
   url: element({dataset: {field: 'url'}})},
  {preselectedValue: 'p-board'}, {'preselected-help': preselectedHelp});
const belongsTo = select([option('', 'No link', true), option('p-board', 'City Board'), option('p-water', 'Water Board')],
                         {dataset: {field: 'actor_id'}});
const contacts = widget('contactpoints', 'contact_point_ids', select([option('c-desk', 'Front desk', true)]),
  {name: element({dataset: {field: 'name'}}), actor_id: belongsTo, email: element({dataset: {field: 'email'}}),
   phone: element({dataset: {field: 'phone'}}), url: element({dataset: {field: 'url'}})});

let answer = {};
const documentHandlers = {};
const context = {
  window: {},
  CSS: {escape: function (value) { return value; }},
  Event: function (type) { this.type = type; },
  CustomEvent: function (type, init) { this.type = type; this.detail = init && init.detail; },
  Option: function (text, value, defaultSelected, selected) { return option(value, text, selected); },
  FormData: function () { this.append = function () {}; },
  fetch: function (url) {
    return Promise.resolve({ok: true, redirected: false, url: url,
      text: function () { return Promise.resolve(JSON.stringify({success: true, actor: answer})); }});
  },
  document: {
    readyState: 'complete',
    querySelector() { return null; },
    querySelectorAll(selector) {
      if (selector === '[data-actors-widget]') return [publishers.root];
      if (selector === '[data-contactpoints-widget]') return [contacts.root];
      return [];
    },
    addEventListener(name, handler) { (documentHandlers[name] = documentHandlers[name] || []).push(handler); },
    dispatchEvent(event) { (documentHandlers[event.type] || []).forEach(function (handler) { handler(event); }); },
    createElement() { return element(); },
    createTextNode(text) { return {textContent: text}; }
  }
};
vm.createContext(context);
['quick-create.js', 'actor-quick-create.js'].forEach(function (name) {
  vm.runInContext(fs.readFileSync(path.join(__dirname, '../../assets/js/' + name), 'utf8'), context);
});
const settle = function () { return new Promise(function (resolve) { setTimeout(resolve, 0); }); };
const labels = function (picker) { return picker.options.map(function (item) { return item.textContent; }); };
function editButton(node) {
  if (node.textContent === 'Edit' && node.children.length === 0) return node;
  for (const child of node.children) { const found = editButton(child); if (found) return found; }
  return null;
}

(async function () {
  // 1. The note stays while the preselected publisher is the choice, and goes once another is chosen.
  assert.strictEqual(preselectedHelp.hidden, false, 'shown while the preselected publisher is chosen');
  publishers.picker.selectedIndex = 2;
  publishers.picker.dispatchEvent({type: 'change'});
  assert.strictEqual(preselectedHelp.hidden, true, 'hidden once another publisher is chosen');
  publishers.picker.selectedIndex = 1;
  publishers.picker.dispatchEvent({type: 'change'});
  assert.strictEqual(preselectedHelp.hidden, true, 'chosen again by hand, it is no longer preselected');

  // 3. The note about editing everywhere is hidden when creating, shown when editing, in both panels.
  publishers.parts.toggle.click();
  assert.strictEqual(publishers.parts['edit-note'].hidden, true, 'publisher panel: no edit note when creating');
  contacts.parts.toggle.click();
  assert.strictEqual(contacts.parts['edit-note'].hidden, true, 'contact point panel: no edit note when creating');
  editButton(contacts.parts.preview).click();
  assert.strictEqual(contacts.parts['edit-note'].hidden, false, 'contact point panel: the edit note when editing');
  contacts.parts.cancel.click();
  assert.strictEqual(contacts.parts['edit-note'].hidden, true, 'contact point panel: hidden again after cancel');

  // 2. A new publisher: chosen in its own list and offered at once, in A-Z order, under "Belongs to organization".
  publishers.fields.name.value = 'Harbour Office';
  answer = {id: 'p-harbour', name: 'Harbour Office'};
  publishers.parts.save.click();
  await settle();
  assert.strictEqual(publishers.picker.options[publishers.picker.selectedIndex].value, 'p-harbour');
  assert.deepStrictEqual(labels(belongsTo), ['No link', 'City Board', 'Harbour Office', 'Water Board']);
  assert.strictEqual(belongsTo.options[2].value, 'p-harbour');
  assert.strictEqual(belongsTo.selectedIndex, 0, 'the contact point panel keeps its own choice');

  // Renamed in the publisher panel: the same entry gets the new name and moves to its new place in the order,
  // still chosen where it was chosen; nothing is added.
  belongsTo.value = 'p-harbour';
  editButton(publishers.parts.preview).click();
  assert.strictEqual(publishers.parts['edit-note'].hidden, false, 'publisher panel: the edit note when editing');
  publishers.fields.name.value = 'Yard Authority';
  answer = {id: 'p-harbour', name: 'Yard Authority'};
  publishers.parts.save.click();
  await settle();
  assert.deepStrictEqual(labels(belongsTo), ['No link', 'City Board', 'Water Board', 'Yard Authority']);
  assert.strictEqual(belongsTo.value, 'p-harbour', 'a renamed publisher stays chosen');
  assert.strictEqual(publishers.parts['edit-note'].hidden, true, 'publisher panel: back in create mode after a save');

  // A name last in the order goes last.
  publishers.parts.toggle.click();
  publishers.fields.name.value = 'Zoo';
  answer = {id: 'p-zoo', name: 'Zoo'};
  publishers.parts.save.click();
  await settle();
  assert.deepStrictEqual(labels(belongsTo), ['No link', 'City Board', 'Water Board', 'Yard Authority', 'Zoo']);
  console.log('Snabbpanelerna: förvald utgivare, ny utgivare i kontaktpunktens lista, redigeringsnotisen: OK');
})().catch(function (problem) { console.error(problem); process.exitCode = 1; });
