import { catalogEntries } from './catalog-title-links.mjs';
import { installCatalogLinks } from './catalog-client.mjs';

// Generate with: node seo/build-hook.mjs > seo/catalog-hook.html
const rows = catalogEntries();
if (rows.length !== 13 || !rows.every(([title, path]) =>
  /^[A-Za-z0-9 .:&-]+$/.test(title) && /^\/[A-Za-z0-9-]+\/$/.test(path)
)) throw new Error('Unexpected public game map.');
const body = installCatalogLinks.toString().split('\n').map(line => line.trim()).join(' ');
if (body.replaceAll('https://', '').includes('//') || /<\/script/i.test(body)) throw new Error('Unsafe single-line script.');
const line = '<script id="mx-catalog-links-v2" type="module">(' + body + ')(' + JSON.stringify(rows) + ');</script>\n';
process.stdout.write(line);
