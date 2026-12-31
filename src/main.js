import { GameApp } from './game/GameApp.js';
import { downloadOfflinePack } from './game/OfflinePack.mjs';
const rotate=()=>document.querySelector('#rotate').classList.toggle('hidden',innerWidth>=innerHeight);
rotate();window.addEventListener('resize',rotate);
if('serviceWorker' in navigator)window.addEventListener('load',()=>navigator.serviceWorker.register('/sw.js').catch(console.warn));
let deferredInstall=null;
window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();deferredInstall=e;document.querySelector('#install-app').classList.remove('hidden');});
document.querySelector('#install-app').addEventListener('click',async()=>{if(!deferredInstall)return;deferredInstall.prompt();await deferredInstall.userChoice;deferredInstall=null;});
document.querySelector('#download-pack').addEventListener('click',async()=>{const b=document.querySelector('#download-pack'),s=document.querySelector('#pack-status');b.disabled=true;try{const r=await downloadOfflinePack((done,total)=>s.textContent=`Caching offline assets: ${done}/${total}`);s.textContent=`Offline pack cached (${(r.estimatedBytes/1e6).toFixed(1)} MB).`; }catch(e){s.textContent=`Offline pack not cached: ${e.message}`;}finally{b.disabled=false;}});
document.querySelector('#sensitivity').addEventListener('input',e=>document.querySelector('#sensitivity-value').textContent=`${Number(e.target.value).toFixed(1)}×`);
try{window.GWO_GAME=new GameApp();}catch(e){console.error(e);document.querySelector('#loading').classList.add('hidden');document.querySelector('#fatal').classList.remove('hidden');document.querySelector('#fatal-message').textContent=e.message;}
