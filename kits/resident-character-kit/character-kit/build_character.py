"""Build two rigid-node GLBs and modeling blueprints. Requires numpy and Pillow."""
from pathlib import Path
import math, json, struct, itertools
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parent
# World: Y up, +Z forward. World Y=0 is the floor. All lengths in model units.
D = json.loads((ROOT / 'dimensions.json').read_text())
C = D['materials']
def quaternion(degrees):
    x,y,z=np.radians(degrees)/2
    a,b,c=np.cos([x,y,z]); d,e,f=np.sin([x,y,z])
    return [float(d*b*c-a*e*f),float(a*e*c+d*b*f),float(a*b*f-d*e*c),float(a*b*c+d*e*f)]
def rotation(q):
    x,y,z,w=q
    return np.array([[1-2*y*y-2*z*z,2*x*y-2*z*w,2*x*z+2*y*w],[2*x*y+2*z*w,1-2*x*x-2*z*z,2*y*z-2*x*w],[2*x*z-2*y*w,2*y*z+2*x*w,1-2*x*x-2*y*y]])
def box(size,r):
    h=np.array(size)/2
    # Project the six subdivided faces onto the rounded box. Normal interpolation
    # rounds the edge bands while the six central planes remain exactly flat.
    core=h-r
    coords=[np.unique(np.r_[np.linspace(-v,-v+r,4),np.linspace(v-r,v,4)]) for v in h]
    v=[]; n=[]; idx=[]
    for ax in range(3):
        u=(ax+1)%3; w=(ax+2)%3
        for sign in [-1,1]:
            start=len(v); stride=len(coords[w])
            for i,a in enumerate(coords[u]):
                for j,b in enumerate(coords[w]):
                    p=np.zeros(3); p[ax]=sign*h[ax];p[u]=a;p[w]=b
                    center=np.clip(p,-core,core); normal=p-center;normal/=np.linalg.norm(normal)
                    v.append(center+r*normal);n.append(normal)
                    if i and j:
                        k=start+i*stride+j
                        quad=[k-stride-1,k-1,k,k-stride]
                        if sign<0:quad.reverse()
                        idx.extend([quad[0],quad[1],quad[2],quad[0],quad[2],quad[3]])
    return np.array(v),np.array(n),np.array(idx)
def ellipsoid(size):
    h=np.array(size)/2;v=[];n=[];idx=[]
    for j in range(13):
        lat=math.pi*j/12
        for i in range(25):
            lon=2*math.pi*i/24
            s=np.array([math.sin(lat)*math.cos(lon),math.cos(lat),math.sin(lat)*math.sin(lon)])
            v.append(s*h);nn=s/h;n.append(nn/np.linalg.norm(nn))
            if j and i:
                k=j*25+i
                if j>1:idx.extend([k-26,k-25,k-1])
                if j<12:idx.extend([k-25,k,k-1])
    return np.array(v),np.array(n),np.array(idx)
class Character:
    def __init__(self,hat):
        self.nodes=[];self.parts=[];self.names={};self.geom={};self.hat=hat
    def node(self,name,parent,offset,angles=(0,0,0)):
        i=len(self.nodes);self.names[name]=i
        self.nodes.append(dict(name=name,translation=list(offset),rotation=quaternion(angles)))
        if parent is not None:self.nodes[self.names[parent]].setdefault('children',[]).append(i)
        return i
    def part(self,name,parent,center,size,color,r=.01,angles=(0,0,0),shape='box'):
        i=self.node(name,parent,center,angles);key=(shape,tuple(size),r)
        if key not in self.geom:self.geom[key]=ellipsoid(size) if shape=='oval' else box(size,r)
        self.parts.append((i,key,color))
    def build(self):
        n=self.node;p=self.part
        for name,j in D['joints'].items():n(name,j['parent'],j['offset'])
        for name,j in D['body_parts'].items():p(name,j['parent'],j['center'],j['size'],j['material'],j['bevel'])
        for side,sgn in [('L',1),('R',-1)]:
            arm='Shoulder.'+side;leg='Hip.'+side
            for name,j in D['paired_parts'].items():
                parent=arm if j['joint']=='shoulder' else leg
                p(name+'.'+side,parent,j['center'],j['size'],j['material'],j['bevel'])
            for i,a in enumerate([-10,10]):
                p('shoe_lace'+str(i)+side,leg,[0,-.717+i*.027,.194],[.135,.013,.009],'cream',.003,(0,0,a))
        for i,y in enumerate([.16,.055,-.05]):
            p('chest_stripe'+str(i),'Chest',[.034,y,.151],[.34,.016,.006],'stripe',.002)
        for i,y in enumerate([.183,.078,-.027,-.132]):
            p('shirt_button'+str(i),'Chest',[.08,y,.151],[.021,.021,.010],'cream',shape='oval')
        for side,sgn in [('L',1),('R',-1)]:
            x=sgn*.105
            p('Eye.'+side,'Face',[x,.175,.216],[.045,.063,.012],'ink',shape='oval')
            p('Catchlight.'+side,'Face',[x-.007,.187,.222],[.013,.016,.004],'cream',shape='oval')
            p('Brow.'+side,'Face',[x,.240,.216],[.070,.017,.006],'hair_dark',.002,(0,0,sgn*-5))
        for i,(x,y,ang) in enumerate([(-.024,.096,-18),(0,.091,0),(.024,.096,18)]):
            p('Smile'+str(i),'Face',[x,y,.216],[.027,.008,.006],'ink',.002,(0,0,ang))
        for name,j in D['hair'].items():p(name,'Head',j['center'],j['size'],j['material'],j['bevel'],j['rotation'])
        if self.hat:
            # A fitted cap replaces tall crown locks and keeps sideburns visible.
            h=D['cap']
            for j in h['pieces']:
                p(j['name'],'Head',j['center'],j['size'],j['material'],j.get('bevel',.01),j.get('rotation',(0,0,0)),j['shape'])
            self.parts=[a for a in self.parts if self.nodes[a[0]]['name'] not in h['hide_hair']]
    def export(self,file):
        self.build(); payload=bytearray();views=[];access=[];meshes=[];mats=[];used={};geo={}
        def add(arr,dtype,kind,target=None):
            arr=np.ascontiguousarray(arr,dtype=dtype);payload.extend(bytes((-len(payload))%4))
            view={'buffer':0,'byteOffset':len(payload),'byteLength':arr.nbytes}
            if target:view['target']=target
            views.append(view);payload.extend(arr.tobytes())
            comp=5126 if arr.dtype.kind=='f' else 5123
            a={'bufferView':len(views)-1,'componentType':comp,'count':len(arr),'type':kind}
            if (kind=='VEC3' and target) or kind=='SCALAR':
                a.update(min=np.atleast_1d(arr.min(0)).tolist(),max=np.atleast_1d(arr.max(0)).tolist())
            access.append(a);return len(access)-1
        for name,c in C.items():
            rgb=np.array(list(bytes.fromhex(c[1:])))/255
            linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
            mats.append({'name':name,'pbrMetallicRoughness':{'baseColorFactor':[*linear.tolist(),1],'metallicFactor':0,'roughnessFactor':.8}})
        for i,k,col in self.parts:
            if k not in geo:
                v,n,t=self.geom[k];geo[k]=(add(v,'<f4','VEC3',34962),add(n,'<f4','VEC3',34962),add(t,'<u2','SCALAR',34963))
            if (k,col) not in used:
                v,n,t=geo[k];used[k,col]=len(meshes)
                meshes.append({'primitives':[{'attributes':{'POSITION':v,'NORMAL':n},'indices':t,'material':list(C).index(col)}]})
            self.nodes[i]['mesh']=used[k,col]
        clips=[]
        for clip,tracks in D['animations'].items():
            times=add(tracks['time'],'<f4','SCALAR');samplers=[];channels=[]
            for bone,keys in tracks['rotation_degrees'].items():
                a=add([quaternion(e) for e in keys],'<f4','VEC4')
                channels.append({'sampler':len(samplers),'target':{'node':self.names[bone],'path':'rotation'}})
                samplers.append({'input':times,'output':a,'interpolation':'LINEAR'})
            clips.append({'name':clip,'channels':channels,'samplers':samplers})
        payload.extend(bytes((-len(payload))%4))
        doc={'asset':{'version':'2.0','generator':'Reference character study'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':self.nodes,'meshes':meshes,'materials':mats,'animations':clips,'accessors':access,'bufferViews':views,'buffers':[{'byteLength':len(payload)}]}
        js=json.dumps(doc,separators=(',',':')).encode();js+=b' '*((-len(js))%4)
        file.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(js)+len(payload))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(payload),b'BIN\0')+payload)
def preview(char,az,sz=(430,650)):
    ws={}
    for i,node in enumerate(char.nodes):
        M=np.eye(4);M[:3,:3]=rotation(node['rotation']);M[:3,3]=node['translation']
        mat=ws.get(i,np.eye(4))@M;ws[i]=mat
        for child in node.get('children',[]):ws[child]=mat
    a=np.radians(az);vdir=np.array([math.sin(a),0,math.cos(a)]);right=np.array([math.cos(a),0,-math.sin(a)])
    # Orthographic, all elevations share the same scale and floor line.
    width,height=sz; scale=height*.43; light=np.array([-.45,.60,.66]);light/=np.linalg.norm(light)
    colorbuffer=np.empty((height,width,3),dtype='uint8');colorbuffer[:]=[229,233,237]
    depthbuffer=np.full((height,width),-np.inf)
    for i,k,color in char.parts:
        vertices,n,indices=char.geom[k];m=ws[i]
        v=vertices@m[:3,:3].T+m[:3,3];n=n@m[:3,:3].T
        xy=np.column_stack((width/2+(v@right)*scale,height*.915-v[:,1]*scale))
        depth=v@vdir;rgb=np.array(list(bytes.fromhex(C[color][1:])))
        shade=.73+.27*np.maximum(0,n@light)
        for tri in indices.reshape(-1,3):
            a,b,c=xy[tri]; u=b-a;w=c-a;det=u[0]*w[1]-u[1]*w[0]
            if det>=-1e-8:continue
            x0,y0=np.maximum(0,np.floor(xy[tri].min(0)).astype(int))
            x1,y1=np.minimum([width,height],np.ceil(xy[tri].max(0)).astype(int)+1)
            if x0>=x1 or y0>=y1:continue
            y,x=np.ogrid[y0:y1,x0:x1];ex=x+.5-a[0];ey=y+.5-a[1]
            s=(ex*w[1]-ey*w[0])/det;t=(u[0]*ey-u[1]*ex)/det
            d=(1-s-t)*depth[tri[0]]+s*depth[tri[1]]+t*depth[tri[2]]
            zb=depthbuffer[y0:y1,x0:x1];mask=(s>=0)&(t>=0)&(s+t<=1)&(d>zb)
            if mask.any():
                lum=(1-s-t)*shade[tri[0]]+s*shade[tri[1]]+t*shade[tri[2]]
                zb[mask]=d[mask];colorbuffer[y0:y1,x0:x1][mask]=lum[mask,None]*rgb
    return Image.fromarray(colorbuffer)

if __name__=='__main__':
    base=Character(False);base.export(ROOT/'resident.glb')
    cap=Character(True);cap.export(ROOT/'resident-cap.glb')
    sheet=Image.new('RGB',(4*400,680),'#e5e9ed');draw=ImageDraw.Draw(sheet)
    for i,(ch,angle,label) in enumerate([(base,0,'Front'),(base,90,'Side'),(base,155,'Rear three-quarter'),(cap,24,'Cap variation')]):
        sheet.paste(preview(ch,angle,(400,610)),(400*i,25));draw.text((400*i+20,630),label,fill='#1d2a36',font=ImageFont.load_default(size=23))
    sheet.save(ROOT/'turnaround.png')
