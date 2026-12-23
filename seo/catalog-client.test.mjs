import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import vm from 'node:vm';
import { catalogEntries } from './catalog-title-links.mjs';

const code = readFileSync(new URL('catalog-hook.html', import.meta.url), 'utf8');
const tags = /^<script id="mx-catalog-links-v2" type="module">(.+)<\/script>\n$/;
const source = tags.exec(code)[1];

test('the committed one-line hook is reproducible', () => {
  const build = fileURLToPath(new URL('build-hook.mjs', import.meta.url));
  assert.equal(execFileSync(process.execPath, [build], { encoding: 'utf8' }), code);
  assert.equal(code.split('\n').length, 2);
  assert.doesNotMatch(source, /\b(fetch|eval|innerHTML|XMLHttpRequest|sendBeacon|cookie|src|localStorage)\b/);
});

const memberships = {
  racing: [0, 2, 3, 4, 9, 10, 12], simulation: [0, 2, 5, 11],
  action: [1, 6, 7, 8], openworld: [1, 3, 8, 10], indie: [11], sports: [11]
};
function fixture(pathname, options = {}) {
  let callback;
  let transition;
  let schema;
  const box = { x: 0, y: 0, width: 160, height: 24 };
  const root = {
    closest: () => null, isConnected: true,
    querySelectorAll(selector) {
      assert.equal(selector, '.games-container > .game-card');
      return cards;
    },
    addEventListener(type, fn) { assert.equal(type, 'transitionend'); transition = fn; }
  };
  function example([name, expected], index) {
    const node = { nodeType: 3, data: '  ' + name + '  ' };
    const slot = {
      firstChild: node, childNodes: [node],
      closest: () => options.interactive ? {} : null,
      getBoundingClientRect() {
        return options.shift && this.firstChild !== node ? { ...box, height: 48 } : box;
      },
      replaceChild(next, previous) {
        assert.equal(this.firstChild, previous);
        this.firstChild = next;
        this.childNodes = [next];
        next.parentNode = this;
      }
    };
    return {
      name, expected, slot, node, alt: name, filtered: false, index,
      contains: el => el === slot, closest(s) { return this.filtered && s.includes('.filtered-out') ? this : null; },
      getBoundingClientRect() { return box; },
      matches(s) {
        if (s === '.game-card') return true;
        const group = /^\[data-category~="([a-z]+)" i\]$/.exec(s);
        return !!group && !options.untagged && memberships[group[1]].includes(this.index);
      },
      querySelectorAll(s) { assert.equal(s, '.game-info .game-title'); return [slot]; },
      querySelector(s) { return s === 'img[alt="' + this.alt + '"]' ? {} : null; }
    };
  }
  const cards = catalogEntries().map(example);
  if (options.extra) cards.push(example(['Unknown', null], 13));
  if (options.badImage) cards[0].alt = cards[1].name;
  if (options.reverse) cards.reverse();
  const doc = {
    readyState: 'complete',
    getElementById(id) { return id === 'gamesList' ? (options.empty ? null : root) : schema; },
    querySelector: () => null,
    evaluate(expr, slot) {
      if (slot === doc) {
        assert.ok(expr.includes('"ItemList"'));
        return { booleanValue: options.duplicate };
      }
      return { booleanValue: expr === 'boolean(./text()[normalize-space(.)="' + slot.firstChild.data.trim() + '"])' };
    },
    head: { appendChild(el) {
      assert.equal(el.type, 'application/ld+json');
      assert.equal(el.id, 'mx-public-catalog-itemlist');
      assert.ok(!schema);
      el.isConnected = true;
      schema = el;
    } },
    createElement(tag) {
      if (tag === 'script') return { remove() { this.isConnected = false; schema = undefined; } };
      assert.equal(tag, 'a');
      return {
        style: {}, nodeType: 1, closest: () => null, getBoundingClientRect: () => box,
        matches(s) { return s === 'a[href="' + this.href + '"]'; },
        setAttribute(key, value) { assert.equal(key, 'href'); this.href = value; },
        appendChild(child) { this.firstChild = child; this.childNodes = [child]; }
      };
    }
  };
  const context = {
    document: doc, location: { pathname },
    CSS: { escape: s => s }, getComputedStyle: el => el.hidden ? {visibility: 'hidden'} : {},
    requestAnimationFrame: f => f(),
    MutationObserver: class {
      constructor(cb) { callback = cb; }
      observe(target, config) { assert.equal(target, root); assert.ok(config.attributeFilter.includes('class')); }
      disconnect() {}
    }
  };
  vm.runInNewContext(source, context);
  return {
    cards, data: () => schema && JSON.parse(schema.textContent), refresh: () => callback?.(),
    transition: () => transition({propertyName: 'visibility', target: cards[0]}),
    rerender() { cards[0] = example(catalogEntries()[0], 0); callback(); }
  };
}

function check(f, indices) {
  for (const { expected, node, slot, index } of f.cards) {
    if (indices.includes(index)) {
      assert.equal(slot.firstChild.href, expected);
      assert.equal(slot.firstChild.firstChild, node);
    } else assert.equal(slot.firstChild, node);
  }
}
test('home and catalog preserve all original text nodes and tolerate re-render', () => {
  for (const path of ['/', '/all-games', '/all-games/']) {
    const f = fixture(path, {extra: true});
    const all = catalogEntries().map((_, i) => i);
    check(f, all);
    f.rerender();
    check(f, all);
    assert.equal(f.data(), undefined);
  }
});

test('the six category views link only the matching public game titles', () => {
  let count = 0;
  for (const [slug, indices] of Object.entries(memberships)) {
    const f = fixture('/category/' + slug);
    check(f, indices);
    f.rerender();
    check(f, indices);
    assert.equal(f.data(), undefined);
    count += f.cards.filter(c => c.slot.firstChild.href).length;
  }
  assert.equal(count, 21);
  const f = fixture('/category/racing/');
  f.cards[0].index = 1;
  f.refresh();
  assert.equal(f.cards[0].slot.firstChild, f.cards[0].node);
});

test('no changes outside known routes or when a control, missing tag or layout shift prevents linking', () => {
  for (const f of [fixture('/category/racing', {untagged: true}), fixture('/category/new'), fixture('/category/action/more'),
    fixture('/other'), fixture('/all-games', {interactive: true}), fixture('/', {empty: true}), fixture('/all-games', {shift: true})]) {
    check(f, []);
    assert.equal(f.data(), undefined);
  }
});

test('ItemList follows real order and uses only the established All Games entity', () => {
  const f = fixture('/all-games', {reverse: true});
  f.refresh();
  const data = f.data();
  assert.equal(data['@type'], 'ItemList');
  assert.equal(data.mainEntityOfPage['@id'], 'https://modxnet.com/all-games#webpage');
  assert.equal(data.numberOfItems, 13);
  assert.deepEqual(data.itemListElement, f.cards.map((c, i) => ({
    '@type': 'ListItem', name: c.name, position: i + 1, url: 'https://modxnet.com' + c.expected
  })));
  f.cards.reverse();
  f.refresh();
  assert.equal(f.data().itemListElement[0].name, catalogEntries()[0][0]);
  assert.equal(fixture('/').data(), undefined);
  assert.equal(fixture('/all-games', {duplicate: true}).data(), undefined);
});

test('filtering removes structured data and restoring all visible titles reinstates it', () => {
  const f = fixture('/all-games');
  assert.equal(f.data().numberOfItems, 13);
  f.cards[0].filtered = true;
  f.refresh();
  assert.equal(f.data(), undefined);
  f.cards[0].filtered = false;
  f.cards[0].hidden = true;
  f.refresh();
  assert.equal(f.data(), undefined);
  f.cards[0].hidden = false;
  f.transition();
  assert.equal(f.data().numberOfItems, 13);
  f.rerender();
  assert.equal(f.data().numberOfItems, 13);
});

test('unmatched covers, missing, changed or repeated titles and changed links suppress the list', () => {
  const bad = fixture('/all-games', {badImage: true});
  assert.equal(bad.data(), undefined);
  assert.equal(bad.cards[0].slot.firstChild, bad.cards[0].node);
  for (const mutate of [cards => cards.pop(), cards => cards[0] = cards[1],
      cards => cards[0].node.data = 'Something else', cards => cards[0].slot.firstChild.href = '/different/']) {
    const f = fixture('/all-games');
    mutate(f.cards);
    f.refresh();
    assert.equal(f.data(), undefined);
  }
});
