// The merge page: when the choice of which publisher remains changes, each field's value follows it, so that the
// kept publisher keeps its own name and details unless someone chose otherwise. A field whose value someone has
// picked or typed is left alone. The rule for each field is the server's default: the kept side's value, or the
// other side's when the kept side has none.
(function () {
  'use strict';

  function start(doc) {
    var form = doc.querySelector('[data-actor-merge-form]');
    if (!form) return;
    // A field counts as chosen when someone picked one of its values, or when its own box holds more than spaces (the
    // server ignores a blank one). Clearing the box gives the field back to the rule.
    var picked = {};
    var typed = {};

    function radios(name) {
      return Array.prototype.filter.call(form.querySelectorAll('[data-merge-field]'), function (radio) {
        return radio.getAttribute('data-merge-field') === name;
      });
    }

    function follow(side) {
      var names = {};
      Array.prototype.forEach.call(form.querySelectorAll('[data-merge-field]'), function (radio) {
        names[radio.getAttribute('data-merge-field')] = true;
      });
      Object.keys(names).forEach(function (name) {
        if (picked[name] || typed[name]) return;
        var own = null;
        var other = null;
        radios(name).forEach(function (radio) {
          if (radio.value === side) own = radio; else other = radio;
        });
        if (!own) return;
        var target = own.hasAttribute('data-merge-empty') && other && !other.hasAttribute('data-merge-empty')
          ? other : own;
        target.checked = true;
      });
    }

    Array.prototype.forEach.call(form.querySelectorAll('[data-merge-field]'), function (radio) {
      radio.addEventListener('change', function () { picked[radio.getAttribute('data-merge-field')] = true; });
    });
    Array.prototype.forEach.call(form.querySelectorAll('[data-merge-override]'), function (input) {
      input.addEventListener('input', function () {
        typed[input.getAttribute('data-merge-override')] = input.value.trim() !== '';
      });
    });
    Array.prototype.forEach.call(form.querySelectorAll('[data-merge-keep]'), function (radio) {
      radio.addEventListener('change', function () {
        if (radio.checked) follow(radio.getAttribute('data-merge-keep'));
      });
    });
  }

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = { start: start };
  } else if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () { start(document); });
  } else {
    start(document);
  }
})();
