require('./shoot')('cv.html?q=medium', async (p, shot) => { await p.waitForFunction('window.ready', null, { timeout: 280000 });
 const V = { air: [[-420, 190, 330], [60, 60, 0]], ave: [[-67, 2.2, 130], [-62, 14, -40]], str: [[-90, 2, -1.5], [-300, 12, 0]], plaza: [[52, 5, 66], [-20, 16, 10]], park: [[-125, 9, -160], [40, 2, -320]], bridge: [[560, 40, 160], [900, 40, 60]] }; const only = process.argv.slice(2);
 for (const k in V) { if (only.length && !only.includes(k)) continue; console.log(k, JSON.stringify(await p.evaluate(v => shot(...v), V[k]))); await shot('c_' + k); } });
