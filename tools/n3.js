// close views: wounds, guard poses, swimming, menu
const G = require('./shoot');
require('./play')('medium', async (p, S) => {
 await S('m_0', () => { });
 await p.setViewportSize({ width: 1273, height: 637 }); await S('m_1', () => { document.querySelector('#home button:nth-of-type(2)')?.click(); const m = [...document.querySelectorAll('#menu section')].filter(e => e.offsetParent); return [m.map(e => [e.id, e.scrollWidth, e.clientWidth]), document.querySelector('#home h1').scrollWidth]; }); await p.setViewportSize({ width: 1012, height: 589 }); await S('m_2', () => { }); await p.evaluate(() => { document.querySelectorAll('#menu section').forEach(s => s.hidden = s.id !== 'home'); });
 await p.evaluate(() => { document.getElementById('play').click(); W.vil.next = 1e9; run(10); window.V3 = W.hero.pos.constructor; const h = W.hero; h.spawn(0, .2, 50, 0); run(60); const r = W.city.update.bind(W.city); window.look = null; W.city.update = (...a) => { if (look) { W.g.camera.position.copy(look[0]); W.g.camera.lookAt(look[1]); W.g.camera.updateMatrixWorld(); W.g.camera.updateProjectionMatrix(); } return r(...a); }; document.querySelectorAll('body > *:not(canvas)').forEach(e => e.style.opacity = 0); window.view = (c, dx, dy, dz) => { look = [c.clone().add(new V3(dx, dy, dz)), c.clone()]; }; });
 await p.evaluate(() => { const h = W.hero; window.L = W.npc.near.filter(n => n.hp > 0 && n.st !== 'off').slice(0, 3); L.forEach((n, i) => { n.ch.pos.set(3 + i * 1.1, .15, 46); n.st = 'idle'; }); });
 await S('c_npc', () => { L.forEach((n, i) => { n.ch.pos.set(3 + i * 1.1, .15, 46); n.ch.yaw = 0; W.npc.bleed(n, n.ch.at('spine2'), new V3(0, 0, 1), [6, 14, 40][i]); n.st = 'stag'; n.t = 9; }); run(4); view(L[1].ch.at('spine2'), 0, .3, 3); });
 await S('c_dead', () => { W.npc.hurt(L[2], 60, new V3(0, 1, -2), 'hero'); run(170); view(L[2].ch.at('spine2'), 1.2, 2, 2.6); return L[2].st; });
 await S('c_hero', () => { const h = W.hero; h.hp = 12; run(30); h.hp = 12; const f = new V3(Math.sin(h.yaw), 0, Math.cos(h.yaw)); view(h.b.at('spine2'), f.x * 2.6 + .7, .3, f.z * 2.6); });
 await S('c_guard', () => { const h = W.hero; h.hp = 100; key('KeyG'); run(30); key('KeyG', 0); const f = new V3(Math.sin(h.yaw), 0, Math.cos(h.yaw)); view(h.b.at('spine2'), f.x * 2.8 + .8, .3, f.z * 2.8); });
 for (const id of ['gridlock', 'pane', 'steamfitter']) { await p.evaluate(async id => { const h = W.hero; if (W.vil.v) { W.vil.v.dispose(); W.vil.v = null; W.vil.fin = 0; } h.god = 1; await W.vil.spawn(id); h.pos.set(0, .2, 50); W.vil.v.pos.set(1, .2, 43); run(56); }, id);
  await S('c_' + id, () => { const v = W.vil.v, h = W.hero; v.pos.set(0, .15, 43); h.pos.set(0, .15, 43 + 3.6 * v.D.scale); v.hp = v.max * .3; v.id === 'pane' && (Math.random = () => .7); v.g = v.defend(); run(16); view(v.b.at('spine2'), 1.8 * v.D.scale, .4, 2.6 * v.D.scale); return v.guarding; }); }
 await S('c_swim', () => { const h = W.hero; W.vil.v.dispose(); W.vil.v = null; h.god = 0; h.pos.set(-650, -2, 40); h.mode = 'walk'; h.cy = 1.9; run(20); key('KeyW'); run(60); view(h.b.at('spine2'), 1.5, 1.6, 3.4); return h.mode; });
 await S('c_tread', () => { const h = W.hero; key('KeyW', 0); run(70); view(h.b.at('head'), -2.4, .9, 2); });
 await S('c_fly', () => { const h = W.hero; h.pos.set(-650, 30, 40); h.mode = 'fly'; key('KeyW'); key('ShiftLeft'); run(50); view(h.b.at('spine2'), 2, 2.4, 1.6); });
}); 
