"""Blender 4 · Variante de estudio de Casa 48 Jardín."""
import bpy as b,math,sys,random,bmesh
from mathutils import Vector as V
from pathlib import Path
from math import sin,cos,pi
out,w,samples=sys.argv[sys.argv.index('--')+1:]
out=Path(out).resolve();out.mkdir(exist_ok=True,parents=True)
s=b.context.scene
if not all(s.objects.get(i) for i in ('Jardin','F04_15','C01','I01-P','Sofá')):raise ValueError("Se requiere Casa 48 Jardín original")
if any((out/name).exists() for name in ['luz.blend','sala.png','fachada.png']):raise FileExistsError(out)
random.seed(42)
def obj(name,data,pos):
 o=b.data.objects.new(name,data);s.collection.objects.link(o);o.location=pos;return o
def mat(name,c,scale=0,stretch=(1,1,1),rough=.65):
 m=b.data.materials.new(name);m.use_nodes=True;t=m.node_tree;n=t.nodes;L=t.links.new
 p=n.get("Principled BSDF");p.inputs[0].default_value=(*c,1);p.inputs['Roughness'].default_value=rough
 if scale:
  v=n.new('ShaderNodeVectorMath');v.operation='MULTIPLY';v.inputs[1].default_value=stretch;L(n.new('ShaderNodeTexCoord').outputs['Object'],v.inputs[0])
  q=n.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=scale;q.inputs['Detail'].default_value=4;L(v.outputs[0],q.inputs[0])
  ramp=n.new('ShaderNodeValToRGB')
  for j,k in enumerate((.55,1.34)):
   el=ramp.color_ramp.elements[j];el.position=(.26,.72)[j];el.color=(*(i*k for i in c),1)
  L(q.outputs[0],ramp.inputs[0]);L(ramp.outputs[0],p.inputs[0])
  bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.28;bump.inputs['Distance'].default_value=.006;L(q.outputs[0],bump.inputs['Height']);L(bump.outputs[0],p.inputs['Normal'])
 return m
def shape(name,pos,d,m,r=0,cyl=False):
 mesh=b.data.meshes.new(name);bm=bmesh.new()
 if cyl:bmesh.ops.create_cone(bm,cap_ends=True,segments=48,radius1=d[0]/2,radius2=d[1]/2,depth=d[2])
 else:
  bmesh.ops.create_cube(bm,size=1);bmesh.ops.scale(bm,vec=d,verts=list(bm.verts))
 bm.to_mesh(mesh);bm.free();mesh.materials.append(m);o=obj(name,mesh,pos)
 if r:
  mod=o.modifiers.new('Bisel','BEVEL');mod.width=r;mod.segments=3
 return o
def area(pos,target,power,size,col):
 d=b.data.lights.new('Luz','AREA');d.energy=power;d.size=size;d.color=col;o=obj('Luz',d,pos);o.visible_glossy=False;o.visible_transmission=False;d.shape='RECTANGLE';d.size_y=min(size,1.26);o.rotation_euler=(V(target)-V(pos)).to_track_quat('-Z','Y').to_euler();return o
M=b.data.materials
lime=M['Cal'];dark=M['Basalto'];glass=M['Vidrio']
oak=[mat('Fresno',(.47*k,.264*k,.121*k),24,(1,.07,1),.38) for k in [.76,.91,1,1.1]]
sage=mat('Tapiz',(.095,.223,.186),175)
rug=mat('Yute',(.56,.39,.24),96,(1,2,1))
wool=mat('Algodón',(.84,.73,.57),155)
brass=mat('Latón',(.58,.33,.115),0,rough=.24);brass.node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value=.83
led=mat('Luz cálida',(1,.78,.46));p=led.node_tree.nodes.get('Principled BSDF');p.inputs['Emission Color'].default_value=(1,.68,.32,1);p.inputs['Emission Strength'].default_value=5
for o in list(s.objects):
 if o.type!='MESH' or not o.data.materials:continue
 if o.name.startswith(('Asiento','Sofá','Respaldo','Brazo')):o.data.materials[0]=sage
 if o.name.startswith(('Alfombra','Edredón')):o.data.materials[0]=rug
 if o.name.startswith(('Cojín','Almohada')) and o.data.materials[0].name=='Lino':o.data.materials[0]=wool
 if o.data.materials[0].name=='Roble':o.data.materials[0]=random.choice(oak)
 if o.name.startswith('M0'):o.data.materials[0]=lime
 if o.name.startswith('Tirador'):o.data.materials[0]=brass
 if o.name.startswith('Cojín'):o.rotation_euler[1]=.27;o.rotation_euler[0]=random.uniform(-.22,.22);o.location.x-=.085
for j in range(20):
 x=4.12+(j+.5)*.184
 start=.2
 while start<5.799:
  length=min(5.8-start,random.choice([1.08,1.49,1.94]))
  shape('Parqué',(x,start+length/2,.007),(.183,length-.001,.004),random.choice(oak),.0007)
  start+=length
b.data.objects.remove(s.objects['F04_15'],do_unlink=True)
for y,z,dy,dz in [( .44,1.4,.48,2.8),(5.12,1.4,1.36,2.8),(2.56,.38,3.76,.76),(2.56,2.61,3.76,.38)]:
 shape('Muro',(7.9,y,z),(.2,dy,dz),lime,.004)
for y in (.71,1.94,3.18,4.41):shape('Marco',(7.89,y,1.59),(.1,.052,1.66),dark,.004)
for z in (.79,2.39):shape('Marco',(7.89,2.56,z),(.1,3.76,.055),dark,.003)
shape('Cristal',(7.92,2.56,1.59),(.008,3.69,1.56),glass)
shape('Repisa',(7.83,2.56,.76),(.32,3.8,.045),oak[1],.007)
area((7.72,2.58,1.59),(4,3,.62),140,2.9,(1,.88,.72))
area((5.7,1.2,2.64),(5.7,4,1),52,2,(1,.86,.69))
area((6,5.15,1.76),(6,5.44,.9),32,.65,(1,.64,.32))
shape('Línea LED',(5.91,5.458,1.798),(3.07,.055,.018),led)
for j in range(3):
 x=5.35+j*.68;z=2.13-.19*(j%2)
 shape('Cable',(x,3.7,(2.8+z)/2),(.009,.009,2.8-z),dark)
 shape('Colgante',(x,3.7,z),(.39,.13,.22),brass,.008,True)
 shape('Difusor',(x,3.7,z-.113),(.366,.366,.012),led,.002,True)
 area((x,3.7,z-.14),(x,3.7,0),7,.32,(1,.71,.44))
for j in range(6):
 shape('Cerámica',(4.41+j*.602,5.769,1.368),(.597,.015,.788),M['Travertino'],.002)
for x in [5.26,5.52]:
 shape('Tarro',(x,5.56,1.10),(.17,.17,.26),wool,.016,True)
 shape('Tapa',(x,5.56,1.24),(.18,.18,.024),oak[1],.006,True)
for j in range(2):shape('Libro',(5.99,2.39,.493+.034*j),(.31,.20,.032),[wool,sage][j],.005).rotation_euler[2]=.15+j*.17
for j in range(3):
 shape('Listón',(4.205,2.97,1.64+j*.035),(.018,1.35-j*.27,.022),brass,.004)
# Soft sky gradient for reflections and camera
t=s.world.node_tree;n=t.nodes;L=t.links.new
tex=n.new("ShaderNodeTexCoord");split=n.new("ShaderNodeSeparateXYZ");L(tex.outputs['Normal'],split.inputs[0])
r=n.new("ShaderNodeValToRGB");r.color_ramp.elements[0].color=(.94,.97,1,1);r.color_ramp.elements[1].position=.56;r.color_ramp.elements[1].color=(.24,.48,.86,1)
slope=n.new('ShaderNodeMath');slope.operation='MULTIPLY';slope.inputs[1].default_value=-1;L(split.outputs[2],slope.inputs[0]);L(slope.outputs[0],r.inputs[0]);bg=n.get('Background');L(r.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.87
for o in s.objects:
 if o.type=='LIGHT' and o.data.type=='SUN':
  o.rotation_euler=V((7,7,-4.6)).to_track_quat('-Z','Y').to_euler();o.data.energy=4.5;o.data.angle=.09
 if o.name=='Jardin':
  for v in o.data.vertices:
   if -.48<v.co.z<-.34 and v.co.y<-2.25:v.co.z=-.48+(v.co.z+.48)*.52
 if o.name.startswith('Hoja'):o.data.materials[0]=M['Hoja.003']
 if o.name.startswith('Frente alto'):o.data.materials[0]=oak[2]
shape('Grifo',(4.94,5.65,1.145),(.034,.034,.36),brass,.005,True)
shape('Grifo',(4.94,5.53,1.313),(.034,.27,.036),brass,.009)
shape('Grifo',(4.94,5.41,1.27),(.035,.035,.085),brass,.004,True)
shape('Fregadero',(4.94,5.41,.973),(.64,.417,.014),dark,.005)
for j in range(10):
 shape('Panel',(4.16,2.13+.125*j,1.67),(.065,.09,2.23),oak[j%4],.006)
for j in range(4):
 x=3.72+j*.255
 shape('Macetero',(x,-.5,.12),(.245,.22,.29),M['Travertino'],.012)
 for i in range(13):
  a=i*2.4
  o=shape('Brote',(x+.076*cos(a),-.5+.076*sin(a),.41),(.069,.012,random.uniform(.31,.54)),M['Hoja.003'],0,True)
  o.rotation_euler=(0,.54,a)
cam=s.camera;cam.location=(-1.1,-13.1,1.24);cam.rotation_euler=(V((4,.37,1.31))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=42;cam.name='Fachada'
inside=obj('Sala',b.data.cameras.new('Interior'),(4.51,.255,1.29));inside.data.lens=19
inside.rotation_euler=(V((6.5,3.85,1.06))-inside.location).to_track_quat('-Z','Y').to_euler()
s.view_settings.exposure=.04
s.render.resolution_x=int(w);s.render.resolution_y=int(w)*9//16;s.cycles.samples=int(samples);s.cycles.adaptive_threshold=.025
s.cycles.max_bounces=7;s.cycles.sample_clamp_indirect=3
s.render.use_compositing=True;s.use_nodes=True
tree=s.node_tree;tree.nodes.clear()
rl=tree.nodes.new('CompositorNodeRLayers');rl.location=(-400,0)
bil=tree.nodes.new('CompositorNodeBilateralblur');bil.sigma_color=.16;bil.sigma_space=1.7;bil.iterations=1
comp=tree.nodes.new('CompositorNodeComposite');comp.location=(240,0)
for pin in bil.inputs:tree.links.new(rl.outputs[0],pin)
tree.links.new(bil.outputs[0],comp.inputs[0])
s.render.filepath='//sala.png';s.camera=inside
b.ops.wm.save_as_mainfile(filepath=str(out/'luz.blend'),compress=True)
for cp,name in [(inside,'sala'),(cam,'fachada')]:
 s.camera=cp
 if name=='fachada':s.cycles.samples=max(12,int(samples)*2//3);bil.sigma_color=.095
 s.render.filepath=str(out/(name+'.png'));b.ops.render.render(write_still=True)
