// Assemble game/www: the page, the code, and only the models the game uses.
import { cp, mkdir, rm, readFile } from 'node:fs/promises';
const here = new URL('./', import.meta.url), out = new URL('www/', here);
await rm(out, { recursive: true, force: true });
await mkdir(new URL('models/', out), { recursive: true });
await cp(new URL('index.html', here), new URL('index.html', out));
await cp(new URL('src/', here), new URL('src/', out), { recursive: true });
const main = await readFile(new URL('src/main.js', here), 'utf8');
const names = main.match(/(ENV|CHR|WPN)_\w+/g);
for (const n of names) await cp(new URL(`../assets/models/${n}.glb`, here), new URL(`models/${n}.glb`, out));
console.log(`Built game/www with ${names.length} models`);
