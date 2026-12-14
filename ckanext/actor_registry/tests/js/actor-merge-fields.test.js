'use strict';

// The merge page: the field values follow the publisher that remains, unless someone chose or typed a value.

const assert = require('node:assert');
const path = require('node:path');
const { start } = require(path.join(__dirname, '..', '..', 'assets', 'js', 'actor-merge-fields.js'));

function element(attrs, extra) {
  const listeners = {};
  return Object.assign({
    attrs,
    checked: false,
    value: '',
    getAttribute(name) { return this.attrs[name] === undefined ? null : this.attrs[name]; },
    hasAttribute(name) { return this.attrs[name] !== undefined; },
    addEventListener(name, handler) { (listeners[name] = listeners[name] || []).push(handler); },
    fire(name) { (listeners[name] || []).forEach((handler) => handler({ target: this })); }
  }, extra);
}

// A radio group behaves like one: checking one unchecks the others with the same name.
function page(fields) {
  const groups = {};
  const radio = (group, attrs, value) => {
    const r = element(attrs, { value });
    Object.defineProperty(r, 'checked', {
      get() { return this._checked || false; },
      set(v) { if (v) (groups[group] || []).forEach((o) => { o._checked = false; }); this._checked = v; }
    });
    (groups[group] = groups[group] || []).push(r);
    return r;
  };
  const keepA = radio('keep', { 'data-merge-keep': 'a' }, 'id-a');
  const keepB = radio('keep', { 'data-merge-keep': 'b' }, 'id-b');
  keepA.checked = true;
  const field = {};
  const overrides = {};
  Object.keys(fields).forEach((name) => {
    const [emptyA, emptyB] = fields[name];
    const a = radio(name, Object.assign({ 'data-merge-field': name }, emptyA ? { 'data-merge-empty': '' } : {}), 'a');
    const b = radio(name, Object.assign({ 'data-merge-field': name }, emptyB ? { 'data-merge-empty': '' } : {}), 'b');
    (emptyA && !emptyB ? b : a).checked = true; // the server's default with A kept
    field[name] = { a, b };
    overrides[name] = element({ 'data-merge-override': name });
  });
  const all = { '[data-merge-keep]': [keepA, keepB], '[data-merge-field]': [].concat(...Object.values(field).map((f) => [f.a, f.b])),
    '[data-merge-override]': Object.values(overrides) };
  const form = { querySelectorAll: (sel) => all[sel] || [] };
  const doc = { querySelector: (sel) => (sel === '[data-actor-merge-form]' ? form : null) };
  start(doc);
  const choose = (r) => { r.checked = true; r.fire('change'); };
  return { keepA, keepB, field, overrides, choose };
}

const side = (f) => (f.a.checked ? 'a' : f.b.checked ? 'b' : '-');

// Keeping B moves every field to B's value.
{
  const p = page({ name: [false, false], url: [false, false] });
  p.choose(p.keepB);
  assert.strictEqual(side(p.field.name), 'b');
  assert.strictEqual(side(p.field.url), 'b');
  p.choose(p.keepA);
  assert.strictEqual(side(p.field.name), 'a');
}

// A field the kept publisher has no value for takes the other's, as on the server.
{
  const p = page({ name: [false, false], url: [false, true] });
  p.choose(p.keepB);
  assert.strictEqual(side(p.field.url), 'a');
}

// A value someone picked, or typed over, stays.
{
  const p = page({ name: [false, false], url: [false, false] });
  p.choose(p.field.name.a); // picked A's name on purpose
  p.overrides.url.value = 'https://example.org';
  p.overrides.url.fire('input');
  p.choose(p.keepB);
  assert.strictEqual(side(p.field.name), 'a');
  assert.strictEqual(side(p.field.url), 'a');
}

// A box that was typed in and cleared again, or holds only spaces, does not count: the server ignores it.
{
  const p = page({ name: [false, false], url: [false, false] });
  p.overrides.name.value = 'x';
  p.overrides.name.fire('input');
  p.overrides.name.value = '';
  p.overrides.name.fire('input');
  p.overrides.url.value = '  ';
  p.overrides.url.fire('input');
  p.choose(p.keepB);
  assert.strictEqual(side(p.field.name), 'b');
  assert.strictEqual(side(p.field.url), 'b');
}

// No form on the page: nothing happens.
start({ querySelector: () => null });

console.log('actor-merge-fields: ok');
