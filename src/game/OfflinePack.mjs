export const OFFLINE_ASSETS = ["/assets/models/CHR_OperatorA_World_v046_Multiview_Face_Rigged_Candidate.glb", "/assets/models/CHR_OperatorA_FP_Arms_v04_Rigged_Candidate.glb", "/assets/models/WPN_Kestrel_C1_FP_Viewmodel_v04.glb", "/assets/models/WPN_Longview_DMR_FP_Viewmodel_v04.glb", "/assets/models/G01_Pulse_Grenade_Prototype.glb", "/assets/models/ENV_Greywater_Terrain_Prototype.glb", "/assets/models/ENV_001_Rural_House_Prototype.glb", "/assets/models/ENV_002_Warehouse_Prototype.glb", "/assets/models/ENV_003_Barracks_Prototype.glb", "/assets/models/ENV_004_Supply_Shed_Prototype.glb", "/assets/models/ENV_005_Watchtower_Prototype.glb", "/assets/models/ENV_006_Roadside_Hut_Prototype.glb", "/assets/models/ENV_007_Dirt_Road_Straight_Prototype.glb", "/assets/models/ENV_009_Woodland_Tree_Prototype.glb", "/assets/models/ENV_010_Bush_Grass_Prototype.glb", "/assets/models/ENV_011_Rock_Cluster_Prototype.glb", "/assets/models/ENV_012_Fence_Straight_Prototype.glb", "/assets/models/ENV_013_Loot_Crate_Prototype.glb", "/assets/models/ENV_013_Weathered_Barrel_Prototype.glb", "/assets/models/ENV_014_Stream_Bank_Prototype.glb"];
export async function downloadOfflinePack(onProgress=()=>{}) {
  if(!('caches' in window))throw new Error('Cache Storage is unavailable in this browser.');
  const estimate=await navigator.storage?.estimate?.();
  const expectedBytes=29302832;
  if(estimate?.quota && estimate.quota-estimate.usage < expectedBytes*1.2)throw new Error('Not enough browser storage for the complete offline asset pack.');
  const cache=await caches.open('gwo-assets-v050');let done=0;
  for(const url of OFFLINE_ASSETS){
    if(!await cache.match(url)){const response=await fetch(url);if(!response.ok)throw new Error(`Download failed: ${url} (${response.status})`);await cache.put(url,response);}
    done++;onProgress(done,OFFLINE_ASSETS.length);
  }
  await navigator.storage?.persist?.();
  return {assets:done,estimatedBytes:expectedBytes};
}
