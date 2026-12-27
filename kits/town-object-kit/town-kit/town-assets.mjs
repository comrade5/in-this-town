// All lengths use the resident rig's scene units. Nominal resident height is 2.
import * as T from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';

const palette = {
  plaster:0xf4e9d4, timber:0x623b2b, trim:0x84432b, stone:0x887664,
  slate:0x394b60, roof:0xb83230, roofLight:0xcc4238, glass:0x377990, metal:0x465668,
  shutter:0xbc3834, leaf:0x619937, leafLight:0x88ac4f, bark:0x75462e,
  trunkShadow:0x443d3c, forest:0x347069, forestLight:0x4c8980, stem:0x417b3b,
  yellow:0xf4c651, blush:0xef8c94, cream:0xffe4ae, oxblood:0xad3930,
  flap:0xc64f3d, piping:0x792929, leather:0x794738, brass:0xe4b462,
  roll:0x59966d, graphite:0x303744, grip:0x454e59, lens:0xffefbf
};
const materials = new Map(), geometry = new Map();
function cached(key,build){if(!geometry.has(key)) geometry.set(key,build());return geometry.get(key);}
function mat(key){
  if(!materials.has(key)) materials.set(key,new T.MeshStandardMaterial({
    name:key,color:palette[key],roughness:key==='glass'?.38:.81,metalness:key==='brass'?.3:0,
    ...(key==='lens'?{emissive:0xffe19c,emissiveIntensity:1}:{})
  }));
  return materials.get(key);
}
function group(name,parent){const g=new T.Group();g.name=name;if(parent)parent.add(g);return g;}
function mesh(parent,name,g,c,pos,rot=[0,0,0]){
  const m=new T.Mesh(g,mat(c));m.name=name;m.position.set(...pos);m.rotation.set(...rot);
  m.castShadow=true;m.receiveShadow=true;parent.add(m);return m;
}
function box(p,n,xyz,size,c,r=0,rot=[0,0,0]){
  const g=cached('box'+size+':'+r,()=>r?new RoundedBoxGeometry(...size,2,r):new T.BoxGeometry(...size));
  return mesh(p,n,g,c,xyz,rot);
}
function cyl(p,n,xyz,top,bottom,height,c,k=12,rot=[0,0,0]){
  return mesh(p,n,cached('c'+[top,bottom,height,k],()=>new T.CylinderGeometry(top,bottom,height,k)),c,xyz,rot);
}
function branch(p,n,a,b,ra,rb,c){
  const start=new T.Vector3(...a),end=new T.Vector3(...b),delta=end.clone().sub(start);
  const m=cyl(p,n,start.clone().addScaledVector(delta,.5).toArray(),rb,ra,delta.length(),c,9);
  m.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),delta.normalize());return m;
}
function crown(p,n,xyz,size,c,seed){
  const g=cached('leaves'+seed,()=>{
    const geo=new T.IcosahedronGeometry(1,2),v=geo.attributes.position;
    for(let i=0;i<v.count;i++){const x=v.getX(i),y=v.getY(i),z=v.getZ(i);
      const d=1+.063*Math.sin(5*x+seed)*Math.cos(4*z+2*y)+.036*Math.sin(7*y+3*z-seed);
      v.setXYZ(i,x*d,y*d,z*d);}
    geo.computeVertexNormals();return geo;
  });
  const m=mesh(p,n,g,c,xyz,[0,.42*seed,0]);m.scale.set(...size.map(v=>v*.5));return m;
}
export function gardenTree(){
  const p=group('Garden_tree');
  branch(p,'Tapered_trunk',[0,0,0],[.01,2.38,0],.16,.09,'bark');
  branch(p,'Fork',[0,1.62,0],[-.34,2.16,.08],.075,.03,'bark');
  crown(p,'Low_crown',[-.06,2.27,.01],[1.36,1.68,1.31],'leaf',3);
  crown(p,'Middle_crown',[.02,2.92,-.03],[1.22,1.59,1.18],'leafLight',4);
  crown(p,'Top_crown',[-.05,3.49,-.04],[.89,1.20,.90],'leaf',5);
  return p;
}
export function forestTree(){
  const p=group('Forest_tree');
  branch(p,'Root_to_fork',[0,0,0],[-.12,2.52,-.05],.32,.20,'trunkShadow');
  branch(p,'Main_stem',[-.12,2.46,-.05],[.16,4.42,0],.205,.105,'trunkShadow');
  for(const [i,x,y,z] of [[0,-.97,3.62,.13],[1,.95,3.77,-.17],[2,.12,3.77,.88]]){
    branch(p,'Bough_'+i,[-.08,2.57,0],[x,y,z],.15,.065,'trunkShadow');
    crown(p,'Outer_canopy_'+i,[x,y+.34,z],[1.83,1.15,1.62],i===1?'forestLight':'forest',i+7);
  }
  crown(p,'Upper_canopy',[.10,4.62,-.03],[2.48,1.52,2.04],'forestLight',11);
  return p;
}
function gable(p,z){
  const shape=new T.Shape();shape.moveTo(-2.7,0);shape.lineTo(2.7,0);shape.lineTo(0,1.80);shape.closePath();
  mesh(p,'Gable',cached('gable',()=>new T.ExtrudeGeometry(shape,{depth:.08,bevelEnabled:false})),'plaster',[0,6.66,z]);
  box(p,'King_post',[0,7.43,z+(z>0?.09:-.02)],[.13,1.6,.13],'timber');
}
function windowBay(w,x,y,shutters=true){
  box(w,'Casement',[x,y,.075],[1.15,1.16,.13],'timber',.025);
  box(w,'Glass',[x,y,.148],[1.02,1.03,.035],'glass');
  box(w,'Mullion',[x,y,.172],[.049,1.05,.035],'timber');
  box(w,'Transom',[x,y+.10,.172],[1.03,.052,.034],'timber');
  if(shutters)for(const s of [-1,1]){
    box(w,'Shutter',[x+s*.721,y,.08],[.28,1.11,.095],'shutter',.012);
    for(const dy of [-.35,.35]) box(w,'Shutter_rail',[x+s*.721,y+dy,.134],[.27,.055,.015],'trim');
  }
  box(w,'Planter',[x,y-.63,.225],[1.10,.18,.30],'trim',.027);
  for(let i=0;i<5;i++){
    const xx=x-.43+i*.215;
    const leaf=mesh(w,'Foliage',cached('leafbud',()=>new T.IcosahedronGeometry(.126,0)),'stem',[xx,y-.47,.21]);leaf.rotation.z=i*.8;
    mesh(w,'Flower',cached('flower',()=>new T.IcosahedronGeometry(.071,0)),['blush','cream','yellow'][i%3],[xx+.02,y-.425+i%2*.035,.29]);
  }
}
export function house(){
  const h=group('Gabled_town_house');box(h,'Stone_plinth',[0,.20,0],[5.62,.4,4.26],'stone',.04);
  // Leave a real opening behind the hinge. The asset supplies the exterior only.
  box(h,'Rear_wall',[0,3.48,-1.94],[5.4,6.36,.12],'plaster');
  for(const side of [-1,1])box(h,'Side_wall',[side*2.64,3.48,0],[.12,6.36,4.0],'plaster');
  for(const [x,w] of [[-2.305,.79],[.985,3.43]])box(h,'Front_wall',[x,3.48,1.94],[w,6.36,.12],'plaster');
  box(h,'Door_lintel',[-1.32,4.51,1.94],[1.20,4.30,.12],'plaster');
  gable(h,1.92);gable(h,-2.0);
  for(const [rot,z] of [[0,2],[Math.PI,-2]]){
    const f=group('Gabled_facade',h);f.position.z=z;f.rotation.y=rot;
    for(const x of [-2.64,0,2.64])box(f,'Post',[x,3.5,.03],[.14,6.38,.14],'timber');
    for(const y of [.36,2.45,4.54,6.62]){
      if(rot===0 && y===.36){for(const [x,w] of [[-2.31,.80],[.995,3.45]])box(f,'Sill',[x,y,.05],[w,.14,.15],'timber');}
      else box(f,'Beam',[0,y,.05],[5.44,.14,.15],'timber');
    }
    for(const x of [-1.32,1.32])for(const y of [1.44,3.54,5.66]){
      if(rot===0 && x<0 && y<2) continue;windowBay(f,x,y);
    }
    for(const s of [-1,1])branch(f,'Gable_brace',[s*2.56,6.70,.075],[s*.12,8.30,.075],.062,.062,'timber');
    if(rot===0){
      const frame=group('Door_frame',f);frame.position.set(-1.32,.24,.105);
      for(const x of [-.582,.582])box(frame,'Door_jamb',[x,1.07,-.030],[.064,2.14,.10],'timber');
      const pivot=group('Door_hinge',frame);pivot.position.set(-.55,0,.055);
      box(pivot,'Door_leaf',[.55,1.06,0],[1.10,2.12,.10],'trim',.022);
      box(pivot,'Door_glass',[.55,1.43,.06],[.75,.66,.035],'glass');
      mesh(pivot,'Knob',cached('knob',()=>new T.IcosahedronGeometry(.055,1)),'brass',[.93,.92,.11]);
      box(frame,'Threshold',[0,-.105,.24],[1.45,.23,.61],'stone',.025);
    }
  }
  for(const s of [-1,1]){
    const side=group('Eaves_facade',h);side.position.x=s*2.7;side.rotation.y=s*Math.PI/2;
    for(const x of [-1.93,0,1.93])box(side,'Post',[x,3.5,.035],[.14,6.38,.14],'timber');
    for(const y of [.36,2.45,4.54,6.62])box(side,'Beam',[0,y,.04],[4.02,.14,.16],'timber');
    for(const y of [1.44,3.54,5.66])for(const x of [-.96,.96])windowBay(side,x,y,false);
    const pitch=Math.atan2(1.8,2.7);
    const roof=group('Roof_plane',h);roof.position.set(s*1.46,7.49,0);roof.rotation.z=-s*pitch;
    box(roof,'Eaves_fascia',[0,-.07,0],[3.54,.18,4.56],'timber');
    box(roof,'Red_roof',[0,.05,0],[3.58,.14,4.60],'roof',.025);
    for(const z of [-1.09,1.09]){
      box(roof,'Panel_frame',[0,.14,z],[2.30,.09,1.58],'slate',.025);
      box(roof,'Panel_glass',[0,.194,z],[2.16,.032,1.45],'glass');
      for(let k=-3;k<=3;k++)box(roof,'Panel_rib',[0,.218,z+k*.185],[2.13,.018,.019],'metal');
    }
  }
  box(h,'Ridge',[0,8.47,0],[.21,.16,4.64],'roofLight',.038);
  box(h,'Chimney',[1.63,7.81,-1.59],[.48,1.45,.49],'trim',.025);
  box(h,'Chimney_cap',[1.63,8.54,-1.59],[.57,.15,.57],'stone',.018);
  return h;
}
export function backpack(){
  // The origin touches the wearer's back, +Z toward the wearer.
  const b=group('Backpack_mount');
  box(b,'Bag_body',[0,0,-.152],[.555,.648,.274],'oxblood',.055);
  box(b,'Outer_pocket',[0,-.154,-.290],[.442,.222,.105],'flap',.035);
  box(b,'Flap_shadow',[0,.155,-.282],[.521,.223,.068],'piping',.029);
  box(b,'Rounded_flap',[0,.169,-.293],[.515,.20,.063],'flap',.027);
  for(const s of [-1,1]){
    box(b,'Fastener',[s*.156,.038,-.30],[.049,.12,.027],'leather',.008);
    box(b,'Buckle',[s*.156,.038,-.32],[.055,.047,.016],'brass',.005);
    box(b,'Back_strap',[s*.173,.006,-.008],[.071,.50,.043],'leather',.014);
  }
  const roll=group('Optional_bedroll',b);roll.position.set(0,.371,-.139);
  cyl(roll,'Rolled_blanket',[0,0,0],.086,.086,.54,'roll',14,[0,0,Math.PI/2]);
  for(const x of [-.156,.156])cyl(roll,'Roll_strap',[x,0,0],.09,.09,.035,'leather',14,[0,0,Math.PI/2]);
  return b;
}
export function flashlight(){
  // Grip at local origin. Beam points along local +Y.
  const f=group('Flashlight_grip');
  cyl(f,'Grip',[0,0,0],.057,.057,.271,'grip',12);
  cyl(f,'Tail_cap',[0,-.141,0],.06,.056,.035,'graphite');
  for(const y of [-.087,-.064,-.041])cyl(f,'Grip_ring',[0,y,0],.061,.061,.009,'graphite');
  cyl(f,'Flared_reflector',[0,.167,0],.098,.057,.098,'graphite',16);
  cyl(f,'Bezel',[0,.220,0],.102,.102,.033,'grip',16);
  cyl(f,'Luminous_lens',[0,.239,0],.084,.084,.008,'lens',24);
  box(f,'Thumb_switch',[0,.058,.056],[.032,.068,.014],'shutter',.005);
  const tip=group('Light_emitter',f);tip.position.y=.245;return f;
}
export const builders={'garden-tree':gardenTree,'forest-tree':forestTree,'gabled-house':house,'backpack':backpack,'flashlight':flashlight};
