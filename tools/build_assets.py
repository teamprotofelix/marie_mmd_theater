"""Generate PMX 2.0 and VMD 0002 from the Marie_Profile data schema. stdlib only."""
import argparse, base64, json, math, struct, wave, zipfile, re, sys
from pathlib import Path
from array import array
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
S=10.0

def pack(fmt,*v):return struct.pack('<'+fmt,*v)
def string(s):
 b=s.encode('utf-8');return pack('i',len(b))+b
def fixed(s,n):
 b=s.encode('shift_jis');assert len(b)<=n,(s,len(b));return b.ljust(n,b'\0')
def decoded(s,typ):
 a=array(typ);a.frombytes(base64.b64decode(s,validate=True));
 if sys.byteorder!='little':a.byteswap()
 return a

def bone_name(n):
 names={'Hips':'センター','Spine':'上半身','Spine1':'上半身2','Spine2':'上半身3','Neck':'首','Head':'頭','HeadTop_End':'頭先','LeftEye':'左目','RightEye':'右目'}
 if n in names:return names[n]
 for prefix,jp,short in [('Left','左','L'),('Right','右','R')]:
  if n.startswith(prefix):
   k=n[len(prefix):]; m={'Shoulder':'肩','Arm':'腕','ForeArm':'ひじ','Hand':'手首','UpLeg':'足','Leg':'ひざ','Foot':'足首','ToeBase':'つま先','Toe_End':'足先'}
   if k in m:return jp+m[k]
   return short+'_'+k.replace('Hand','')
 return n[:15]
def coord(p,point=False):return (p[0]*S,(p[1]+(.81 if point else 0))*S,-p[2]*S)
def normal(p):return p[0],p[1],-p[2]
def export_pmx(path,mesh,bones,skin,materials,morphs,model_name):
 out=bytearray(b'PMX '+pack('fB',2.,8)+bytes([1,0,4,4,4,4,4,4])); add=out.extend
 for x in [model_name,model_name,'Marie_Profile CC0 source; FK rig; four strongest weights.','Marie MMD Theater']:add(string(x))
 n=len(mesh)//8;add(pack('i',n))
 for i in range(n):
  x=mesh[i*8:i*8+8]; w=skin[i];w=sorted(w,key=lambda p:p[1],reverse=True)[:4]; total=sum(v for _,v in w)
  if not w or total<=0:w=[(0,1.)];total=1.
  w=w+[(0,0.)]*(4-len(w));add(pack('8fB4i4ff',*coord(x[:3],True),*normal(x[3:6]),x[6],1-x[7],2,*[j for j,_ in w],*[v/total for _,v in w],1.))
 add(pack('i',n)); ids=array('I');
 for i in range(0,n,3):ids.extend([i,i+2,i+1])
 if sys.byteorder!='little':ids.byteswap()
 add(ids.tobytes());textures=list(dict.fromkeys(m['tex'] for m in materials if m['tex']));add(pack('i',len(textures)))
 for t in textures:add(string(t))
 add(pack('i',len(materials)))
 for m in materials:
  add(string(m['name']));add(string(m['name']));add(pack('4f3ff3fB4ffiiBB',*m.get('color',(1,1,1,1)),.12,.12,.12,24.,.45,.45,.45,1,0,0,0,1,0.,textures.index(m['tex']) if m['tex'] else -1,-1,0,1));add(pack('B',0));add(string(''));add(pack('i',m['count']))
 add(pack('i',len(bones)));children={}
 for i,b in enumerate(bones):
  if b['parent']>=0:children.setdefault(b['parent'],i)
 for i,b in enumerate(bones):
  add(string(bone_name(b['name'])));add(string(b['name']));add(pack('3fiiH',*coord(b['pos'],True),b['parent'],0,0x1e));p=bones[children[i]]['pos'] if i in children else [b['pos'][0],b['pos'][1]+.05,b['pos'][2]];add(pack('3f',*coord([p[k]-b['pos'][k] for k in range(3)])))
 add(pack('i',len(morphs)))
 for name,items in morphs:
  add(string(name));add(string(name));add(pack('BBi',4,1,len(items)))
  for i,d in items:add(pack('i3f',i,*coord(d)))
 # display frames, rigid bodies, joints
 add(pack('i',2));add(string('Root'));add(string('Root'));add(pack('BiBi',1,1,0,0));add(string('表情'));add(string('Expressions'));add(pack('Bi',1,len(morphs)))
 for i in range(len(morphs)):add(pack('Bi',1,i))
 add(pack('ii',0,0));path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(out)

# vector and quaternion helpers, all in source coordinates (metres)
def plus(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mul(a,s):return tuple(x*s for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a):return math.sqrt(dot(a,a))
def unit(a):return mul(a,1/max(norm(a),1e-10))
def qm(a,b):
 x,y,z,w=a;X,Y,Z,W=b;return (w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W,w*W-x*X-y*Y-z*Z)
def qi(a):return (-a[0],-a[1],-a[2],a[3])
def qr(q,v):return qm(qm(q,(*v,0)),qi(q))[:3]
def euler(x=0,y=0,z=0):return qm(qm((0,math.sin(y/2),0,math.cos(y/2)),(math.sin(x/2),0,0,math.cos(x/2))),(0,0,math.sin(z/2),math.cos(z/2)))
def align(a,b):
 a,b=unit(a),unit(b);d=dot(a,b)
 if d<-.99999:return (*unit(cross(a,(1,0,0) if abs(a[0])<.8 else (0,1,0))),0)
 return unit((*cross(a,b),1+d))

def choreography(bones,t,style):
 B={b['name']:b['pos'] for b in bones};p={};s=math.sin; c=math.cos; tau=math.tau; beat=tau*t; phrase=tau*t/8; slow=tau*t/4
 # 120 BPM: two-beat weight shifts with planted support foot; three original phrases.
 if style==0: sway=.09*s(beat/2); turn=.20*s(slow); lift=.055; spread=.15; arm=.62
 elif style==1:sway=.06*s(beat/2);turn=.32*s(slow);lift=.075;spread=.10;arm=.78
 else:sway=.10*s(beat/2);turn=.42*s(slow);lift=.065;spread=.18;arm=.87
 trans=(sway,-.038-.014*(1-c(beat*2)),.022*s(slow));hq=euler(.02*s(beat),turn,.045*s(beat/2));p['Hips']=(trans,hq)
 def setq(n,x=0,y=0,z=0):p[n]=((0,0,0),euler(x,y,z))
 setq('Spine',.045*s(beat),-.10*s(slow),-.06*s(beat/2));setq('Spine1',.04*c(beat),-.08*s(slow),-.04*s(beat/2));setq('Spine2',-.03*s(beat),.08*s(phrase),.025*s(beat/2));setq('Neck',0,.06*c(slow),.02*s(slow));setq('Head',.06*s(beat),-.17*s(slow),.09*s(slow))
 for side,sgn in [('Left',1),('Right',-1)]:
  ph=slow+(0 if sgn==1 else math.pi); a=beat/2+(0 if sgn==1 else math.pi); u=(t/2+(0 if sgn==1 else .5))%1
  # foot travels out and back during its own one-second swing, remains stationary otherwise
  v=math.sin(math.pi*min(1,u*2))**2 if u<.5 else 0
  if style==1:
   setq(side+'Arm',-.26-.18*c(ph),sgn*(.38+.32*s(ph)),-sgn*(.82+arm*.48*s(ph)))
   setq(side+'ForeArm',-.16,sgn*(.5+.35*c(ph)),-sgn*(.36+.28*s(beat)))
  elif style==2:
   setq(side+'Arm',-.36-.28*c(ph),sgn*.4*s(a),-sgn*(.65+arm*.7*s(ph)))
   setq(side+'ForeArm',-.15,sgn*(.25+.45*c(ph)),-sgn*(.25+.45*(1+s(a))))
  else:
   setq(side+'Arm',-.08-.16*c(a),sgn*(.22+.3*s(ph)),-sgn*(.91+arm*.55*s(ph)))
   setq(side+'ForeArm',-.15,sgn*(.35+.27*c(ph)),-sgn*(.24+.26*(1+s(a))))
  setq(side+'Shoulder',.04*c(a),0,sgn*.04*s(ph));setq(side+'Hand',.15*s(beat),sgn*.14*c(ph),sgn*.13*s(a))
  for f in ('Index','Middle','Ring','Pinky'):
   setq(side+'Hand'+f+'1',0,0,-sgn*(.09+.09*(1+s(a))))
  names=[side+x for x in ('UpLeg','Leg','Foot')]
  if not all(n in B for n in names):continue
  hip,knee,foot=(B[n] for n in names);root=B['Hips'];origin=plus(plus(root,trans),qr(hq,sub(hip,root)));r1=sub(knee,hip);r2=sub(foot,knee);l1,l2=norm(r1),norm(r2)
  target=plus(foot,(sgn*spread*v,lift*v,(.08 if style!=2 else -.09)*v));d=sub(target,origin);length=min(l1+l2-.001,max(abs(l1-l2)+.001,norm(d)));direction=unit(d);pole=sub((0,0,1),mul(direction,dot((0,0,1),direction)));pole=unit(pole);along=(l1*l1-l2*l2+length*length)/(2*length);bend=math.sqrt(max(0,l1*l1-along*along));j=plus(mul(direction,along),mul(pole,bend));end=mul(direction,length);q1=align(r1,qr(qi(hq),j));g1=qm(hq,q1);q2=align(r2,qr(qi(g1),sub(end,j)));g2=qm(g1,q2);q3=qm(qi(g2),euler(0,sgn*.10+turn*.15,0));
  for n,q in zip(names,[q1,q2,q3]):p[n]=((0,0,0),q)
 return p

def export_vmd(path,bones,style,has_morph):
 frames=[];morph=[];last=480;allowed={b['name'] for b in bones};curve=bytes([20]*8+[107]*8)*4
 for f in range(last+1):
  t=(f%last)/30;pose=choreography(bones,t,style)
  for name,(pos,q) in pose.items():
   if name not in allowed:continue
   x,y,z,w=q;frames.append(fixed(bone_name(name),15)+pack('I3f4f',f,*coord(pos),-x,-y,z,w)+curve)
  if has_morph:
   blink=max([0]+[max(0,1-abs(t-k)/.12) for k in (2.8,6.2,9.7,13.5)]);smile=.32+.16*math.sin(math.tau*t/8);morph.extend([fixed('target_13',15)+pack('If',f,blink),fixed('target_26',15)+pack('If',f,smile)])
 path.write_bytes(b'Vocaloid Motion Data 0002'.ljust(30,b'\0')+fixed('Marie',20)+pack('I',len(frames))+b''.join(frames)+pack('I',len(morph))+b''.join(morph)+pack('IIII',0,0,0,0))

def parse_source(path):
 if path.suffix.lower()=='.zip':
  with zipfile.ZipFile(path) as z:
   files=[n for n in z.namelist() if n.endswith('/tools/data.js') or n=='tools/data.js'];
   if not files:raise ValueError('ZIP에 tools/data.js가 없습니다.')
   raw=z.read(files[0]).decode('utf-8-sig')
 else:raw=path.read_text(encoding='utf-8-sig')
 match=re.search(r'\b(?:const|let|var)\s+MARIE_DATA\s*=\s*',raw)
 if not match:raise ValueError('MARIE_DATA 정의가 없습니다. 원본 data.js 또는 MARIE_3D.html을 사용하세요.')
 return json.JSONDecoder().raw_decode(raw[match.end():])[0]

def convert(path):
 d=parse_source(path);m=d['manifest'];r=d['rig'];mesh=decoded(d['meshMarie'],'f');order=decoded(r['order'],'I');off=decoded(r['offsets'],'I');joints=decoded(r['joints'],'H');weights=decoded(r['weights'],'f');bones=r['bones'];n=len(mesh)//8
 assert len(mesh)==n*8 and n==len(order)==m['vertexCount'] and n%3==0 and len(joints)==len(weights) and off[-1]==len(joints) and max(order)<len(off)-1
 by_source=defaultdict(list);skin=[]
 for i,k in enumerate(order):
  by_source[k].append(i);skin.append([(joints[j],weights[j]) for j in range(off[k],off[k+1]) if weights[j]>0 and joints[j]<len(bones)])
 folder=ROOT/'assets/models/marie';folder.mkdir(parents=True,exist_ok=True);(folder/'textures').mkdir(exist_ok=True);materials=[]
 at=0
 for mat in m['materials']:
  assert mat['vertexStart']==at;at+=mat['vertexCount'];name=Path(mat['textureMarie']).name;src=d['textures'][mat['textureMarie']];assert src.startswith('data:image/png;base64,');(folder/'textures'/name).write_bytes(base64.b64decode(src.split(',',1)[1],validate=True));materials.append({'name':mat['name'],'tex':'textures/'+name,'count':mat['vertexCount']})
 assert at==n
 morphs=[]
 for mo in r['morphs']:
  ix=decoded(mo['indices'],'I');delta=decoded(mo['delta'],'f');assert len(delta)==3*len(ix);items=[]
  for a,k in enumerate(ix):
   for v in by_source[k]:items.append((v,delta[a*3:a*3+3]))
  morphs.append((mo['name'],items))
 export_pmx(folder/'Marie.pmx',mesh,bones,skin,materials,morphs,'Marie Evans');(folder/'LICENSE.txt').write_text('Original Maid asset CC0 1.0: https://creativecommons.org/publicdomain/zero/1.0/\nMarie_Profile custom appearance supplied by repository owner.\nVerify publication permission before hosting.\n',encoding='utf-8');
 for i in range(3):export_vmd(ROOT/f'assets/motions/marie_{i+1}.vmd',bones,i,True)
 config={'model':'assets/models/marie/Marie.pmx','label':'Marie Evans · 원본 모델 변환','demo':False,'motions':[f'assets/motions/marie_{i+1}.vmd' for i in range(3)]};(ROOT/'data.json').write_text(json.dumps(config,ensure_ascii=False),encoding='utf-8');print(f'Marie PMX: {n:,} vertices, {len(bones)} bones, {len(morphs)} morphs, {len(materials)} materials')

# independent low-poly test fixture, not the original Marie model

def demo():
 bones=[]
 def b(n,p,parent=-1):bones.append({'name':n,'pos':p,'parent':parent});return len(bones)-1
 h=b('Hips',(0,.11,.04));sp=b('Spine',(0,.2,.04),h);s1=b('Spine1',(0,.29,.035),sp);s2=b('Spine2',(0,.37,.022),s1);ne=b('Neck',(0,.52,0),s2);he=b('Head',(0,.60,.015),ne)
 mesh=[];skin=[];materials=[]
 def ellipsoid(name,center,r,bone,color,n=20,m=12):
  start=len(mesh)//8
  def v(i,j):
   a=math.pi*i/m;ph=math.tau*j/n;d=(math.sin(a)*math.cos(ph),math.cos(a),math.sin(a)*math.sin(ph));return (*plus(center,tuple(x*y for x,y in zip(r,d))),*unit(tuple(x/y for x,y in zip(d,r))),j/n,i/m)
  for i in range(m):
   for j in range(n):
    for k,l in [(i,j),(i+1,j),(i+1,j+1),(i,j),(i+1,j+1),(i,j+1)]:mesh.extend(v(k,l));skin.append([(bone,1.)])
  materials.append({'name':name,'tex':None,'count':len(mesh)//8-start,'color':color})
 dark=(.07,.10,.18,1);white=(.82,.88,.96,1);gold=(.82,.66,.35,1);skincol=(.88,.72,.59,1)
 ellipsoid('head',(0,.65,.022),(.109,.145,.10),he,skincol);ellipsoid('hair',(0,.706,-.023),(.12,.11,.105),he,dark);ellipsoid('headpiece',(0,.775,-.01),(.10,.024,.065),he,white);ellipsoid('neck',(0,.525,0),(.04,.075,.04),ne,skincol);ellipsoid('bodice',(0,.31,.02),(.15,.23,.10),s1,dark);ellipsoid('apron',(0,.21,.092),(.10,.19,.04),sp,white);ellipsoid('skirt',(0,.025,.025),(.215,.18,.15),h,dark);ellipsoid('skirt apron',(0,.018,.139),(.145,.125,.035),h,white);ellipsoid('bow',(0,.46,.108),(.06,.026,.025),s2,gold)
 for side,sgn in [('Left',1),('Right',-1)]:
  sh=b(side+'Shoulder',(sgn*.04,.466,0),s2);a=b(side+'Arm',(sgn*.134,.461,-.02),sh);f=b(side+'ForeArm',(sgn*.380,.461,-.02),a);ha=b(side+'Hand',(sgn*.522,.461,0),f);u=b(side+'UpLeg',(sgn*.073,.05,.028),h);k=b(side+'Leg',(sgn*.073,-.342,.031),u);ft=b(side+'Foot',(sgn*.073,-.735,.004),k)
  ellipsoid('sleeve',(sgn*.17,.461,-.02),(.08,.075,.072),a,dark);ellipsoid('upper arm',(sgn*.267,.461,-.02),(.122,.043,.043),a,skincol);ellipsoid('forearm',(sgn*.452,.461,-.01),(.079,.034,.035),f,skincol);ellipsoid('hand',(sgn*.57,.461,0),(.057,.035,.035),ha,skincol);ellipsoid('thigh',(sgn*.073,-.15,.028),(.066,.205,.065),u,white);ellipsoid('shin',(sgn*.073,-.535,.025),(.048,.198,.05),k,white);ellipsoid('shoe',(sgn*.073,-.767,.058),(.057,.043,.10),ft,dark);ellipsoid('eye',(sgn*.040,.655,.108),(.022,.028,.012),he,(.10,.31,.50,1))
 export_pmx(ROOT/'assets/models/demo.pmx',mesh,bones,skin,materials,[],'Test mannequin')
 for i in range(3):export_vmd(ROOT/f'assets/motions/demo_{i+1}.vmd',bones,i,False)
 (ROOT/'data.json').write_text(json.dumps({'model':'assets/models/demo.pmx','label':'검증용 마네킹 · 원본 미설치','demo':True,'motions':[f'assets/motions/demo_{i+1}.vmd' for i in range(3)]},ensure_ascii=False),encoding='utf-8')
 # original synthesized percussion + simple arpeggio, no third-party audio
 rate=22050;audio=array('h');notes=[220,261.626,329.628,392,246.942,293.665,369.994,440]
 for i in range(rate*16):
  t=i/rate;beat=t%.5;half=t%.25; bar=int(t/.25)%8;k=.36*math.sin(math.tau*(50*beat+7*(1-math.exp(-beat*25))))*math.exp(-beat*17);hat=.04*math.sin(10231*t)*math.sin(18349*t)*math.exp(-half*45);mel=.10*math.sin(math.tau*notes[bar]*t)*math.exp(-half*6);audio.append(int(max(-1,min(1,k+hat+mel))*24000))
 if sys.byteorder!='little':audio.byteswap()
 with wave.open(str(ROOT/'assets/beat.wav'),'wb') as w:w.setparams((1,2,rate,0,'NONE','not compressed'));w.writeframes(audio.tobytes())
 print('Demo PMX and three original 16-second VMD loops generated.')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('source',nargs='?',type=Path);a.add_argument('--demo',action='store_true');args=a.parse_args()
 if args.demo:demo()
 elif args.source:convert(args.source)
 else:a.error('source ZIP, data.js, MARIE_3D.html or --demo required')
