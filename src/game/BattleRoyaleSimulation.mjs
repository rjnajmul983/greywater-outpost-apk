/**
 * Deterministic offline battle-royale rules. Rendering and physics live in GameApp.
 * Positions are plain {x,z}; the renderer translates them to Three.js world space.
 */
export const DEFAULT_MATCH = Object.freeze({
  botCount: 5, startingHealth: 100, startingAmmo: 30, reserveAmmo: 120,
  zoneStartRadius: 132, zoneEndRadius: 18, zoneDuration: 240,
  zoneDamagePerSecond: 4, matchTimeLimit: 600,
});

const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const distance = (a,b) => Math.hypot(a.x-b.x, a.z-b.z);

export class BattleRoyaleSimulation {
  constructor(options = {}) {
    this.config = { ...DEFAULT_MATCH, ...options };
    this.reset();
  }

  reset() {
    this.time = 0;
    this.phase = 'lobby';
    this.player = {
      health: this.config.startingHealth, alive: true, ammo: this.config.startingAmmo,
      reserve: this.config.reserveAmmo, weapon: 'kestrel', kills: 0,
      grenades: 2, medkits: 1,
    };
    this.zone = { x: 0, z: 0, radius: this.config.zoneStartRadius, phase: 'stable' };
    this.bots = [];
    this.events = [];
    this.nextId = 1;
  }

  start(spawns = []) {
    this.reset();
    this.phase = 'playing';
    const defaults = [
      {x:-45,z:-28},{x:42,z:-35},{x:-38,z:43},{x:48,z:38},{x:5,z:62},
    ];
    const positions = spawns.length ? spawns : defaults;
    this.bots = positions.slice(0,this.config.botCount).map((p,i) => ({
      id: this.nextId++, x:p.x, z:p.z, home:{x:p.x,z:p.z},
      health:100, alive:true, state:'patrol', ammo:30, reserve:90,
      fireCooldown: 1.2 + i*0.13, reloadTimer:0, patrolPhase:i*1.7,
      targetId:null, outsideZone:false,
    }));
    this.events.push({type:'match-start', bots:this.bots.length});
    return this.snapshot();
  }

  update(dt, playerPosition) {
    if (this.phase !== 'playing') return [];
    const step = clamp(Number(dt)||0, 0, 0.1);
    this.time += step;
    this.zone.radius = this.config.zoneStartRadius -
      (this.config.zoneStartRadius-this.config.zoneEndRadius) *
      clamp(this.time/this.config.zoneDuration,0,1);
    this.zone.phase = this.time < 25 ? 'stable' : 'shrinking';

    const out = [];
    for (const bot of this.bots) {
      if (!bot.alive) continue;
      const d = distance(bot, playerPosition);
      const toZone = distance(bot,this.zone);
      bot.outsideZone = toZone > this.zone.radius;
      if (bot.outsideZone) {
        bot.state = 'seek-zone';
        const dx = this.zone.x-bot.x, dz=this.zone.z-bot.z;
        const len=Math.hypot(dx,dz)||1;
        bot.x += dx/len*step*2.4; bot.z += dz/len*step*2.4;
      } else if (d < 34) {
        bot.state = d < 13 ? 'combat' : 'pursuit';
        if (d > 11) {
          const dx=playerPosition.x-bot.x, dz=playerPosition.z-bot.z;
          const len=Math.hypot(dx,dz)||1;
          bot.x += dx/len*step*1.55; bot.z += dz/len*step*1.55;
        }
        bot.fireCooldown -= step;
        if (bot.fireCooldown <= 0 && d < 25) {
          if (bot.ammo > 0) {
            bot.ammo -= 1;
            bot.fireCooldown = 1.05 + ((bot.id*17)%7)*0.07;
            out.push({type:'bot-fire',botId:bot.id,damage:d<12?9:5});
          } else {
            bot.state='reload'; bot.reloadTimer=1.7; bot.ammo=30;
            out.push({type:'bot-reload',botId:bot.id});
          }
        }
      } else {
        bot.state='patrol';
        bot.patrolPhase += step*0.35;
        bot.x = bot.home.x + Math.cos(bot.patrolPhase)*5;
        bot.z = bot.home.z + Math.sin(bot.patrolPhase)*5;
      }
    }

    if (this.time > 25 && Math.floor(this.time)%1===0 && this._zoneDamageClock !== Math.floor(this.time)) {
      this._zoneDamageClock = Math.floor(this.time);
      if (distance(playerPosition,this.zone)>this.zone.radius) {
        out.push({type:'zone-damage',damage:this.config.zoneDamagePerSecond});
      }
      for (const bot of this.bots) {
        if (bot.alive && distance(bot,this.zone)>this.zone.radius+3) {
          bot.health -= this.config.zoneDamagePerSecond;
          if (bot.health<=0) this.eliminateBot(bot.id,'zone',out);
        }
      }
    }

    if (this.bots.every(b=>!b.alive) && this.player.alive) this.phase='victory';
    if (!this.player.alive) this.phase='defeat';
    if (this.time>=this.config.matchTimeLimit && this.phase==='playing') this.phase='defeat';
    this.events.push(...out);
    return out;
  }

  fireAt(botId, damage = 34) {
    if (this.phase!=='playing' || !this.player.alive || this.player.ammo<=0) return false;
    this.player.ammo--;
    const bot=this.bots.find(b=>b.id===botId && b.alive);
    if (!bot) return false;
    bot.health-=damage;
    if (bot.health<=0) {
      const out=[]; this.eliminateBot(botId,'player',out);
      this.player.kills++;
      if (this.bots.every(b=>!b.alive)) this.phase='victory';
      return true;
    }
    return true;
  }

  eliminateBot(botId, cause='unknown', out=[]) {
    const bot=this.bots.find(b=>b.id===botId);
    if (!bot || !bot.alive) return false;
    bot.alive=false; bot.health=0; bot.state='eliminated';
    out.push({type:'bot-eliminated',botId,cause});
    return true;
  }

  reload() {
    if (this.phase!=='playing' || this.player.ammo>=30 || this.player.reserve<=0) return false;
    const need=30-this.player.ammo, load=Math.min(need,this.player.reserve);
    this.player.ammo+=load; this.player.reserve-=load;
    this.events.push({type:'player-reload',loaded:load});
    return load;
  }

  switchWeapon() {
    if (this.phase!=='playing') return false;
    this.player.weapon=this.player.weapon==='kestrel'?'longview':'kestrel';
    this.player.ammo=this.player.weapon==='longview'?10:30;
    this.player.reserve=this.player.weapon==='longview'?40:120;
    this.events.push({type:'weapon-switch',weapon:this.player.weapon});
    return this.player.weapon;
  }

  throwGrenade(position, radius=7, damage=85) {
    if (this.phase!=='playing' || this.player.grenades<=0) return [];
    this.player.grenades--;
    return this.detonateGrenade(position,radius,damage);
  }

  detonateGrenade(position, radius=7, damage=85) {
    if (this.phase!=='playing') return [];
    const out=[];
    for (const bot of this.bots) {
      if (!bot.alive) continue;
      const d=distance(bot,position);
      if (d<=radius) {
        bot.health-=damage*(1-d/radius);
        if (bot.health<=0) this.eliminateBot(bot.id,'grenade',out);
      }
    }
    if (this.bots.every(b=>!b.alive)) this.phase='victory';
    out.push({type:'grenade-explosion',x:position.x,z:position.z,radius});
    this.events.push(...out);
    return out;
  }

  damagePlayer(amount, cause='enemy') {
    if (!this.player.alive || this.phase!=='playing') return false;
    this.player.health=Math.max(0,this.player.health-amount);
    if (this.player.health===0) { this.player.alive=false; this.phase='defeat'; }
    this.events.push({type:'player-damage',amount,cause,health:this.player.health});
    return true;
  }

  healPlayer(amount=50) {
    if (this.phase!=='playing' || !this.player.alive || this.player.medkits<=0 || this.player.health>=100) return false;
    this.player.medkits--;
    this.player.health=Math.min(100,this.player.health+amount);
    return true;
  }

  snapshot() {
    return {
      phase:this.phase,time:this.time,player:{...this.player},
      zone:{...this.zone},
      bots:this.bots.map(b=>({...b,home:{...b.home}})),
      aliveBots:this.bots.filter(b=>b.alive).length,
    };
  }
}
