import assert from 'node:assert/strict';
import {
  mkdtemp,
  rm
} from 'node:fs/promises';
import {
  resolve
} from 'node:path';
export async function smoke(origins) {
  const {
    chromium
  } = await import(process.env.PLAYWRIGHT_MODULE);
  const profile = await mkdtemp(resolve('.verify-browser-'));
  let browser;
  try {
    browser = await chromium.launchPersistentContext(profile, {
      headless: true,
      executablePath: process.env.BROWSER_EXECUTABLE,
      viewport: {
        width: 1360,
        height: 820
      },
      args: ['--disable-background-networking']
    });
    const page = await browser.newPage(),
      errors = [],
      misses = [];
    page.setDefaultTimeout(12000);
    page.on('pageerror', e => errors.push(e.message));
    page.on('response', r => {
      if (origins.includes(new URL(r.url()).origin) && r.status() >= 400) misses.push(r.status() + ' ' + r
        .url());
    });
    // Remote polar tiles are outside the local deployment under test.
    await page.route('https://gibs.earthdata.nasa.gov/**', r => r.abort());
    for (const [i, base] of origins.entries()) {
      let loads = 0,
        apiCalls = 0;
      const observe = req => {
        if (req.url().includes('/api/')) apiCalls++;
      };
      page.on('request', observe);
      for (const name of ['index', 'samples', 'mags', 'viral', 'fungi', 'plants', 'genes', 'bgcs', 'crisprs',
          'args', 'isolates', 'download', 'contact', '404'
        ]) {
        await page.goto(base + (name === 'index' ? '/' : name === '404' ? '/404.html' : '/subpages/' + name +
          '.html'));
        if (['index', 'samples'].includes(name)) {
          await page.locator('#site-choice option').nth(1).waitFor({
            state: 'attached'
          });
          await page.locator('#site-choice').selectOption('AAB-S01');
          await page.locator('#site-detail a').first().waitFor();
        }
        if (await page.locator('#dataset').count()) {
          for (const id of await page.locator('#dataset option').evaluateAll(xs => xs.map(x => x.value))) {
            await page.locator('#dataset').selectOption(id);
            await page.locator('[data-table="' + id + '"] tbody tr').first().waitFor();
            loads++;
          }
        }
        if (['samples', 'mags', 'viral', 'fungi', 'plants', 'genes', 'bgcs', 'crisprs', 'args', 'isolates'
          ].includes(name)) {
          await page.locator('.plot svg').first().waitFor();
          for (const sel of await page.locator('#charts select').all()) {
            await sel.selectOption({
              index: (await sel.locator('option').count()) - 1
            });
          }
          assert(!await page.getByText('Unable to load this view.', {
            exact: false
          }).count(), name);
        }
        if (name === 'bgcs') {
          const t = page.locator('[data-table="bgcs"]');
          await t.getByRole('combobox', {
            name: 'has antismash preview'
          }).selectOption('true');
          await t.getByText('6 records', {
            exact: true
          }).waitFor();
          await t.getByRole('button', {
            name: 'Preview',
            exact: true
          }).first().click();
          await page.frameLocator('dialog iframe').locator('body').waitFor();
          await page.locator('dialog[open] > button').first().click();
          await t.getByRole('combobox', {
            name: 'has antismash preview'
          }).selectOption('false');
          await t.getByRole('button', {
            name: 'View',
            exact: true
          }).first().click();
          assert.equal(await page.locator('dialog[open] iframe').count(), 0);
          await page.keyboard.press('Escape');
        }
        if (name === 'crisprs') {
          await page.locator('#dataset').selectOption('crisprs');
          await page.locator('[data-table="crisprs"] tbody button').first().click();
          await page.locator('dialog[open] pre').waitFor();
          assert((await page.locator('dialog[open] pre').innerText()).startsWith('>GBcas1\n'));
          const download = page.waitForEvent('download');
          await page.getByRole('button', {name:'Download FASTA'}).click();
          assert.equal((await download).suggestedFilename(), 'GBcas1.fasta');
          await page.keyboard.press('Escape');
        }
      }
      await page.setViewportSize({
        width: 390,
        height: 844
      });
      await page.goto(base + '/');
      await page.locator('#nav-toggle').click();
      await page.locator('#navlinks summary').click();
      await page.locator('#navlinks a[href$="mags.html"]').click();
      await page.locator('[data-table="mags"] tbody').waitFor();
      await page.keyboard.press('Control+k');
      await page.locator('#search input').fill('AAB-S01R1_115');
      await page.locator('#search li a').first().click();
      await page.locator('[data-table="mags"] output').getByText('1 record', {
        exact: true
      }).waitFor();
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 2);
      assert(!overflow, 'Mobile horizontal overflow');
      page.off('request', observe);
      await page.setViewportSize({
        width: 1360,
        height: 820
      });
      assert(i === 0 ? apiCalls > 0 : apiCalls === 0, 'Incorrect mode');
      console.log((i ? 'Static' : 'API') + ' browser: 16 pages, ' + loads + ' dataset views, ' + apiCalls +
        ' API requests');
    }
    assert.deepEqual(errors, []);
    assert.deepEqual(misses, []);
    console.log('Browser: 0 local HTTP errors, 0 uncaught page errors');
  } finally {
    await browser?.close();
    await rm(profile, {
      recursive: true,
      force: true
    });
  }
}
