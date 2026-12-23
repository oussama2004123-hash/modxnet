// The installer embeds this function with the public title map in one module.
// Keep the function self-contained. No page-wide text, URL, or event collection.
export function installCatalogLinks(entries, doc = document, path = location.pathname) {
  if (!['/', '/index.html', '/all-games', '/all-games/', '/all-games.html', '/All-Games/'].includes(path)) return;
  const roots = '#gamesList, #allGamesList, #gamesGrid, #allGamesGrid, .games-grid, .games-list';
  const labels = 'h2, h3, h4, h5, .game-title, .game-name, .game-card-title, .card-title, .card-name, .gameTitle, .gameName, .game-info > strong, .title, .name, [data-game-title]';
  const protectedArea = 'a, button, [role="dialog"], label, input, select, textarea, form, dialog, template, [role="button"], [role="link"], [contenteditable], [hidden], [aria-hidden="true"]';
  const mounted = new WeakSet();
  const known = new Map(entries);
  const images = Array.from(known.keys(), name => 'img[alt="' + CSS.escape(name) + '"]').join(',');
  function match(photo, root, title) {
    let item = photo.parentElement;
    for (let depth = 0; item && item !== root.parentElement && depth < 5; depth++, item = item.parentElement) {
      if (item.querySelectorAll(images).length !== 1) return null;
      for (const slot of item.querySelectorAll(labels)) {
        if (slot.closest(protectedArea) || slot.childNodes.length !== 1) continue;
        const text = slot.firstChild;
        if (text.nodeType !== 3) continue;
        const exact = 'boolean(./text()[normalize-space(.)="' + title + '"])';
        if (doc.evaluate(exact, slot, null, 3, null).booleanValue) return slot;
      }
    }
    return null;
  }
  function refresh(root) {
    const plans = [];
    for (const [title, href] of known) {
      const selector = 'img[alt="' + CSS.escape(title) + '"]';
      for (const photo of root.querySelectorAll(selector)) {
        if (photo.closest(protectedArea)) continue;
        const slot = match(photo, root, title);
        if (!slot) continue;
        const rect = slot.getBoundingClientRect();
        if (rect.width < 1 || rect.height < 1) continue;
        plans.push({ slot, href, rect, text: slot.firstChild });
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
    const undo = plans.filter(({ slot, rect, link }) => {
      if (!link) return false;
      const now = slot.getBoundingClientRect();
      const same = ['x', 'y', 'width', 'height'].every(k => Math.abs(rect[k] - now[k]) < 0.5);
      const style = getComputedStyle(slot);
      const applied = getComputedStyle(link);
      return !same || ['color','fontSize','fontWeight','fontFamily','lineHeight','letterSpacing'].some(k => style[k] !== applied[k]);
    });
    for (const { slot, text, link } of undo) {
      if (link.parentNode === slot && link.firstChild === text) slot.replaceChild(text, link);
    }
  }
  function start() {
    const containers = doc.querySelectorAll(roots);
    for (const root of (containers.length ? containers : doc.querySelectorAll('.game-card, [data-game-card]'))) {
      if (mounted.has(root) || root.closest(protectedArea)) continue;
      mounted.add(root);
      let queued = false;
      const observer = new MutationObserver(() => {
        if (queued) return;
        queued = true;
        requestAnimationFrame(() => {
          queued = false;
          observer.disconnect();
          if (!root.isConnected) return;
          refresh(root);
          observer.observe(root, { childList: true, subtree: true });
        });
      });
      refresh(root);
      observer.observe(root, { childList: true, subtree: true });
    }
  }
  start();
  if (doc.readyState !== 'complete') doc.defaultView.addEventListener('load', start, { once: true });
}
