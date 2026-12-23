// This module follows the V2 title linker. Only the two existing public listings get the new text link.
(function linkGuides(doc, path) {
  if (!['/', '/index.html', '/all-games', '/all-games/', '/all-games.html', '/All-Games/'].includes(path)) return;
  function insert() {
    const root = doc.getElementById('gamesList');
    if (!root || !root.parentElement || root.closest('form, button, a, [role="button"], [role="dialog"], dialog, template, [hidden], [aria-hidden="true"]')) return;
    if (!root.querySelector('.game-card .game-info .game-title') || doc.getElementById('mx-guides-entry') ||
        doc.querySelector('a[href="/game-guides/"],a[href="https://modxnet.com/game-guides/"]')) return;
    const entry = doc.createElement('a');
    entry.id = 'mx-guides-entry';
    entry.textContent = 'Game Guides';
    entry.setAttribute('href', '/game-guides/');
    entry.style.cssText = 'display:block;width:fit-content;margin:1rem auto;color:inherit;font:inherit;text-decoration:underline;text-underline-offset:.18em';
    root.insertAdjacentElement('afterend', entry);
  }
  insert();
  if (doc.readyState !== 'complete') doc.defaultView.addEventListener('load', insert, { once: true });
})(document, location.pathname);
