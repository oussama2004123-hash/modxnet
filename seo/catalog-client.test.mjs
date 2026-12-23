import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import vm from 'node:vm';
import { catalogEntries } from './catalog-title-links.mjs';

const code = readFileSync(new URL('catalog-hook.html', import.meta.url), 'utf8');
const tags = /^<script id="mx-catalog-links-v1" type="module">(.+)<\/script>\n$/;
const source = tags.exec(code)[1];

test('the committed one-line hook is reproducible', () => {
  const build = fileURLToPath(new URL('build-hook.mjs', import.meta.url));
  assert.equal(execFileSync(process.execPath, [build], { encoding: 'utf8' }), code);
  assert.equal(code.split('\n').length, 2);
  assert.doesNotMatch(source, /\b(fetch|eval|innerHTML|XMLHttpRequest|sendBeacon|cookie|src|localStorage)\b/);
});

function fixture(pathname, options = {}) {
  const observers = [];
  const box = { x: 0, y: 0, width: 160, height: 24 };
  const root = {
    closest: () => null, isConnected: true,
    querySelectorAll(selector) {
      return cards.filter(c => selector === 'img[alt="' + c.name + '"]').map(c => c.photo);
    }
  };
  function example([name, expected]) {
    const node = { nodeType: 3, data: '  ' + name + '  ' };
    const slot = {
      firstChild: node,
      childNodes: [node],
      closest: () => options.interactive ? {} : null,
      getBoundingClientRect() {
        return options.shift && this.firstChild !== node ? { ...box, height: 48 } : box;
      },
      replaceChild(next, previous) {
        assert.equal(this.firstChild, previous);
        this.firstChild = next;
        next.parentNode = this;
      }
    };
    const card = { parentElement: root, querySelectorAll: s => s.startsWith('img') ? [photo] : [slot] };
    const photo = { closest: () => null, parentElement: card };
    return { name, expected, photo, slot, node };
  }
  const cards = [...catalogEntries(), ['Unknown', null]].map(example);
  const doc = {
    readyState: 'complete',
    querySelectorAll: () => options.empty ? [] : [root],
    evaluate(expr, slot) {
      return { booleanValue: expr === 'boolean(./text()[normalize-space(.)="' + slot.firstChild.data.trim() + '"])' };
    },
    createElement(tag) {
      assert.equal(tag, 'a');
      return {
        style: {},
        nodeType: 1,
        setAttribute(key, value) { assert.equal(key, 'href'); this.href = value; },
        appendChild(child) { this.firstChild = child; }
      };
    }
  };
  const context = {
    document: doc, location: { pathname },
    CSS: { escape: s => s }, getComputedStyle: () => ({}),
    requestAnimationFrame: f => f(),
    MutationObserver: class {
      constructor(cb) { observers.push(cb); }
      observe(target) { assert.equal(target, root); }
      disconnect() {}
    }
  };
  vm.runInNewContext(source, context);
  return { cards, rerender() { cards[0] = example(catalogEntries()[0]); observers.forEach(o => o()); } };
}

test('both catalog pages preserve text nodes, avoid duplicate anchors and handle re-render', () => {
  for (const path of ['/', '/all-games', '/all-games/']) {
    const f = fixture(path);
    const verify = () => {
      for (const { expected, node, slot } of f.cards) {
        if (!expected) {
          assert.equal(slot.firstChild, node);
          continue;
        }
        assert.equal(slot.firstChild.href, expected);
        assert.equal(slot.firstChild.firstChild, node);
      }
    };
    verify();
    f.rerender();
    verify();
  }
});

test('nothing changes on other routes, in controls, without a list or if layout shifts', () => {
  for (const f of [fixture('/category/racing'), fixture('/other'), fixture('/', { interactive: true }),
    fixture('/', { empty: true }), fixture('/', { shift: true })]) {
    assert.ok(f.cards.every(c => c.node === c.slot.firstChild));
  }
});
