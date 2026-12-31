/**
 * Adapter between CharacterAnimationController and Three.js AnimationMixer.
 * Pass a THREE namespace, an AnimationMixer, the skinned root and GLTF clips.
 * Upper-body / first-person overlays are track-filtered and converted to additive
 * clips when AnimationUtils.makeClipAdditive is available.
 */


// Compatibility bridge: the controller keeps stable logical clip IDs while the
// v0.4 GLBs use explicit production-candidate names. Missing aliases are never
// silently fabricated; getClip still throws if the mapped GLB clip is absent.
const CLIP_ALIASES = Object.freeze({
  World_ArmedIdle_Candidate: 'A_Idle_Combat_v04',
  World_Walk_Candidate: 'A_Walk_RifleReady_v04',
  World_Jog_Candidate: 'A_Jog_RifleReady_v04',
  World_Sprint_Candidate: 'A_Sprint_RifleReady_v04',
  World_Backpedal_Candidate: 'A_Walk_Backpedal_v04',
  World_StrafeLeft_Candidate: 'A_Walk_StrafeLeft_v04',
  World_StrafeRight_Candidate: 'A_Walk_StrafeRight_v04',
  World_CrouchIdle_Candidate: 'A_Crouch_Idle_v04',
  World_CrouchWalk_Candidate: 'A_Crouch_Walk_v04',
  World_ProneIdle_Candidate: 'A_Prone_Idle_v04',
  World_ProneCrawl_Candidate: 'A_Prone_Crawl_v04',
  World_SitIdle_Candidate: 'A_Sit_Idle_v04',
  World_Jump_Candidate: 'A_Jump_Air_v04',
  World_Fall_Candidate: 'A_Fall_Forward_v04',
  World_Land_Candidate: 'A_Land_v04',
  World_HitReact_Candidate: 'A_Hit_Front_v04',
  World_GetUp_Candidate: 'A_GetUp_Front_v04',
  World_Throw_Candidate: 'A_Grenade_Throw_v04',
  World_Reload_Candidate: 'A_Reload_Tactical_v04',
  World_ReloadEmpty_Candidate: 'A_Reload_Empty_v04',
  World_Switch_Candidate: 'A_Weapon_Switch_v04',
  World_Heal_Candidate: 'A_Heal_v04',
  World_Interact_Candidate: 'A_Interact_v04',
  World_Fire_Candidate: 'A_Fire_Recoil_v04',
  World_CrouchEnter_Candidate: 'A_Crouch_Enter_v04',
  World_CrouchExit_Candidate: 'A_Crouch_Exit_v04',
  World_ProneEnter_Candidate: 'A_Prone_Enter_v04',
  World_ProneExit_Candidate: 'A_Prone_Exit_v04',
  World_SitEnter_Candidate: 'A_Sit_Enter_v04',
  World_SitExit_Candidate: 'A_Sit_Exit_v04',
  World_FallForward_Candidate: 'A_Fall_Forward_v04',
  World_FallBackward_Candidate: 'A_Fall_Backward_v04',
  World_FallLeft_Candidate: 'A_Fall_Left_v04',
  World_FallRight_Candidate: 'A_Fall_Right_v04',
  World_GetUpFront_Candidate: 'A_GetUp_Front_v04',
  World_GetUpBack_Candidate: 'A_GetUp_Back_v04',
  FP_Idle_Candidate: 'FP_Idle_WeaponReady_v04',
  FP_Walk_Candidate: 'FP_Walk_Sway_v04',
  FP_Backpedal_Candidate: 'FP_Backpedal_Sway_v04',
  FP_StrafeLeft_Candidate: 'FP_StrafeLeft_Sway_v04',
  FP_StrafeRight_Candidate: 'FP_StrafeRight_Sway_v04',
  FP_Jog_Candidate: 'FP_Jog_Sway_v04',
  FP_Sprint_Candidate: 'FP_Sprint_Sway_v04',
  FP_CrouchIdle_Candidate: 'FP_Idle_WeaponReady_v04',
  FP_CrouchWalk_Candidate: 'FP_Crouch_Walk_v04',
  FP_ProneIdle_Candidate: 'FP_Idle_WeaponReady_v04',
  FP_ProneCrawl_Candidate: 'FP_Prone_Crawl_v04',
  FP_SitIdle_Candidate: 'FP_Idle_WeaponReady_v04',
  FP_Jump_Candidate: 'FP_Jump_v04',
  FP_Fall_Candidate: 'FP_Fall_v04',
  FP_Land_Candidate: 'FP_Land_v04',
  FP_HitReact_Candidate: 'FP_HitReact_v04',
  FP_GetUp_Candidate: 'FP_GetUp_v04',
  FP_Throw_Candidate: 'FP_Grenade_Throw_v04',
  FP_Reload_Candidate: 'FP_Reload_Tactical_v04',
  FP_ReloadEmpty_Candidate: 'FP_Reload_Empty_v04',
  FP_Switch_Candidate: 'FP_Weapon_Switch_v04',
  FP_Heal_Candidate: 'FP_Heal_v04',
  FP_Interact_Candidate: 'FP_Interact_v04',
  FP_Fire_Candidate: 'FP_Fire_Recoil_v04',
  FP_CrouchEnter_Candidate: 'FP_Crouch_Enter_v04',
  FP_CrouchExit_Candidate: 'FP_Crouch_Exit_v04',
  FP_ProneEnter_Candidate: 'FP_Prone_Enter_v04',
  FP_ProneExit_Candidate: 'FP_Prone_Exit_v04',
  FP_SitEnter_Candidate: 'FP_Sit_Enter_v04',
  FP_SitExit_Candidate: 'FP_Sit_Exit_v04',
  FP_FallForward_Candidate: 'FP_Fall_v04',
  FP_FallBackward_Candidate: 'FP_Fall_v04',
  FP_FallLeft_Candidate: 'FP_Fall_v04',
  FP_FallRight_Candidate: 'FP_Fall_v04',
  FP_GetUpFront_Candidate: 'FP_GetUp_v04',
  FP_GetUpBack_Candidate: 'FP_GetUp_v04',
});

const MASKS = {
  'upper-body': /spine|chest|neck|head|shoulder|upperarm|forearm|hand|finger|thumb|weapon|pelvis/i,
  'arms-and-weapon': /fp_root|upperarm|forearm|hand|finger|thumb|weapon|sight|magazine|bolt/i,
  'full-body-camera': /fp_root|upperarm|forearm|hand|finger|thumb|weapon/i,
};

export const ANIMATION_CLIP_ALIASES = CLIP_ALIASES;

export class ThreeMixerAdapter {
  constructor({ THREE, mixer, root, clips = [], onParameters = null }) {
    if (!THREE || !mixer || !root) throw new Error('THREE, mixer and root are required');
    this.THREE = THREE;
    this.mixer = mixer;
    this.root = root;
    this.clips = new Map(clips.map(clip => [clip.name, clip]));
    this.actions = new Map();
    this.baseName = null;
    this.baseAction = null;
    this.transitionName = null;
    this.transitionAction = null;
    this.transitionInstanceId = null;
    this.overlayName = null;
    this.overlayAction = null;
    this.overlayMask = null;
    this.overlayInstanceId = null;
    this.blendActions = new Map();
    this.blendWeights = new Map();
    this.blendBaseWeight = 1;
    this.parameters = {};
    this.onParameters = typeof onParameters === 'function' ? onParameters : () => {};
  }

  getClip(name) {
    if (!name) return null;
    const direct = this.clips.get(name);
    if (direct) return direct;
    const resolvedName = CLIP_ALIASES[name];
    const resolved = resolvedName ? this.clips.get(resolvedName) : null;
    if (!resolved) throw new Error(`Animation clip not found: ${name}${resolvedName ? ` (mapped to ${resolvedName})` : ''}`);
    return resolved;
  }

  actionFor(clip, cacheKey = clip.name) {
    if (this.actions.has(cacheKey)) return this.actions.get(cacheKey);
    const action = this.mixer.clipAction(clip, this.root);
    this.actions.set(cacheKey, action);
    return action;
  }

  setBase(name, { fade = 0.18, loop = true } = {}) {
    if (!name || name === this.baseName) return;
    const clip = this.getClip(name);
    const next = this.actionFor(clip, `base:${name}`);
    const old = this.baseAction;
    next.reset?.();
    next.enabled = true;
    next.setLoop?.(loop ? this.THREE.LoopRepeat : this.THREE.LoopOnce, loop ? Infinity : 1);
    next.clampWhenFinished = !loop;
    next.setEffectiveWeight?.(1);
    next.fadeIn?.(fade);
    next.play?.();
    if (old && old !== next) old.fadeOut?.(fade);
    this.baseName = name;
    this.baseAction = next;
    this.applyLayerWeights();
  }

  setTransition(name, { fade = 0.12, weight = 0, instanceId = null } = {}) {
    if (!name) {
      if (this.transitionAction) this.transitionAction.fadeOut?.(fade);
      this.transitionName = null;
      this.transitionAction = null;
      this.transitionInstanceId = null;
      this.applyLayerWeights();
      return;
    }
    if (name !== this.transitionName || instanceId !== this.transitionInstanceId) {
      const clip = this.getClip(name);
      const next = this.actionFor(clip, `transition:${name}`);
      this.transitionAction?.fadeOut?.(fade);
      next.reset?.();
      next.enabled = true;
      next.setLoop?.(this.THREE.LoopOnce, 1);
      next.clampWhenFinished = true;
      next.play?.();
      this.transitionName = name;
      this.transitionAction = next;
      this.transitionInstanceId = instanceId;
    }
    this.transitionWeight = Math.max(0, Math.min(1, weight));
    this.applyLayerWeights();
  }

  makeMaskedClip(source, mask) {
    if (mask === 'full-body') return source;
    const matcher = MASKS[mask];
    if (!matcher) throw new Error(`Unknown animation mask: ${mask}`);
    const filtered = source.clone();
    filtered.tracks = source.tracks.filter(track => matcher.test(track.name));
    if (!filtered.tracks.length) throw new Error(`No tracks match ${mask} in ${source.name}`);
    if (this.THREE.AnimationUtils?.makeClipAdditive && this.THREE.AdditiveAnimationBlendMode !== undefined) {
      this.THREE.AnimationUtils.makeClipAdditive(filtered);
      filtered.blendMode = this.THREE.AdditiveAnimationBlendMode;
    }
    return filtered;
  }

  setOverlay(name, { fade = 0.08, weight = 0, mask = 'upper-body', instanceId = null } = {}) {
    weight = Math.max(0, Math.min(1, weight));
    if (!name || weight <= 0) {
      if (this.overlayAction) this.overlayAction.fadeOut?.(fade);
      this.overlayName = null;
      this.overlayAction = null;
      this.overlayMask = null;
      this.overlayInstanceId = null;
      this.overlayWeight = 0;
      this.applyLayerWeights();
      return;
    }
    if (name !== this.overlayName || mask !== this.overlayMask || instanceId !== this.overlayInstanceId) {
      const source = this.getClip(name);
      const clip = this.makeMaskedClip(source, mask);
      const key = `overlay:${name}:${mask}`;
      const next = this.actionFor(clip, key);
      this.overlayAction?.fadeOut?.(fade);
      next.reset?.();
      next.enabled = true;
      next.setLoop?.(this.THREE.LoopOnce, 1);
      next.clampWhenFinished = false;
      next.play?.();
      this.overlayName = name;
      this.overlayMask = mask;
      this.overlayInstanceId = instanceId;
      this.overlayAction = next;
    }
    this.overlayWeight = weight;
    this.applyLayerWeights();
  }

  setParameters(parameters) {
    this.parameters = { ...parameters };
    this.applyBlendTree(parameters.blendClips ?? []);
    this.onParameters(this.parameters);
  }

  applyBlendTree(entries) {
    const normalized = Array.isArray(entries) ? entries.filter(x => x && x.clip && x.weight > 0.001) : [];
    const desired = new Set(normalized.map(x => x.clip));
    for (const [name, action] of this.blendActions) {
      if (!desired.has(name)) { action.setEffectiveWeight?.(0); action.stop?.(); this.blendActions.delete(name); this.blendWeights.delete(name); }
    }
    this.blendBaseWeight = normalized.length ? 0 : 1;
    for (const entry of normalized) {
      const weight = Math.max(0, Math.min(1, entry.weight));
      this.blendWeights.set(entry.clip, weight);
      if (entry.clip === this.baseName) { this.blendBaseWeight = weight; continue; }
      let action = this.blendActions.get(entry.clip);
      if (!action) {
        const clip = this.getClip(entry.clip);
        action = this.actionFor(clip, `blend:${entry.clip}`);
        action.reset?.(); action.enabled = true;
        action.setLoop?.(this.THREE.LoopRepeat, Infinity);
        action.clampWhenFinished = false; action.play?.();
        this.blendActions.set(entry.clip, action);
      }
      action.setEffectiveWeight?.(weight);
    }
    this.applyLayerWeights();
  }

  applyLayerWeights() {
    const transitionWeight = this.transitionAction ? (this.transitionWeight ?? 0) : 0;
    const overlayWeight = this.overlayAction ? (this.overlayWeight ?? 0) : 0;
    const fullBodyOverlayWeight = this.overlayMask === 'full-body' ? overlayWeight : 0;
    const layerScale = (1 - transitionWeight) * (1 - fullBodyOverlayWeight);
    const baseWeight = (this.blendBaseWeight ?? 1) * layerScale;
    const transitionLayerWeight = transitionWeight * (1 - fullBodyOverlayWeight);
    if (this.baseAction) this.baseAction.setEffectiveWeight?.(baseWeight);
    for (const [name, action] of this.blendActions) action.setEffectiveWeight?.((this.blendWeights.get(name) ?? 0) * layerScale);
    if (this.transitionAction) this.transitionAction.setEffectiveWeight?.(transitionLayerWeight);
    if (this.overlayAction) this.overlayAction.setEffectiveWeight?.(overlayWeight);
  }

  update(dt) { this.mixer.update(dt); }
  dispose() {
    for (const action of this.actions.values()) action.stop?.();
    this.actions.clear(); this.blendActions.clear(); this.blendWeights.clear();
    this.baseAction = this.transitionAction = this.overlayAction = null;
  }
}
