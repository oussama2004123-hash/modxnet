// Only the public listing's known game titles and their matching cover labels.
// The builder embeds this self-contained function and its map in a single line.
export function installCatalogLinks(entries, doc = document, path = location.pathname) {
  const category = /^\/category\/(racing|simulation|action|openworld|indie|sports)\/?$/.exec(path)?.[1];
  const catalog = ['/all-games', '/all-games/', '/all-games.html', '/All-Games/'].includes(path);
  if (!category && !catalog && !['/', '/index.html'].includes(path)) return;
  const protectedArea = 'a, button, [role="dialog"], label, input, select, textarea, form, dialog, template, [role="button"], [role="link"], [contenteditable], [hidden], [aria-hidden="true"]';
  const known = new Map(entries);
  const owned = new WeakMap();
  const origin = 'https://modxnet.com';
  const listURL = origin + '/all-games';
  const id = 'mx-public-catalog-itemlist';
  let schema;
  let mounted;
  function exact(slot, title) {
    return slot.childNodes.length === 1 && slot.firstChild.nodeType === 3 &&
      doc.evaluate('boolean(./text()[normalize-space(.)="' + title + '"])', slot, null, 3, null).booleanValue;
  }
  function matches(card) {
    return !category || card.matches('[data-category~="' + category + '" i]');
  }
  function visible(slot) {
    const rect = slot.getBoundingClientRect();
    const style = getComputedStyle(slot);
    return rect.width > 0 && rect.height > 0 && style.visibility !== 'hidden' && style.display !== 'none';
  }
  function listData(cards) {
    if (cards.length !== known.size || !doc.head) return;
    const duplicate = 'boolean(descendant::script[@type="application/ld+json" and not(@id="' + id + '") and contains(., "ItemList")])';
    if (doc.evaluate(duplicate, doc, null, 3, null).booleanValue ||
        doc.querySelector('[itemtype~="https://schema.org/ItemList"]')) return;
    const seen = new Set();
    const items = [];
    for (const card of cards) {
      const record = owned.get(card);
      if (!record || card.closest('.filtered-out, [hidden], [aria-hidden="true"]') || !visible(card)) return;
      const { slot, link, title, href } = record;
      if (seen.has(title) || !card.contains(slot) || slot.firstChild !== link || slot.childNodes.length !== 1 ||
          !link.matches('a[href="' + href + '"]') || !exact(link, title) || !visible(link) ||
          link.closest('.filtered-out, [hidden], [aria-hidden="true"]')) return;
      seen.add(title);
      items.push({ '@type': 'ListItem', position: items.length + 1, name: title, url: origin + href });
    }
    return JSON.stringify({
      '@context': 'https://schema.org', '@type': 'ItemList', '@id': listURL + '#gamesList',
      url: listURL, mainEntityOfPage: { '@id': listURL + '#webpage' },
      numberOfItems: items.length, itemListElement: items
    });
  }
  function synchronize(cards) {
    if (!catalog) return;
    const data = listData(cards);
    if (!data) {
      if (schema) schema.remove();
      schema = undefined;
      return;
    }
    if (!schema) {
      if (doc.getElementById(id)) return;
      schema = doc.createElement('script');
      schema.type = 'application/ld+json';
      schema.id = id;
    }
    if (schema.textContent !== data) schema.textContent = data;
    if (!schema.isConnected) doc.head.appendChild(schema);
  }
  function refresh(root) {
    const cards = root.querySelectorAll('.games-container > .game-card');
    const plans = [];
    for (const card of cards) {
      const previous = owned.get(card);
      if (previous) {
        const { slot, link, title, text, href } = previous;
        if (slot.firstChild === link && card.contains(slot) && link.firstChild === text && exact(link, title) &&
            link.matches('a[href="' + href + '"]')) {
          if (matches(card) && card.querySelector('img[alt="' + CSS.escape(title) + '"]')) continue;
          slot.replaceChild(text, link);
        }
        owned.delete(card);
      }
      if (!matches(card) || card.closest(protectedArea)) continue;
      const slots = card.querySelectorAll('.game-info .game-title');
      if (slots.length !== 1 || slots[0].closest(protectedArea)) continue;
      const slot = slots[0];
      if (slot.childNodes.length !== 1 || slot.firstChild.nodeType !== 3) continue;
      for (const [title, href] of known) {
        if (!card.querySelector('img[alt="' + CSS.escape(title) + '"]') || !exact(slot, title)) continue;
        const rect = slot.getBoundingClientRect();
        if (rect.width >= 1 && rect.height >= 1) plans.push({ card, slot, href, title, rect, text: slot.firstChild });
        break;
      }
    }
    for (const plan of plans) {
      const { slot, text, href } = plan;
      if (slot.firstChild !== text || text.nodeType !== 3) continue;
      const link = doc.createElement('a');
      link.setAttribute('href', href);
      link.style.cssText = 'all:revert;color:inherit;text-decoration:inherit;font-style:inherit;font-family:inherit;font-size:inherit;font-weight:inherit;line-height:inherit;letter-spacing:inherit';
      slot.replaceChild(link, text);
      link.appendChild(text);
      plan.link = link;
    }
    const undo = plans.filter(plan => {
      const { card, slot, rect, link } = plan;
      if (!link) return false;
      const now = slot.getBoundingClientRect();
      const same = ['x', 'y', 'width', 'height'].every(k => Math.abs(rect[k] - now[k]) < 0.5);
      const style = getComputedStyle(slot);
      const applied = getComputedStyle(link);
      if (!same || ['color','fontSize','fontWeight','fontFamily','lineHeight','letterSpacing','textDecorationLine'].some(k => style[k] !== applied[k])) return true;
      owned.set(card, plan);
      return false;
    });
    for (const { slot, text, link } of undo) {
      if (link.parentNode === slot && link.firstChild === text) slot.replaceChild(text, link);
    }
    synchronize(cards);
  }
  function start() {
    const root = doc.getElementById('gamesList');
    if (!root || mounted === root || root.closest(protectedArea)) return;
    mounted = root;
    let queued = false;
    const config = { childList: true, subtree: true, characterData: true, attributes: true,
      attributeFilter: ['class', 'hidden', 'aria-hidden', 'data-category', 'alt'] };
    function schedule() {
      if (queued) return;
      queued = true;
      requestAnimationFrame(() => {
        queued = false;
        observer.disconnect();
        if (!root.isConnected) return;
        refresh(root);
        observer.observe(root, config);
      });
    }
    const observer = new MutationObserver(schedule);
    refresh(root);
    observer.observe(root, config);
    if (catalog) root.addEventListener('transitionend', event => {
      if (['visibility','opacity'].includes(event.propertyName) && event.target.matches('.game-card')) schedule();
    });
  }
  start();
  if (doc.readyState !== 'complete') doc.defaultView.addEventListener('load', start, { once: true });
}
