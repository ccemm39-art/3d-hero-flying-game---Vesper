require('./play')('medium', async (p, S) => {
 for (const [i, a] of [[0, [.22, 6, 1]], [1, [.22, 10, 1]], [2, [.22, -6, 1]], [3, [2.2, 6, 0]]]) await S('t_' + i, a => { const h = W.hero, s = W.city.solids.filter(s => s.b && Math.abs(s.x0 + 40) < 2 && Math.abs((s.z0 + s.z1) / 2 + 38) < 4).sort((a, c) => c.y1 - a.y1)[0]; h.spawn(s.x0 + a[0], a[2] ? s.par + .02 : s.y1 + .02, (s.z0 + s.z1) / 2 + a[1], -1.5708); run(60); return [s.x0, s.x1, s.z0, s.z1, s.par, s.el, s.ch]; }, a);
});
