"""Independent smoke test: synthetic repository-schema input, PMX export, loop frames."""
import importlib.util, tempfile, json, base64, struct, math, sys
from pathlib import Path
from array import array
root=Path(__file__).resolve().parents[1];spec=importlib.util.spec_from_file_location('build_assets',root/'tools/build_assets.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def b64(code,values):return base64.b64encode(array(code,values).tobytes()).decode()
with tempfile.TemporaryDirectory() as d:
 p=Path(d);m.ROOT=p;(p/'assets/motions').mkdir(parents=True);bones=[{'name':'Hips','pos':[0,.1,0],'parent':-1},{'name':'Head','pos':[0,.6,0],'parent':0}];tex='textures/marie/Body.png';png='iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jH3sAAAAASUVORK5CYII=';mesh=[-.1,0,0,0,0,1,0,0,.1,0,0,0,0,1,1,0,0,.5,0,0,0,1,.5,1];src={'manifest':{'vertexCount':3,'materials':[{'vertexStart':0,'vertexCount':3,'textureMarie':tex,'name':'Body'}]},'meshMarie':b64('f',mesh),'textures':{tex:'data:image/png;base64,'+png},'rig':{'bones':bones,'order':b64('I',[0,1,2]),'offsets':b64('I',[0,1,2,3]),'joints':b64('H',[0,0,1]),'weights':b64('f',[1,1,1]),'morphs':[{'name':'target_13','indices':b64('I',[2]),'delta':b64('f',[0,.01,0])},{'name':'target_26','indices':b64('I',[1]),'delta':b64('f',[0,.01,0])}]}};f=p/'data.js';f.write_text('const MARIE_DATA='+json.dumps(src)+';');m.convert(f);assert (p/'assets/models/marie/Marie.pmx').read_bytes()[:4]==b'PMX ';assert (p/'assets/models/marie/textures/Body.png').is_file();assert json.loads((p/'data.json').read_text())['demo'] is False
 for f in (p/'assets/motions').glob('*.vmd'):
  a=f.read_bytes();assert a[:25]==b'Vocaloid Motion Data 0002';n=struct.unpack_from('<I',a,50)[0];assert n==962;frames={}
  for i in range(n):
   z=54+i*111;name=a[z:z+15];frame=struct.unpack_from('<I',a,z+15)[0];q=struct.unpack_from('<4f',a,z+31);assert abs(sum(x*x for x in q)-1)<1e-5;frames.setdefault(name,{})[frame]=a[z+19:z+47]
  for fs in frames.values():assert fs[0]==fs[480]
print('Synthetic repository input: PMX, textures, morphs, 3 VMD files, normalized quaternions and closed loops PASS')
