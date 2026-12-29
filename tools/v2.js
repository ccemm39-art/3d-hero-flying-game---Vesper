require('./shoot')('view.html?q=medium', async (p, shot) => { await p.waitForFunction('window.ready', null, { timeout: 240000 });
 await p.evaluate(() => { crowd('idle', 24, .8); U.uFogD.value = .0002; shot(.5, [1.2, 1.6, 2.6], [.3, 1.5, 0], 30); }); await shot('faces');
 await p.evaluate(async () => { ppl.forEach(x => x.ch.pos.z -= 500); await hero('vesper', 0, 'hover'); shot(.5, [-.9, 1.5, 3.4], [0, 1.0, 0], 34); }); await shot('vesper');
 await p.evaluate(async () => { shot(.5, [-.35, 1.75, 1.15], [0, 1.55, 0], 34); }); await shot('vface'); 
 await p.evaluate(async () => { shot(.5, [1.6, 1.3, -3.0], [0, 1.0, 0], 34); }); await shot('vback'); });
