import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { clone as cloneSkinned } from 'three/addons/utils/SkeletonUtils.js';
import { BattleRoyaleSimulation } from './BattleRoyaleSimulation.mjs';
import { createMobileControls } from './MobileControls.mjs';

const MODEL='/assets/models/';
const FILES={
  operator:'CHR_OperatorA_World_v046_Multiview_Face_Rigged_Candidate.glb',
  arms:'CHR_OperatorA_FP_Arms_v04_Rigged_Candidate.glb',
  kestrel:'WPN_Kestrel_C1_FP_Viewmodel_v04.glb',
  longview:'WPN_Longview_DMR_FP_Viewmodel_v04.glb',
  grenade:'G01_Pulse_Grenade_Prototype.glb',
  house:'ENV_001_Rural_House_Prototype.glb',
  warehouse:'ENV_002_Warehouse_Prototype.glb',
  barracks:'ENV_003_Barracks_Prototype.glb',
  shed:'ENV_004_Supply_Shed_Prototype.glb',
  tower:'ENV_005_Watchtower_Prototype.glb',
  hut:'ENV_006_Roadside_Hut_Prototype.glb',
  road:'ENV_007_Dirt_Road_Straight_Prototype.glb',
  tree:'ENV_009_Woodland_Tree_Prototype.glb',
  bush:'ENV_010_Bush_Grass_Prototype.glb',
  rock:'ENV_011_Rock_Cluster_Prototype.glb',
  fence:'ENV_012_Fence_Straight_Prototype.glb',
  crate:'ENV_013_Loot_Crate_Prototype.glb',
  barrel:'ENV_013_Weathered_Barrel_Prototype.glb',
  stream:'ENV_014_Stream_Bank_Prototype.glb',
};

const $=s=>document.querySelector(s);
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const vec2=(x=0,z=0)=>({x,z});

export class GameApp {
  constructor() {
    this.canvas=$('#game-canvas');
    this.renderer=new THREE.WebGLRenderer({canvas:this.canvas,antialias:true,alpha:false,powerPreference:'high-performance'});
    this.renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.5));
    this.renderer.setSize(innerWidth,innerHeight,false);
    this.renderer.shadowMap.enabled=true;
    this.renderer.shadowMap.type=THREE.PCFSoftShadowMap;
    this.renderer.outputColorSpace=THREE.SRGBColorSpace;
    this.renderer.toneMapping=THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure=1.05;
    this.scene=new THREE.Scene();
    this.scene.background=new THREE.Color(0x9eb4bd);
    this.scene.fog=new THREE.Fog(0x9eb4bd,75,230);
    this.camera=new THREE.PerspectiveCamera(76,innerWidth/innerHeight,0.08,380);
    this.camera.position.set(0,1.68,12);
    this.yaw=0; this.pitch=0; this.player=vec2(0,12);
    this.velocityY=0; this.grounded=true; this.stance='stand';
    this.eyeHeight=1.68; this.isReloading=false; this.reloadTimer=0;
    this.fireCooldown=0; this.grenadeEntities=[]; this.effects=[]; this.aiming=false; this.fpBaseAction=null; this.fpBaseFragment='Idle_WeaponReady'; this.fpActionLock=0;
    this.sim=new BattleRoyaleSimulation();
    this.controls=createMobileControls();
    this.loader=new GLTFLoader();
    this.models={}; this.enemyActors=[]; this.colliders=[];
    this.lastTime=performance.now(); this.running=false; this.started=false;
    this.clock=new THREE.Clock();
    this._setupLights(); this._setupGround(); this._setupZone();
    this._setupEvents(); this._resize();
    this._loadAssets().then(()=>this._assetReady()).catch(e=>this._fatal(e));
    this.animate=this.animate.bind(this);
    requestAnimationFrame(this.animate);
  }

  _setupLights() {
    const hemi=new THREE.HemisphereLight(0xcfe4ee,0x5a5b3f,1.8); this.scene.add(hemi);
    const sun=new THREE.DirectionalLight(0xffedcf,2.2);
    sun.position.set(-55,90,45);sun.castShadow=true;
    sun.shadow.mapSize.set(1024,1024);sun.shadow.camera.left=-100;sun.shadow.camera.right=100;
    sun.shadow.camera.top=100;sun.shadow.camera.bottom=-100;sun.shadow.bias=-0.00015;
    this.scene.add(sun);
  }

  _setupGround() {
    const geo=new THREE.PlaneGeometry(300,300,80,80);
    const pos=geo.attributes.position;
    const colors=[];
    for(let i=0;i<pos.count;i++){
      const x=pos.getX(i), z=pos.getY(i);
      const n=Math.sin(x*.07)*.24+Math.cos(z*.055)*.18+Math.sin((x+z)*.025)*.12;
      pos.setZ(i,n);
      const shade=0.78+0.12*Math.sin(x*.13+z*.09);
      colors.push(0.29*shade,0.34*shade,0.21*shade);
    }
    geo.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));geo.computeVertexNormals();
    geo.rotateX(-Math.PI/2);
    const ground=new THREE.Mesh(geo,new THREE.MeshStandardMaterial({vertexColors:true,roughness:1}));
    ground.receiveShadow=true;ground.name='GreywaterTerrain';this.scene.add(ground);
    // Creek and access roads are low-profile map surfaces, not character stand-ins.
    const creek=new THREE.Mesh(new THREE.PlaneGeometry(9,115),new THREE.MeshStandardMaterial({color:0x527f91,roughness:.3,metalness:.05}));
    creek.rotation.x=-Math.PI/2;creek.position.set(65,.035,-8);this.scene.add(creek);
    const roadMat=new THREE.MeshStandardMaterial({color:0x5b5548,roughness:1});
    for(const [x,z,w,d,rot] of [[0,0,7,150,0],[-38,-8,5,75,.18],[35,4,5,70,-.22],[5,48,5,75,Math.PI/2]]){
      const road=new THREE.Mesh(new THREE.PlaneGeometry(w,d),roadMat);road.rotation.x=-Math.PI/2;road.rotation.z=rot;road.position.set(x,.04,z);this.scene.add(road);
    }
    this._addBoundary();
  }

  _addBoundary(){
    const mat=new THREE.MeshStandardMaterial({color:0x5b6848,roughness:1});
    for(const [x,z,w,d] of [[0,-151,304,2],[0,151,304,2],[-151,0,2,304],[151,0,2,304]]){
      const m=new THREE.Mesh(new THREE.BoxGeometry(w,3,d),mat);m.position.set(x,1.4,z);this.scene.add(m);
    }
  }

  _setupZone(){
    const g=new THREE.RingGeometry(.985,1,96);
    this.zoneRing=new THREE.Mesh(g,new THREE.MeshBasicMaterial({color:0x54d8ff,side:THREE.DoubleSide,transparent:true,opacity:.72}));
    this.zoneRing.rotation.x=-Math.PI/2;this.zoneRing.position.y=.22;this.scene.add(this.zoneRing);
  }

  async _loadAssets(){
    const load=async key=>{
      const gltf=await this.loader.loadAsync(MODEL+FILES[key]);
      this.models[key]=gltf; return gltf;
    };
    this.failedAssets=[];
    const required=['operator','arms','kestrel','longview','grenade'];
    for(let i=0;i<required.length;i++){
      const key=required[i];
      try{await load(key);}catch(error){this.failedAssets.push(key);if(['operator','arms','kestrel'].includes(key))throw new Error(`Required ${key} GLB failed to load: ${error.message}`);}
      $('#loading-label').textContent=`Loading operator and equipment ${i+1}/${required.length}…`;
    }
    const optional=Object.keys(FILES).filter(key=>!required.includes(key));
    for(let i=0;i<optional.length;i+=3){
      const batch=optional.slice(i,i+3);
      const results=await Promise.allSettled(batch.map(load));
      results.forEach((r,j)=>{if(r.status==='rejected')this.failedAssets.push(batch[j]);});
      $('#loading-label').textContent=`Building Greywater Outpost ${Math.min(i+3,optional.length)}/${optional.length}…`;
    }
    this._buildMap();
    this._buildViewmodel();
    this._spawnBots();
  }

  _placeModel(key,position,scale=1,rotation=0,collider=null){
    const src=this.models[key]?.scene;if(!src)return null;
    const obj=src.clone(true);obj.position.set(position.x,position.y||0,position.z);obj.scale.setScalar(scale);obj.rotation.y=rotation;
    obj.traverse(n=>{if(n.isMesh){n.castShadow=true;n.receiveShadow=true;}});
    this.scene.add(obj);
    if(collider)this.colliders.push({x:position.x,z:position.z,rx:collider[0],rz:collider[1]});
    return obj;
  }

  _buildMap(){
    this._placeModel('house',vec2(-30,-24),1,Math.PI/2,[7,5]);
    this._placeModel('warehouse',vec2(31,-24),1,Math.PI/2,[12,9]);
    this._placeModel('barracks',vec2(-35,28),1,0,[9,6]);
    this._placeModel('shed',vec2(18,32),1,.3,[6,5]);
    this._placeModel('tower',vec2(53,44),1,0,[3,3]);
    this._placeModel('hut',vec2(57,-45),1,-.4,[5,4]);
    for(let i=0;i<12;i++){
      const a=i*2.399, r=74+(i%3)*9;
      this._placeModel('tree',vec2(Math.cos(a)*r,Math.sin(a)*r),.9+(i%4)*.08,a);
    }
    for(let i=0;i<14;i++){
      const x=-92+(i*31)%180,z=-78+((i*47)%150);
      this._placeModel(i%3===0?'rock':'bush',vec2(x,z),.8+(i%4)*.12,i*.5);
    }
    for(let i=0;i<8;i++){
      this._placeModel('barrel',vec2(-23+i*6,-10),.85,i*.4);
    }
    this.lootCrates=[vec2(-28,-14),vec2(28,-13),vec2(-30,35),vec2(18,38),vec2(52,-40)];
    this.lootCrates.forEach((p,i)=>this._placeModel('crate',p,.8,i*.7));
  }

  _buildViewmodel(){
    this.viewGroup=new THREE.Group();this.camera.add(this.viewGroup);
    this.viewGroup.position.set(0,-.22,-.45);
    if(this.models.arms){
      this.arms=cloneSkinned(this.models.arms.scene);
      this.arms.scale.setScalar(.48);this.arms.rotation.x=-Math.PI/2;
      this.arms.position.set(-.02,-.32,-.45);this.viewGroup.add(this.arms);
      this.fpMixer=new THREE.AnimationMixer(this.arms);
      const idle=this.models.arms.animations.find(a=>a.name.includes('Idle_WeaponReady'));
      if(idle)this.fpMixer.clipAction(idle).play();
    }
    this.weaponGroup=new THREE.Group();this.weaponGroup.position.set(.19,-.28,-.55);this.viewGroup.add(this.weaponGroup);
    this._equipWeaponModel();
  }

  _equipWeaponModel(){
    if(!this.weaponGroup)return;
    this.weaponGroup.clear();
    const key=this.sim.player.weapon==='longview'?'longview':'kestrel';
    const src=this.models[key]?.scene;
    if(src){
      const model=src.clone(true);model.scale.setScalar(.8);model.rotation.x=-Math.PI/2;
      model.position.set(0,0,0);model.traverse(n=>{if(n.isMesh)n.frustumCulled=false;});
      this.weaponGroup.add(model);
    }
  }

  _spawnBots(){
    this.enemyActors=[];
    const spawns=[vec2(-45,-28),vec2(42,-35),vec2(-38,43),vec2(48,38),vec2(5,62)];
    const snapshot=this.sim.start(spawns);
    snapshot.bots.forEach(bot=>{
      const model=cloneSkinned(this.models.operator.scene);
      model.position.set(bot.x,0,bot.z);model.scale.setScalar(1);
      model.traverse(n=>{if(n.isMesh){n.castShadow=true;n.receiveShadow=true;}});
      const mixer=new THREE.AnimationMixer(model);
      const idle=this.models.operator.animations.find(a=>a.name.includes('Idle_Combat'));
      const action=idle?mixer.clipAction(idle):null;if(action)action.play();
      this.scene.add(model);
      this.enemyActors.push({id:bot.id,root:model,mixer,activeAction:action,dead:false,fireFlash:null});
    });
  }

  _assetReady(){
    $('#loading')?.classList.add('hidden');
    $('#menu')?.classList.remove('hidden');
    const msg=this.failedAssets?.length?`Some optional assets failed: ${this.failedAssets.join(', ')}`:'All required 3D assets loaded.';
    $('#asset-status').textContent=msg;
    $('#start-offline').disabled=false;
  }

  _fatal(err){
    console.error(err);
    $('#loading')?.classList.add('hidden');
    $('#fatal').classList.remove('hidden');
    $('#fatal-message').textContent=String(err?.message||err);
  }

  _setupEvents(){
    $('#start-offline')?.addEventListener('click',()=>this.startMatch());
    $('#restart')?.addEventListener('click',()=>location.reload());
    $('#settings')?.addEventListener('click',()=>$('#settings-panel').classList.toggle('hidden'));
    $('#close-settings')?.addEventListener('click',()=>$('#settings-panel').classList.add('hidden'));
    $('#sensitivity')?.addEventListener('input',e=>this.controls.input.sensitivity=Number(e.target.value));
    $('#online-friends')?.addEventListener('click',()=>this.toast('Online Friends is scaffolded; connect a deployed Cloudflare server before enabling it.'));
    window.addEventListener('resize',()=>this._resize());
    document.addEventListener('visibilitychange',()=>{if(document.hidden)this.controls.input.held.fire=false;});
    document.addEventListener('contextmenu',e=>e.preventDefault());
  }

  _resize(){
    if(!this.renderer)return;
    this.camera.aspect=innerWidth/innerHeight;this.camera.updateProjectionMatrix();
    this.renderer.setSize(innerWidth,innerHeight,false);
    this.renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.5));
  }

  startMatch(){
    if(this.started)return;
    this.started=true;this.running=true;this.sim.start();
    $('#menu').classList.add('hidden');$('#hud').classList.remove('hidden');
    $('#match-banner').textContent='GREYWATER OUTPOST · OFFLINE AI';
    this.toast('Survive. Loot. Stay inside the safe zone.');
    this.updateHud();
  }

  toast(message){
    const el=$('#toast');el.textContent=message;el.classList.remove('hidden');
    clearTimeout(this.toastTimer);this.toastTimer=setTimeout(()=>el.classList.add('hidden'),2200);
  }

  _action(action){
    if(action.type==='reload')this.reload();
    if(action.type==='throw')this.throwGrenade();
    if(action.type==='switch')this.switchWeapon();
    if(action.type==='heal'){if(this.sim.healPlayer())this.toast('Medkit used');}
    if(action.type==='interact')this.pickup();
    if(action.type==='jump' && this.grounded && this.stance!=='prone'){this.velocityY=5.6;this.grounded=false;this._playFp('Jump');}
    if(action.type==='stance'){
      const from=this.stance;this.stance=action.stance;
      const map={crouch:from==='prone'?'Prone_Exit':'Crouch_Enter',prone:'Prone_Enter',stand:from==='prone'?'Prone_Exit':from==='sit'?'Sit_Exit':'Crouch_Exit',sit:'Sit_Enter'};
      this._playFp(map[action.stance]||'Idle_WeaponReady');
      $('#stance-label').textContent=action.stance.toUpperCase();
    }
  }

  reload(){
    if(this.isReloading || this.sim.player.ammo>= (this.sim.player.weapon==='longview'?10:30))return;
    const max=this.sim.player.weapon==='longview'?10:30;
    if(this.sim.player.reserve<=0)return this.toast('No reserve ammunition');
    this.isReloading=true;this.reloadTimer=this.sim.player.weapon==='longview'?2.15:1.8;
    this._playFp(this.sim.player.ammo===0?'Reload_Empty':'Reload_Tactical');
    this.toast('Reloading');
    this.pendingReload=max;
  }

  switchWeapon(){
    if(this.isReloading)return;
    const weapon=this.sim.switchWeapon();if(!weapon)return;
    this._playFp('Weapon_Switch');this._equipWeaponModel();this.toast(weapon==='longview'?'Longview DMR equipped':'Kestrel C1 equipped');
  }

  throwGrenade(){
    if(this.sim.player.grenades<=0)return this.toast('No grenades');
    const dir=new THREE.Vector3();this.camera.getWorldDirection(dir);
    const start=this.camera.position.clone().add(dir.clone().multiplyScalar(.7));
    const velocity=dir.multiplyScalar(13);velocity.y+=4;
    let mesh;
    if(this.models.grenade){mesh=this.models.grenade.scene.clone(true);mesh.scale.setScalar(.22);}
    else mesh=new THREE.Mesh(new THREE.SphereGeometry(.12,12,8),new THREE.MeshStandardMaterial({color:0x65734a}));
    mesh.position.copy(start);this.scene.add(mesh);
    this.grenadeEntities.push({mesh,velocity,life:0});
    this.sim.player.grenades--;
    this._playFp('Grenade_Throw');
    this.updateHud();
  }

  pickup(){
    const nearest=this.lootCrates.map((p,i)=>({p,i,d:Math.hypot(this.player.x-p.x,this.player.z-p.z)})).sort((a,b)=>a.d-b.d)[0];
    if(!nearest||nearest.d>3.5)return this.toast('No loot nearby');
    this.lootCrates.splice(nearest.i,1);
    if(nearest.i%2===0){this.sim.player.reserve+=30;this.toast('Picked up ammunition +30');}
    else {this.sim.player.medkits++;this.toast('Picked up a medkit');}
    this.updateHud();
  }

  _fire(){
    if(this.fireCooldown>0||this.isReloading||this.sim.player.ammo<=0)return;
    this.fireCooldown=this.sim.player.weapon==='longview'?.58:.105;
    const ray=new THREE.Raycaster();ray.setFromCamera(new THREE.Vector2(0,0),this.camera);
    const targets=this.enemyActors.filter(a=>!a.dead).flatMap(a=>{
      const meshes=[];a.root.traverse(n=>{if(n.isMesh)meshes.push(n);});return meshes;
    });
    const hits=ray.intersectObjects(targets,false);
    if(hits.length){
      const target=this.enemyActors.find(a=>{let found=false;a.root.traverse(n=>{if(n===hits[0].object)found=true;});return found;});
      if(target){
        const damage=this.sim.player.weapon==='longview'?78:34;
        this.sim.fireAt(target.id,damage);
        const bot=this.sim.bots.find(b=>b.id===target.id);
        if(bot&&!bot.alive){target.dead=true;this._playBot(target,'A_Fall_Forward');this.toast('Enemy eliminated');}
        else this._playBot(target,'A_Hit_Front');
      }
    }
    this._muzzleFlash();
    this._playFp('Fire_Recoil');
    this.updateHud();
  }

  _playFp(fragment){
    const clip=this.models.arms?.animations.find(a=>a.name.includes(fragment));
    if(clip&&this.fpMixer){
      const durations={Reload_Tactical:1.8,Reload_Empty:2.15,Grenade_Throw:1.15,Weapon_Switch:.72,Fire_Recoil:.22,HitReact:.45,Fall:.9,Jump:.45,Land:.42,Crouch_Enter:.55,Prone_Enter:.9,Prone_Exit:.95,Sit_Enter:.8,Sit_Exit:.8};
      this.fpActionLock=durations[fragment]||.5;
      this.fpMixer.stopAllAction();this.fpBaseAction=null;this.fpBaseFragment='';this.fpMixer.clipAction(clip).reset().play();
    }
  }

  _setFpBase(fragment){
    if(!this.fpMixer || this.fpActionLock>0 || (this.fpBaseFragment===fragment && this.fpBaseAction))return;
    const clip=this.models.arms?.animations.find(a=>a.name.includes(fragment));
    if(!clip)return;
    const next=this.fpMixer.clipAction(clip);next.reset();next.fadeIn(.16).play();
    if(this.fpBaseAction)this.fpBaseAction.fadeOut(.16);
    this.fpBaseAction=next;this.fpBaseFragment=fragment;
  }

  _muzzleFlash(){
    const light=new THREE.PointLight(0xffb75e,4,4);light.position.copy(this.camera.position);
    this.camera.add(light);this.effects.push({object:light,life:.045});
  }

  _playBot(actor,contains){
    const clip=this.models.operator.animations.find(a=>a.name.includes(contains));
    if(!clip)return;
    const next=actor.mixer.clipAction(clip);next.reset();next.setLoop(THREE.LoopOnce,1);next.clampWhenFinished=true;
    actor.activeAction?.fadeOut(.12);next.fadeIn(.12).play();actor.activeAction=next;
  }

  _updateBots(dt,events){
    const snap=this.sim.snapshot();
    for(const actor of this.enemyActors){
      const bot=snap.bots.find(b=>b.id===actor.id);if(!bot)continue;
      if(actor.dead){actor.mixer.update(dt);continue;}
      actor.root.position.set(bot.x,0,bot.z);
      const targetAngle=Math.atan2(this.player.x-bot.x,this.player.z-bot.z);
      if(bot.state==='pursuit'||bot.state==='combat')actor.root.rotation.y=targetAngle;
      const clipName=bot.state==='patrol'?'A_Walk_RifleReady':bot.state==='pursuit'?'A_Jog_RifleReady':bot.state==='seek-zone'?'A_Jog_RifleReady':bot.state==='reload'?'A_Reload_Tactical':bot.state==='combat'?'A_Aim_Rifle':'A_Idle_Combat';
      const clip=this.models.operator.animations.find(a=>a.name.includes(clipName));
      if(clip&&actor.activeAction?.getClip()!==clip){const next=actor.mixer.clipAction(clip);actor.activeAction?.fadeOut(.2);next.reset().fadeIn(.2).play();actor.activeAction=next;}
      actor.mixer.update(dt);
    }
    for(const ev of events){
      if(ev.type==='bot-fire'){
        this.sim.damagePlayer(ev.damage,'enemy fire');
        const shooter=this.enemyActors.find(a=>a.id===ev.botId);if(shooter)this._playBot(shooter,'A_Fire_Recoil');
        this._playFp('HitReact');
        if(!this.sim.player.alive)this._playFp('Fall');
      }
      if(ev.type==='zone-damage')this.sim.damagePlayer(ev.damage,'outside safe zone');
      if(ev.type==='bot-eliminated'){
        const actor=this.enemyActors.find(a=>a.id===ev.botId);if(actor){actor.dead=true;actor.root.visible=true;this._playBot(actor,'A_Fall_Forward');}
      }
    }
  }

  _updateGrenades(dt){
    for(let i=this.grenadeEntities.length-1;i>=0;i--){
      const g=this.grenadeEntities[i];g.life+=dt;g.velocity.y-=9.81*dt;
      g.mesh.position.addScaledVector(g.velocity,dt);
      if(g.mesh.position.y<.15){g.mesh.position.y=.15;g.velocity.y*=-.28;g.velocity.x*=.72;g.velocity.z*=.72;}
      if(g.life>2.2){
        const p={x:g.mesh.position.x,z:g.mesh.position.z};
        const events=this.sim.detonateGrenade(p,8,95);
        this._explosion(g.mesh.position.clone());
        for(const ev of events)if(ev.type==='bot-eliminated'){const a=this.enemyActors.find(x=>x.id===ev.botId);if(a){a.dead=true;this._playBot(a,'A_Fall_Forward');}}
        this.scene.remove(g.mesh);this.grenadeEntities.splice(i,1);
      }
    }
  }

  _explosion(position){
    const mesh=new THREE.Mesh(new THREE.SphereGeometry(1,16,12),new THREE.MeshBasicMaterial({color:0xff9d45,transparent:true,opacity:.7}));
    mesh.position.copy(position);this.scene.add(mesh);this.effects.push({object:mesh,life:.32,scale:true});
  }

  _updateEffects(dt){
    for(let i=this.effects.length-1;i>=0;i--){
      const e=this.effects[i];e.life-=dt;
      if(e.scale)e.object.scale.multiplyScalar(1+dt*5);
      if(e.object.material?.opacity!==undefined)e.object.material.opacity=Math.max(0,e.life*2);
      if(e.life<=0){e.object.parent?.remove(e.object);this.effects.splice(i,1);}
    }
  }

  _movePlayer(dt){
    const input=this.controls.input;
    this.yaw-=input.lookX*.0024;this.pitch=clamp(this.pitch-input.lookY*.0022,-1.25,1.25);
    input.lookX=0;input.lookY=0;
    this.camera.rotation.order='YXZ';this.camera.rotation.y=this.yaw;this.camera.rotation.x=this.pitch;
    const forward=new THREE.Vector3(-Math.sin(this.yaw),0,-Math.cos(this.yaw));
    const right=new THREE.Vector3(Math.cos(this.yaw),0,-Math.sin(this.yaw));
    let speed=input.held.sprint?7.1:4.2;
    if(this.stance==='crouch')speed=2.2;if(this.stance==='prone')speed=1.05;if(this.stance==='sit')speed=0;
    const move=right.multiplyScalar(input.moveX).add(forward.multiplyScalar(input.moveY));
    if(move.lengthSq()>1)move.normalize();
    const moving=move.lengthSq()>.01;
    const fpState=this.stance==='sit'?'Sit_Idle':this.stance==='prone'?(moving?'Prone_Crawl':'Idle_WeaponReady'):
      this.stance==='crouch'?(moving?'Crouch_Walk':'Idle_WeaponReady'):
      input.held.sprint&&moving?'Sprint_Sway':moving?'Walk_Sway':'Idle_WeaponReady';
    this._setFpBase(fpState);
    const nextX=this.player.x+move.x*speed*dt,nextZ=this.player.z+move.z*speed*dt;
    if(Math.abs(nextX)<146&&!this._blocked(nextX,this.player.z))this.player.x=nextX;
    if(Math.abs(nextZ)<146&&!this._blocked(this.player.x,nextZ))this.player.z=nextZ;
    if(!this.grounded){this.velocityY-=15*dt;this.eyeHeight+=this.velocityY*dt;if(this.eyeHeight<=1.68){this.eyeHeight=1.68;this.velocityY=0;this.grounded=true;this._playFp('Land');}}
    const targetHeight=this.stance==='prone'?.48:this.stance==='crouch'?1.05:this.stance==='sit'?.82:this.eyeHeight;
    this.camera.position.set(this.player.x,THREE.MathUtils.lerp(this.camera.position.y,targetHeight,Math.min(1,dt*10)),this.player.z);
    const bob=move.lengthSq()>.01?Math.sin(performance.now()*.012)*(input.held.sprint?.032:.016):0;
    this.camera.position.y+=bob;
    this.aiming=input.held.aim;
    const desiredFov=this.aiming?(this.sim.player.weapon==='longview'?34:48):76;
    this.camera.fov=THREE.MathUtils.lerp(this.camera.fov,desiredFov,Math.min(1,dt*12));this.camera.updateProjectionMatrix();
    if(this.viewGroup){
      const viewY=this.aiming?-.17:this.stance==='prone'?.02:this.stance==='crouch'?.13:this.stance==='sit'?.08:-.22;
      this.viewGroup.position.y=THREE.MathUtils.lerp(this.viewGroup.position.y,viewY,dt*6);
      this.viewGroup.position.x=THREE.MathUtils.lerp(this.viewGroup.position.x,this.aiming?.05:0,dt*8);
    }
  }

  _blocked(x,z){
    return this.colliders.some(c=>Math.abs(x-c.x)<c.rx+0.7&&Math.abs(z-c.z)<c.rz+0.7);
  }

  updateHud(){
    const p=this.sim.player;
    $('#health-fill').style.width=`${p.health}%`;
    $('#health-value').textContent=Math.ceil(p.health);
    $('#ammo-value').textContent=`${p.ammo} / ${p.reserve}`;
    $('#grenade-value').textContent=p.grenades;
    $('#medkit-value').textContent=p.medkits;
    $('#alive-value').textContent=`${this.sim.snapshot().aliveBots+1} ALIVE`;
    $('#kill-value').textContent=p.kills;
    $('#weapon-name').textContent=p.weapon==='longview'?'LONGVIEW DMR':'KESTREL C1';
    $('#stance-label').textContent=this.stance.toUpperCase();
  }

  _drawMinimap(){
    const c=$('#minimap'),ctx=c.getContext('2d');ctx.clearRect(0,0,c.width,c.height);
    ctx.fillStyle='#1c2a25';ctx.beginPath();ctx.arc(64,64,61,0,Math.PI*2);ctx.fill();
    const s=112/300, snap=this.sim.snapshot();
    ctx.strokeStyle='#65d9f5';ctx.lineWidth=1.5;ctx.beginPath();ctx.arc(64,64,snap.zone.radius*s,0,Math.PI*2);ctx.stroke();
    for(const b of snap.bots){if(!b.alive)continue;ctx.fillStyle='#f16c62';ctx.fillRect(64+b.x*s-2,64+b.z*s-2,4,4);}
    ctx.fillStyle='#ffffff';ctx.beginPath();ctx.arc(64+this.player.x*s,64+this.player.z*s,3,0,Math.PI*2);ctx.fill();
  }

  _finishIfNeeded(){
    if(this.sim.phase!=='victory'&&this.sim.phase!=='defeat')return;
    this.running=false;$('#result-title').textContent=this.sim.phase==='victory'?'VICTORY':'ELIMINATED';
    $('#result-subtitle').textContent=this.sim.phase==='victory'?'You are the last operator standing.':`You survived ${Math.floor(this.sim.time)} seconds.`;
    $('#result-kills').textContent=`${this.sim.player.kills} ELIMINATIONS`;
    $('#result').classList.remove('hidden');
  }

  animate(now){
    requestAnimationFrame(this.animate);
    const dt=Math.min((now-this.lastTime)/1000,.05);this.lastTime=now;
    if(this.running){
      this.fpActionLock=Math.max(0,this.fpActionLock-dt);
      this._movePlayer(dt);
      for(const a of this.controls.consume())this._action(a);
      if(this.controls.input.held.fire)this._fire();
      this.fireCooldown=Math.max(0,this.fireCooldown-dt);
      if(this.isReloading){this.reloadTimer-=dt;if(this.reloadTimer<=0){this.isReloading=false;const max=this.sim.player.weapon==='longview'?10:30;const need=max-this.sim.player.ammo;const load=Math.min(need,this.sim.player.reserve);this.sim.player.ammo+=load;this.sim.player.reserve-=load;}}
      if(this.fpMixer)this.fpMixer.update(dt);
      this._updateGrenades(dt);
      const events=this.sim.update(dt,this.player);
      this._updateBots(dt,events);
      this._updateEffects(dt);
      this.zoneRing.scale.setScalar(this.sim.zone.radius);
      this._drawMinimap();this.updateHud();this._finishIfNeeded();
    }
    this.renderer.render(this.scene,this.camera);
  }
}
