"""Blender -b demo.blend -P casa48_garden.py -- output_folder width samples"""
import bpy as b,sys,random,math,json
if not b.data.filepath: raise ValueError("Abre una copia de Casa 48")
from mathutils import Vector as V
from pathlib import Path
from math import sin,cos,pi
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]).resolve()
out.mkdir(exist_ok=True,parents=True)
if any((out/f).exists() for f in ('jardin.blend','jardin.png','demo.blend','demo.glb','audit.json','sala.png','cocina.png','habitacion.png')):raise ValueError("Usa otra carpeta")
s=b.context.scene
if not all(s.objects.get(k) for k in ['C01','F01_1','F01_4','I02-P','Marco entrada','Cabecero']) or abs(s.objects['F01_1'].dimensions.x-5.4)>.001: raise ValueError("Se requiere demo Casa 48 amueblada original")
assembly=len(args)>3 and args[3]=='assembly'
integrated=assembly or (len(args)>3 and args[3]=='catalog')
random.seed(48)
R=random.uniform
for o in list(s.objects):
 if o.type=='LIGHT' or o.name.startswith('F01_'):b.data.objects.remove(o,do_unlink=True)
def mat(name,c,scale=0,wood=False):
 m=b.data.materials.new(name);m.use_nodes=True
 t=m.node_tree;n=t.nodes;link=t.links.new
 p=n.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=.63
 if scale:
  a=n.new('ShaderNodeTexCoord');q=n.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=scale;q.inputs['Detail'].default_value=5
  v=n.new('ShaderNodeVectorMath');v.operation='MULTIPLY';v.inputs[1].default_value=(1,1,.05 if wood else 1)
  link(a.outputs['Object'],v.inputs[0]);link(v.outputs[0],q.inputs[0])
  mix=n.new('ShaderNodeValToRGB')
  for j,k in enumerate((.45,1.37)):
   el=mix.color_ramp.elements[j];el.position=(.27,.74)[j];el.color=(*(i*k for i in c),1)
  link(q.outputs[0],mix.inputs[0]);link(mix.outputs[0],p.inputs['Base Color'])
  bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.32;bump.inputs['Distance'].default_value=.007
  link(q.outputs[0],bump.inputs['Height']);link(bump.outputs[0],p.inputs['Normal'])
 return m
stucco=mat('Cal',(.77,.71,.59),38);stone=mat('Travertino',(.43,.39,.32),9)
black=mat('Basalto',(.024,.029,.031),16);soil=mat('Tierra',(.065,.04,.023),27)
oak=[mat('Teca',(.32*f,.134*f,.049*f),21,True) for f in (.67,.87,1,1.19)]
glass=mat('Vidrio',(.47,.67,.7));bs=glass.node_tree.nodes.get('Principled BSDF')
bs.inputs['Transmission Weight'].default_value=.91;bs.inputs['Roughness'].default_value=.055
for o in s.objects:
 if o.name.startswith(('F02_','F03_','F04_')):o.data.materials[0]=stucco
def box(pos,d,m,r=.006):
 b.ops.mesh.primitive_cube_add(size=1,location=pos);o=b.context.object;o.data.transform(__import__('mathutils').Matrix.Diagonal((*d,1)));o.data.materials.append(m)
 if r:
  mod=o.modifiers.new('Arista','BEVEL');mod.width=r;mod.segments=2
 return o
def wall(x,x2,z,z2):
 o=box(((x+x2)/2,.1,(z+z2)/2),(x2-x,.2,z2-z),stucco)
 if assembly:o.name='F01_revestimiento'

wall(0,.62,0,2.8);wall(.62,3.56,0,.71);wall(.62,3.56,2.35,2.8);wall(3.56,5.4,0,2.8);wall(5.4,6.4,2.1,2.8);wall(6.4,8,0,2.8)
for x in [.65,1.61,2.57,3.53]:box((x,.045,1.53),(.055,.14,1.64),black)
for z in [.74,2.32]:box((2.09,.045,z),(2.94,.14,.065),black)
front_glass=box((2.09,.08,1.53),(2.87,.009,1.53),glass,0 if assembly else .006)
if assembly:front_glass.name='Ventana frente'
box((2.09,-.035,.693),(3.12,.36,.057),stone)
side_glass=box((.095,1.60,1.55),(.01,1.37,1.06),glass,0 if assembly else .006)
if assembly:side_glass.name='Ventana lateral'
canopy=box((4,-.02,2.87),(9.15,1.94,.185),black);canopy.name='C01_alero'
soffit=box((4,-.5,2.752),(9.08,.94,.055),oak[2]);soffit.name='C01_sofito'
cap=box((4,3,2.98),(9.17,8.0,.066),stone);cap.name='C01_acabado'
for x in [-.48,8.48]:box((x,-.83,1.08),(.092,.092,3.29),black)
box((4,-.4,-.30),(8,.81,.40),black)
box((4,3,-.34),(8,6,.34),black)
box((4,-.49,-.095),(8.2,.98,.17),stone)
box((5.9,-1.28,-.065),(2.08,.62,.126),stone,.012)
for j in range(2):box((5.9,-1.78-.39*j,-.225-.16*j),(2.08,.39,.126),stone,.012)
for y,z,d in [(-1.27,-.30,.57),(-1.76,-.38,.39),(-2.13,-.45,.32)]:box((5.9,y,z),(1.9,d,.34 if y>-1.4 else .20),black)
for x0,count in [(3.72,18),(6.44,17)]:
 for j in range(count):box((x0+.09*j,-.045,1.35),(.071,.075,2.7),random.choice(oak))
if integrated:
 # Open door leaf: hinged at left jamb; clear central entrance for walkthrough.
 door=box((5.46,.57,1.04),(.075,.947,2.08),oak[2]);door.name='Puerta entrada abierta'
 box((5.38,.92,1.08),(.04,.033,.30),black)
else:
 box((5.9,.055,1.04),(.947,.075,2.08),black)
 for j in range(9):box((5.488+j*.103,-.002,1.04),(.1,.04,2.06),random.choice(oak))
 box((6.22,-.083,1.08),(.033,.05,.83),black)
box((4,2,-.523),(80,80,.08),soil,0)
for j in range(10):box((5.9,-2.67-j*.65,-.492),(1.68,.57,.066),stone)
box((4,10,.48),(40,.18,1.94),stone)
box((-6,0,1),(.18,30,3),stone)
b.ops.object.text_add(location=(4.61,-.10,1.45),rotation=(pi/2,0,0))
o=b.context.object;o.data.body="48";o.data.extrude=.018;o.data.size=.32;o.data.materials.append(stucco)
def light(kind,loc,energy,c,target):
 b.ops.object.light_add(type=kind,location=loc);o=b.context.object;o.data.energy=energy;o.data.color=c;o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
for x in [1.8,4.6,5.9,7.2]:
 box((x,-.4,2.705),(.105,.105,.04),black)
 o=light('SPOT',(x,-.4,2.67),52,(1,.54,.26),(x,0,1));o.data.spot_size=1.3;o.data.spot_blend=.8
light('AREA',(2,1.6,2.65),90,(1,.61,.31),(2,1,0))
light('SUN',(-6,-8,5),5.2,(1,.78,.52),(0,0,0)).data.angle=.068
s.world.node_tree.nodes.get('Background').inputs[1].default_value=.57
green=[mat('Hoja',(f*.33,f,.022*f+.008)) for f in (.043,.085,.12,.19,.32,.45)]
verts=[];faces=[];idx=[]
def leaf(a,v,w,h,i):
 k=len(verts)
 for j in range(6):
  t=j/5;mid=a+t*v+V((0,0,h*t*(1-t)*4))
  for sign in [-1,1]:verts.append(mid+w*(sign*(.012+sin(t*pi)**.72)))
  if j:
   l=k+j*2;faces.append((l-2,l-1,l+1,l));idx.append(i)
def bush(x,y,z,r,n):
 for _ in range(n):
  a=R(0,6.28);l=r*R(.33,1.3)
  leaf(V((x,y,z)),V((l*cos(a),l*sin(a),R(.01,r*1.7))),V((-sin(a),cos(a),.12))*r*R(.032,.126),l*.47,random.randrange(5))
for _ in range(120 if integrated else 310):
 x=R(-5,13);y=R(-8,-.98)
 if abs(x-5.9)<1.19:continue
 bush(x,y,-.49,R(.12,.61) if y>-2.1 or x<.1 or x>8 else R(.035,.16),24)
for j in range(42):bush(R(-4,-.4),R(-1,7),-.48,R(.42,1),36)
for _ in range(8000 if integrated else 29000):
 x,y=R(-4,11),R(-9,-.9)
 if abs(x-5.9)<.88:continue
 k=len(verts);verts.extend([(x,y,-.49),(x+.026,y,-.49),(x+R(-.05,.07),y+.03,R(-.46,-.35))]);faces.append((k,k+1,k+2));idx.append(random.randrange(5))
bark=mat('Corteza',(.113,.069,.042),25,True)
def branch(a,d,r,level):
 end=a+d
 b.ops.mesh.primitive_cone_add(vertices=9,radius1=r,radius2=r*.62,depth=d.length+.07,location=a+d*.5)
 o=b.context.object;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(bark)
 if level:
  for j in range(3):
   ang=2.094*j+R(-1.35,1.35)
   branch(end,d*.52+V((cos(ang),sin(ang),R(.14,.85)))*d.length*R(.32,.71),r*.58,level-1)
 else:
  for _ in range(45 if integrated else 225):
   angle=R(0,6.28)
   p=end+V((R(-.62,.62),R(-.62,.62),R(-.4,.45)))
   k=len(verts);v=V((cos(angle),sin(angle),R(-.55,.56)))*R(.1,.29);w=V((-sin(angle),cos(angle),R(-.6,.6)))*.065
   verts.extend((p,p+v*.45+w,p+v,p+v*.45-w));faces.append((k,k+1,k+2,k+3));idx.append(random.randrange(6))
for x,y in [(-2.85,-2.1),(10.2,-1.1),(-3,4),(1,8),(5,8),(9,8),(-4,9),(11,1),(11,7),(-3,2),(-3,6),(12,4)]:
 branch(V((x,y,-.49)),V((R(-.5,.5),.15,R(1.63,2.55))),.175,2 if integrated else 3)
for _ in range(90):
 bush(R(8.8,15),R(.5,9),-.48,R(.55,1.75),26)
mesh=b.data.meshes.new('Jardin');mesh.from_pydata(verts,[],faces)
for m in green:mesh.materials.append(m)
mesh.polygons.foreach_set('material_index',idx)
s.collection.objects.link(b.data.objects.new('Jardin',mesh))
b.ops.object.camera_add(location=(-2.65,-13.5,1.48))
cam=s.camera=b.context.object;cam.data.lens=39;cam.rotation_euler=(V((3.77,.28,1.27))-cam.location).to_track_quat('-Z','Y').to_euler()
cloth=mat('Cortina',(.74,.66,.52),55)
for j in range(40):
 x=.64+j*.073
 if 1.48<x<2.83:continue
 box((x,.31+.035*sin(j*1.57),1.47),(.084,.085,1.94),cloth,.038)
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=int(args[2]);s.cycles.adaptive_threshold=.025;s.cycles.use_denoising=bool(getattr(__import__('_cycles'),'with_openimagedenoise',False));s.cycles.max_bounces=4
s.render.resolution_x=int(args[1]);s.render.resolution_y=int(args[1])*9//16;s.render.resolution_percentage=100
s.view_settings.view_transform='AgX';s.view_settings.exposure=.22;s.render.filepath=str(out/'jardin.png')
if integrated:
 # Improve existing furniture surface response without changing the base room plan.
 for m in list(b.data.materials):
  if m.name.split('.')[0] not in ('Roble','Lino','Salvia','Arcilla','Alfombra','Pavimento'):continue
  p=m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
  if not p:continue
  name=m.name.split('.')[0];p.inputs['Roughness'].default_value=.82 if name in ('Lino','Salvia','Alfombra') else .52
  nodes=m.node_tree.nodes;links=m.node_tree.links
  coord=nodes.new('ShaderNodeTexCoord');noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=110 if name in ('Lino','Salvia','Alfombra') else 35
  links.new(coord.outputs['Object'],noise.inputs['Vector'])
  bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.22;bump.inputs['Distance'].default_value=.003
  links.new(noise.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],p.inputs['Normal'])
 # Fixed warm area lights for interior; preserve natural window light.
 light('AREA',(6.0,2.8,2.55),65,(1,.84,.69),(6,2.8,.6)).data.size=1.3
 light('AREA',(5.8,5.0,2.55),70,(1,.88,.74),(5.8,5,.7)).data.size=1.0
 b.ops.object.select_all(action='DESELECT')
 if not assembly:
  sys.path.insert(0,str(Path(__file__).resolve().parent))
  from studio_mesh_audit import audit
  report=audit()
  (out/'audit.json').write_text(json.dumps(report,indent=2))
  if report['missing_images']:raise ValueError('Missing image assets')
  b.ops.wm.save_as_mainfile(filepath=str(out/'demo.blend'),compress=True)
  b.ops.export_scene.gltf(filepath=str(out/'demo.glb'),export_format='GLB',export_apply=True)
  b.ops.render.render(write_still=True)
  # Human-eye views: camera stays inside the envelope; no roof deletion.
  for name,pos,target in [('sala',(4.35,1.05,1.58),(7.1,3.25,1.05)),('cocina',(6.1,3.25,1.58),(5.9,5.5,1.3)),('habitacion',(2.85,2.8,1.58),(1.35,.65,.82))]:
   cam.location=pos;cam.rotation_euler=(V(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=24
   s.render.filepath=str(out/(name+'.png'));b.ops.render.render(write_still=True)
else:
 b.ops.wm.save_as_mainfile(filepath=str(out/'jardin.blend'),compress=True)
 b.ops.render.render(write_still=True)
