import { chromium } from '@playwright/test';
import fs from 'node:fs';
const b = await chromium.launch();
for (const f of process.argv.slice(2)) {
  const svg = fs.readFileSync(f, 'utf8');
  const [, w, h] = svg.match(/width='(\d+)' height='(\d+)'/);
  const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: 2 });
  await p.setContent(`<body style="margin:0">${svg}</body>`);
  await p.screenshot({ path: f.replace(/\.svg$/, '.png') });
}
await b.close();
