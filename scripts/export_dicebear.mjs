// Export a DiceBear avatar style (template, parts, defaults) as JSON for pptkit's Python composer.
//   npm install @dicebear/core@9 @dicebear/notionists@9 @dicebear/lorelei@9
//   node scripts/export_dicebear.mjs <node_modules dir> notionists > notionists.json
// Used for notionists (Zoish, CC0 1.0) and lorelei (Lisa Wischofsky, CC0 1.0); DiceBear code is MIT.
// Slots stay as {{group}} (nested ones too) and colours as #C0FFxx placeholders, so pptkit picks parts per name.
import { pathToFileURL } from 'node:url';
import { join } from 'node:path';

const style = process.argv[3];
const base = join(process.argv[2] || 'node_modules', '@dicebear', style, 'lib');
const { create, meta, schema } = await import(pathToFileURL(join(base, 'index.js')).href);
const parts = await import(pathToFileURL(join(base, 'components', 'index.js')).href);

const groups = Object.keys(parts);
const props = schema.properties;
const colorKeys = Object.keys(props).filter(k => k.endsWith('Color') && k !== 'backgroundColor');
const placeholder = Object.fromEntries(colorKeys.map((k, i) => [k.slice(0, -5), '#C0FF' + String(i + 10).padStart(2, '0')]));
const slot = new Proxy({}, { get: (_, g) => ({ name: '__slot__', value: () => `{{${String(g)}}}` }) });

// the body template: every group a slot, every optional group switched on
const options = {};
for (const g of groups) { parts[g].__slot__ = () => `{{${g}}}`; options[g] = ['__slot__']; }
for (const k of Object.keys(props)) if (k.endsWith('Probability')) options[k] = 100;
for (const k of colorKeys) options[k] = [placeholder[k.slice(0, -5)].slice(1)];
const prng = { pick: (a) => a[0], bool: () => true, integer: (a) => a, next: () => 0, seed: '', shuffle: (a) => a, string: () => '' };
const out = create({ prng, options });

const result = { meta, viewBox: out.attributes.viewBox, template: out.body, parts: {}, defaults: {}, probability: {}, colors: {} };
for (const g of groups) {
  result.parts[g] = {};
  for (const [name, fn] of Object.entries(parts[g])) if (name !== '__slot__') result.parts[g][name] = fn(slot, placeholder);
  if (props[g]) result.defaults[g] = props[g].default;
  if (props[g + 'Probability']) result.probability[g] = props[g + 'Probability'].default;
}
for (const k of colorKeys) result.colors[k.slice(0, -5)] = { placeholder: placeholder[k.slice(0, -5)], default: props[k].default };
process.stdout.write(JSON.stringify(result));
