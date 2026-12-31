import { cp, mkdir, stat } from 'node:fs/promises';
import { resolve } from 'node:path';
const root=process.cwd(), source=resolve(root,'assets/models'), dest=resolve(root,'dist/assets/models');
const names=["CHR_OperatorA_World_v046_Multiview_Face_Rigged_Candidate.glb", "CHR_OperatorA_FP_Arms_v04_Rigged_Candidate.glb", "WPN_Kestrel_C1_FP_Viewmodel_v04.glb", "WPN_Longview_DMR_FP_Viewmodel_v04.glb", "G01_Pulse_Grenade_Prototype.glb", "ENV_Greywater_Terrain_Prototype.glb", "ENV_001_Rural_House_Prototype.glb", "ENV_002_Warehouse_Prototype.glb", "ENV_003_Barracks_Prototype.glb", "ENV_004_Supply_Shed_Prototype.glb", "ENV_005_Watchtower_Prototype.glb", "ENV_006_Roadside_Hut_Prototype.glb", "ENV_007_Dirt_Road_Straight_Prototype.glb", "ENV_009_Woodland_Tree_Prototype.glb", "ENV_010_Bush_Grass_Prototype.glb", "ENV_011_Rock_Cluster_Prototype.glb", "ENV_012_Fence_Straight_Prototype.glb", "ENV_013_Loot_Crate_Prototype.glb", "ENV_013_Weathered_Barrel_Prototype.glb", "ENV_014_Stream_Bank_Prototype.glb"];
await mkdir(dest,{recursive:true});
let total=0;
for(const name of names){const from=resolve(source,name),to=resolve(dest,name);await cp(from,to);total+=(await stat(to)).size;}
console.log(`Copied ${names.length} GLB assets (${(total/1e6).toFixed(1)} MB) to dist/assets/models.`);
