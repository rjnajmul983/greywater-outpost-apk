export function createMobileControls(root = document) {
  const input = {
    moveX:0, moveY:0, lookX:0, lookY:0,
    held:{fire:false,aim:false,sprint:false},
    actions:[], sensitivity:1,
  };
  const stick = root.querySelector('#move-stick');
  const knob = root.querySelector('#move-knob');
  const look = root.querySelector('#look-zone');
  let stickId=null, lookId=null, stickCenter={x:0,y:0}, lookLast={x:0,y:0};

  const setStick = (x,y) => {
    const dx=x-stickCenter.x, dy=y-stickCenter.y, max=48;
    const len=Math.hypot(dx,dy)||1, scale=Math.min(1,max/len);
    const sx=dx*scale, sy=dy*scale;
    input.moveX=sx/max; input.moveY=-sy/max;
    knob.style.transform=`translate(${sx}px, ${sy}px)`;
  };
  stick?.addEventListener('pointerdown', e=>{
    e.preventDefault(); stickId=e.pointerId; stick.setPointerCapture(stickId);
    const r=stick.getBoundingClientRect(); stickCenter={x:r.left+r.width/2,y:r.top+r.height/2};
    setStick(e.clientX,e.clientY);
  });
  stick?.addEventListener('pointermove', e=>{if(e.pointerId===stickId)setStick(e.clientX,e.clientY);});
  const releaseStick=e=>{
    if(stickId!==null && (!e || e.pointerId===stickId)){
      stickId=null;input.moveX=0;input.moveY=0;knob.style.transform='translate(0px, 0px)';
    }
  };
  stick?.addEventListener('pointerup',releaseStick);
  stick?.addEventListener('pointercancel',releaseStick);
  look?.addEventListener('pointerdown',e=>{
    if(e.target.closest('button')) return;
    lookId=e.pointerId; look.setPointerCapture(lookId);lookLast={x:e.clientX,y:e.clientY};
  });
  look?.addEventListener('pointermove',e=>{
    if(e.pointerId!==lookId)return;
    input.lookX+=(e.clientX-lookLast.x)*input.sensitivity;
    input.lookY+=(e.clientY-lookLast.y)*input.sensitivity;
    lookLast={x:e.clientX,y:e.clientY};
  });
  const releaseLook=e=>{if(lookId!==null && (!e || e.pointerId===lookId))lookId=null;};
  look?.addEventListener('pointerup',releaseLook);look?.addEventListener('pointercancel',releaseLook);

  root.querySelectorAll('[data-action]').forEach(button=>{
    const action=button.dataset.action;
    const down=e=>{
      e.preventDefault();
      if(['fire','aim','sprint'].includes(action)){input.held[action]=true;return;}
      if(action==='crouch'){input.actions.push({type:'stance',stance:'crouch'});return;}
      if(action==='prone'){input.actions.push({type:'stance',stance:'prone'});return;}
      if(action==='stand'){input.actions.push({type:'stance',stance:'stand'});return;}
      if(action==='sit'){input.actions.push({type:'stance',stance:'sit'});return;}
      input.actions.push({type:action});
    };
    const up=e=>{if(['fire','aim','sprint'].includes(action))input.held[action]=false;};
    button.addEventListener('pointerdown',down);
    button.addEventListener('pointerup',up);
    button.addEventListener('pointercancel',up);
    button.addEventListener('pointerleave',up);
  });
  const consume = () => input.actions.splice(0);
  return {input,consume};
}
