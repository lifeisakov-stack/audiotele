// Скриншоты HTML-карточек в PNG: node shoot.js <папка_html> <папка_png>
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [src, out] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 800 }, deviceScaleFactor: 1 });
  for (const f of fs.readdirSync(src).filter(f => f.endsWith('.html')).sort()) {
    await page.goto('file://' + path.resolve(src, f));
    await page.evaluate(() => document.fonts.ready);
    await (await page.$('#card')).screenshot({ path: path.join(out, f.replace(/\.html$/, '.png')) });
  }
  await browser.close();
})();
