/* Bug Hunt end to end, run inside the real app (local App Server only): a visitor plays Corner Kettle build 1, points at a wrong
   number, files a report that doesn't hold and one that does, finishes, reads the debrief, then signs up and finds the hunt kept.
   GIVES THE ANSWER AWAY: it reports "standard delivery still costs 4.00 when goods are exactly 50.00". Resolves to {ok, log}. */
(async function () {
  const log = [];
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  async function until(fn, what, ms) {
    const end = Date.now() + (ms || 20000);
    while (Date.now() < end) { try { const v = fn(); if (v) return v; } catch (e) {} await sleep(120); }
    throw new Error('timed out waiting for: ' + what);
  }
  const $ = (s) => document.querySelector(s), $$ = (s) => Array.from(document.querySelectorAll(s));
  const vis = (e) => !!e && e.getClientRects().length > 0;
  const ok = (c, m) => { if (!c) throw new Error('FAILED: ' + m); log.push('ok   ' + m); };
  const button = (t, root) => Array.from((root || document).querySelectorAll('button')).find((b) => vis(b) && b.textContent.trim() === t);
  const press = async (t) => (await until(() => button(t), 'button ' + t)).click();
  function type(input, value) {
    input.focus(); input.value = value;
    input.dispatchEvent(new Event('input', { bubbles: true })); input.dispatchEvent(new Event('change', { bubbles: true }));
  }
  function pick(sel, re) { const o = Array.from(sel.options).find((x) => re.test(x.textContent)); sel.value = o.value; sel.dispatchEvent(new Event('change', { bubbles: true })); }
  const add = async (name) => { const li = $$('.qx-device li').find((l) => l.textContent.includes(name) && button('Add', l)); button('Add', li).click(); await sleep(150); };
  async function report(steps, title, expected) {
    await press('I found something wrong');
    await until(() => $('.qx-pointing'), 'pointing');
    const f = await until(() => $$('.qx-device [data-f]').find((x) => /^Delivery cost/.test(x.getAttribute('data-l') || '')), 'delivery cost');
    f.click();
    await until(() => vis($('.qx-report')), 'report form');
    ok(/4\.00/.test($('.qx-actual b').textContent), 'the report starts with what the app showed: ' + $('.qx-actual b').textContent);
    const box = $$('.qx-report input[type=text]').filter(vis);
    type(box[0], title); type(box[1], expected);
    pick($$('.qx-report select')[0], /deliver/i);
    if (!steps) { await press('Untick all'); await sleep(200); $$('.qx-steps-pick input[type=checkbox]')[0].click(); await sleep(150); }
    await press('Send to the developer');
    await until(() => vis($('.qx-verdict')), 'verdict');
  }
  try {
    localStorage.removeItem('hunt-kettle-1');
    if (location.hash !== '#hunt/kettle/1') window.UI_READY = false;
    location.hash = '#hunt/kettle/1';
    await until(() => window.UI_READY && vis($('.qx-device')), 'the practice app', 40000);
    ok(/0 of 6/.test($('.qx-bar').textContent), 'six planted bugs, none reported');
    await add('Cast iron pot'); await add('Earl Grey'); await add('Earl Grey'); await add('Mint tea');
    const minus = $$('.qx-device li').filter((l) => l.textContent.includes('Mint tea')).map((l) => button('-', l)).find(Boolean);
    minus.click(); await sleep(200);
    await press('Your steps');
    ok(document.querySelectorAll('.qx-stepline').length >= 5, 'every tap is a step');
    await report(false, 'Delivery is wrong', '0.00');
    ok(!$('.qx-verdict.qx-ok'), 'one step alone does not reproduce it: ' + $('.qx-verdict h2').textContent);
    await press('Discard');
    await report(true, 'Standard delivery costs 4.00 when goods are exactly 50.00', '0.00');
    ok($('.qx-verdict.qx-ok') && /1 of 6/.test($('.qx-bar').textContent) && /92 of 100/.test($('.qx-verdict h2').textContent), 'the full steps reproduce it: ' + $('.qx-verdict h2').textContent);
    await press('Finish and see the answers');
    await until(() => button('Finish'), 'finish dialog'); button('Finish').click();
    await until(() => vis($('.qx-result')), 'debrief');
    ok(/caught 1 of 6/.test($('.qx-result h1').textContent) && $$('.qx-bug').length === 6, 'debrief: 1 of 6, all six explained');
    ok($$('.qx-fail').length >= 1, 'the report became a failing test');
    window.HUNT = 'debrief';
    return { ok: true, log };
  } catch (e) { return { ok: false, log: log.concat(String(e && e.message || e)) }; }
})();
