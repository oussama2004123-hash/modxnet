// Public game titles and their canonical paths. Paths are case-sensitive.
const gamePaths = new Map([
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
]);

/** Resolve a plain catalog label without guessing a URL from the spelling. */
export function catalogGamePath(title) {
  return gamePaths.get(title) ?? null;
}

/**
 * Render the contents of an existing, noninteractive title slot at template time.
 * Pass only the exact plain title. On null, keep the original title renderer.
 * Never wrap an existing link or put this inside another interactive control.
 */
export function renderCatalogTitleLink(title) {
  const href = catalogGamePath(title);
  if (href === null) return null;
  const text = title.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
  return `<a href="${href}" style="color: inherit; text-decoration: inherit">${text}</a>`;
}

/** Return a detached copy for the catalog-only browser bundle. */
export function catalogEntries() {
  return Array.from(gamePaths.entries());
}
