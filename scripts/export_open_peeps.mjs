// Export Open Peeps (Pablo Stanley, CC0 1.0) parts from @dicebear/open-peeps as JSON for pptkit's Python composer.
//   npm install @dicebear/core@9 @dicebear/open-peeps@9
//   node scripts/export_open_peeps.mjs <node_modules dir> > open-peeps.json
// Colours stay placeholders (#010203 skin, #040506 clothing, #070809 hair) so pptkit can apply any palette.
import { pathToFileURL } from 'node:url';
import { join } from 'node:path';

const base = join(process.argv[2] || 'node_modules', '@dicebear', 'open-peeps', 'lib');
const { create, meta } = await import(pathToFileURL(join(base, 'index.js')).href);
const parts = await import(pathToFileURL(join(base, 'components', 'index.js')).href);

const colors = { skin: '#010203', clothing: '#040506', headContrast: '#070809' };
const groups = ['head', 'face', 'facialHair', 'mask', 'accessories'];
for (const g of groups) parts[g].__slot__ = () => `{{${g}}}`;  // each part's place in the body template
const prng = { pick: (a) => a[0], bool: () => true, integer: (a) => a, next: () => 0, seed: '', shuffle: (a) => a, string: () => '' };
const options = { skinColor: ['010203'], clothingColor: ['040506'], headContrastColor: ['070809'],
  facialHairProbability: 100, maskProbability: 100, accessoriesProbability: 100 };
for (const g of groups) options[g] = ['__slot__'];
const out = create({ prng, options });
const result = { meta, viewBox: out.attributes.viewBox, template: out.body, parts: {} };
for (const g of groups) {
  result.parts[g] = {};
  for (const [name, fn] of Object.entries(parts[g])) if (name !== '__slot__') result.parts[g][name] = fn({}, colors);
}
process.stdout.write(JSON.stringify(result));
