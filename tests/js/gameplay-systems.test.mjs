import test from 'node:test';
import assert from 'node:assert/strict';
import { BattleRoyaleSimulation } from '../../src/game/BattleRoyaleSimulation.mjs';

test('match starts with five alive AI opponents and an initialized first-person loadout',()=>{
  const sim=new BattleRoyaleSimulation({botCount:5});
  const snap=sim.start();
  assert.equal(snap.phase,'playing');
  assert.equal(snap.aliveBots,5);
  assert.equal(snap.player.health,100);
  assert.equal(snap.player.ammo,30);
});

test('AI leaves patrol and pursues a nearby player',()=>{
  const sim=new BattleRoyaleSimulation({botCount:1});
  sim.start([{x:20,z:0}]);
  const events=sim.update(.1,{x:0,z:0});
  assert.ok(['pursuit','combat'].includes(sim.bots[0].state));
  assert.ok(sim.bots[0].x<20);
  assert.ok(Array.isArray(events));
});

test('reload transfers only available reserve ammunition',()=>{
  const sim=new BattleRoyaleSimulation({botCount:1});
  sim.start();sim.player.ammo=8;sim.player.reserve=12;
  assert.equal(sim.reload(),12);
  assert.equal(sim.player.ammo,20);
  assert.equal(sim.player.reserve,0);
  assert.equal(sim.reload(),false);
});

test('weapon switching changes weapon and magazine capacity',()=>{
  const sim=new BattleRoyaleSimulation({botCount:1});
  sim.start();
  assert.equal(sim.switchWeapon(),'longview');
  assert.equal(sim.player.ammo,10);
  assert.equal(sim.switchWeapon(),'kestrel');
  assert.equal(sim.player.ammo,30);
});

test('grenade is consumed once and applies radial damage',()=>{
  const sim=new BattleRoyaleSimulation({botCount:1});
  sim.start([{x:2,z:0}]);
  const events=sim.throwGrenade({x:0,z:0},8,100);
  assert.equal(sim.player.grenades,1);
  assert.ok(sim.bots[0].health<100);
  assert.ok(events.some(e=>e.type==='grenade-explosion'));
});

test('last bot elimination produces victory and increments eliminations',()=>{
  const sim=new BattleRoyaleSimulation({botCount:1});
  sim.start([{x:10,z:0}]);
  assert.equal(sim.fireAt(1,120),true);
  assert.equal(sim.phase,'victory');
  assert.equal(sim.player.kills,1);
  assert.equal(sim.snapshot().aliveBots,0);
});

test('player death ends the match in defeat',()=>{
  const sim=new BattleRoyaleSimulation({botCount:1});
  sim.start();
  sim.damagePlayer(100,'test');
  assert.equal(sim.player.health,0);
  assert.equal(sim.phase,'defeat');
});
