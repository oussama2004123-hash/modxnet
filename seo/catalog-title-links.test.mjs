import assert from 'node:assert/strict';
import { test } from 'node:test';
import { catalogGamePath, renderCatalogTitleLink } from './catalog-title-links.mjs';

// Independent examples in catalog order. Keep unusual spellings and path casing.
const examples = [
  ['BeamNG.drive Mobile', '/BeamNG-drive-Mobile/'],
  ['GTA V Mobile', '/GTA-5-Mobile/'],
  ['Assetto Corsa Mobile', '/Assetto-Corsa-Mobile/'],
  ['Forza Horizon 5 Mobile', '/Forza-Horizon-5/'],
  ['Spintires Mobile', '/Spintires-MudRunner-Mobile/'],
  ['Euro Truck Simulator 2', '/ETS-2-Mobile/'],
  ['Spider Man Miles Morales', '/Spider-Man-Miles-Morales/'],
  ['Grand Theft Auto VI Mobile', '/Grand-Theft-Auto-VI-Mobile/'],
  ['Watch Dogs 2 Mobile', '/Watchdogs2-Mobile/'],
  ['Forza Horizon 6 Mobile', '/Forza-Horizon-6-Mobile/'],
  ['The Crew MotorFest', '/The-Crew-Motorfest-Mobile/'],
  ['Rooftops & Alleys: The Parkour Game', '/Rooftops-Alleys-Mobile/'],
  ['SnowRunner Mobile', '/SnowRunner-Mobile/'],
];

test('every known title renders one ordinary internal link with the same text', () => {
  const paths = new Set();
  for (const [title, expectedPath] of examples) {
    const path = catalogGamePath(title);
    assert.equal(path, expectedPath);
    assert.match(path, /^\/[A-Za-z0-9-]+\/$/);
    const fragment = renderCatalogTitleLink(title);
    const match = /^<a href="([^"]+)" style="color: inherit; text-decoration: inherit">([^<>]+)<\/a>$/.exec(fragment);
    assert.ok(match, title);
    assert.equal(match[1], path);
    assert.equal(match[2], title.replaceAll('&', '&amp;'));
    assert.equal(match[2].replaceAll('&amp;', '&'), title);
    paths.add(path);
  }
  assert.equal(paths.size, examples.length);
});

test('does not guess or coerce inputs, even when they look like a title', () => {
  const object = { toString() { throw new Error('unexpected coercion'); } };
  for (const value of [undefined, null, false, 1, object, '', 'constructor', '__proto__',
    'GTA V Mobile ', 'gta v mobile', '<b>GTA V Mobile</b>', 'Rooftops &amp; Alleys: The Parkour Game']) {
    assert.equal(catalogGamePath(value), null);
    assert.equal(renderCatalogTitleLink(value), null);
  }
});

test('paths and already-rendered fragments cannot be wrapped as new links', () => {
  for (const [title, path] of examples) {
    assert.equal(renderCatalogTitleLink(path), null);
    assert.equal(renderCatalogTitleLink(renderCatalogTitleLink(title)), null);
  }
});
