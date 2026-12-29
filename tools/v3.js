require('./shoot')('view.html?q=medium', async (p, shot) => { await p.waitForFunction('window.ready', null, { timeout: 240000 });
 await p.evaluate(async () => { U.uFogD.value = .0002; await hero('vesper', 0, 'hover'); shot(.5, [-.9, 1.5, 3.4], [0, 1.0, 0], 34); }); await shot('vesper');
 await p.evaluate(async () => { shot(.5, [-.35, 1.75, 1.15], [0, 1.55, 0], 34); }); await shot('vface'); 
 for (const [n, z, h] of [['gridlock', 7, 1.6], ['murmur', 5, 1.1], ['brownout', 4.6, 1.1], ['pane', 5, 1.2], ['steamfitter', 5.6, 1.3]]) { await p.evaluate(async ([n, z, h]) => { for (const k in H) cast.show(k, []); await hero(n, 0, n === 'murmur' ? 'summon' : 'guard'); shot(.9, [-z * .42, h + .3, z], [0, h, 0], 38); }, [n, z, h]); await shot(n); } });
