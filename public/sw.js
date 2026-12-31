const SHELL='gwo-shell-v050',ASSETS='gwo-assets-v050';
self.addEventListener('install',event=>event.waitUntil((async()=>{
  const cache=await caches.open(SHELL);
  const response=await fetch('/');
  await cache.put('/',response.clone());
  const html=await response.text();
  const files=['/manifest.webmanifest','/icon.svg',...Array.from(html.matchAll(/(?:src|href)=["']([^"']+\.(?:js|css))["']/g),m=>m[1])];
  for(const file of files){try{const r=await fetch(file);if(r.ok)await cache.put(file,r);}catch{}}
  await self.skipWaiting();
})()));
self.addEventListener('activate',event=>event.waitUntil((async()=>{
  for(const key of await caches.keys())if(![SHELL,ASSETS].includes(key))await caches.delete(key);
  await self.clients.claim();
})()));
self.addEventListener('fetch',event=>{
  const url=new URL(event.request.url);
  if(url.origin!==location.origin||event.request.method!=='GET')return;
  if(url.pathname.startsWith('/assets/models/')){
    event.respondWith((async()=>{const c=await caches.open(ASSETS),hit=await c.match(event.request);if(hit)return hit;const r=await fetch(event.request);if(r.ok)await c.put(event.request,r.clone());return r;})());return;
  }
  if(url.pathname.startsWith('/assets/')||url.pathname.startsWith('/src/')){
    event.respondWith((async()=>{const c=await caches.open(SHELL),hit=await c.match(event.request);if(hit)return hit;const r=await fetch(event.request);if(r.ok)await c.put(event.request,r.clone());return r;})());return;
  }
  if(event.request.mode==='navigate')event.respondWith(caches.open(SHELL).then(async c=>(await c.match('/'))||fetch(event.request)));
});
