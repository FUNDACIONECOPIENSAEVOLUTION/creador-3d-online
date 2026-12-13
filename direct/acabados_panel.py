"""Build a self-contained finish selector from a trusted EcoBlend parametric plan."""
from pathlib import Path
import sys, json, html
from xml.etree import ElementTree as ET
from coord48 import read_model, networks, sheet, COLORS
def panel(path):
    spec=read_model(path)
    ET.register_namespace('', 'http://www.w3.org/2000/svg')
    svg=ET.fromstring(sheet(spec,networks(spec)))
    names={'E':'Electricidad','A':'Agua','S':'Desagüe'}
    controls=''
    for key,color in COLORS.items():
        for e in svg:
            if color in (e.get('fill'),e.get('stroke')) or e.text==names[key]:e.set('class',key)
        if networks(spec):
            controls+=f'<label><input type="checkbox" checked data-layer="{key}"> {names[key]}</label>'
    rooms=[e for e in svg if e.get('fill')=='#e5efeb']
    if len(rooms)!=len(spec['rooms']):raise ValueError('Revisar plantilla')
    presets=['#eadac3','#d2e5da','#ded9ed','#cddfeb']
    choices=''
    for j,(el,r) in enumerate(zip(rooms,spec['rooms'])):
        key=r['id'];el.set('id',key);c=presets[j%4];el.set('fill',c)
        choices+=f'<label><input type="color" value="{c}" data-room="{key}">{html.escape(r["name"])}</label>'
    return """<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EcoBlend · Estudio de acabados</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eae8e3;color:#fff;font:16px system-ui;display:grid;grid-template-columns:255px 1fr;min-height:100vh}
aside{background:linear-gradient(155deg,#522138,#221322);padding:26px}small{letter-spacing:3px;color:#f4b698}h2{font-size:21px}h3{font-size:13px;color:#ffcfba;margin:20px 0 8px}
label{display:flex;align-items:center;gap:10px;padding:6px 0}input{accent-color:#cb845d;cursor:pointer}input[type=color]{width:38px;height:32px;padding:0;border:0;background:none}
button{border:0;padding:12px;border-radius:9px;background:#fff1e6;color:#471831;margin:6px 3px 0 0;cursor:pointer}main{align-self:center;padding:2vw;min-width:0}svg{width:100%;height:auto;box-shadow:0 8px 30px #31132a22}
@media(max-width:740px){body{display:flex;flex-direction:column}aside{order:2;padding:14px}main{width:100%}label{display:inline-flex;margin-right:14px}h2{margin:4px 0}}
</style><aside><small>ECOBLEND</small><h2>Estudio de acabados</h2><h3>PISOS POR AMBIENTE</h3>"""+choices+'<h3>CAPAS DEL PLANO</h3>'+controls+"""<p>Las capas solo cambian la vista del plano.</p><button id="save">Guardar colores</button><button id="reset">Restablecer</button></aside><main>"""+ET.tostring(svg,encoding='unicode')+"""</main>
<script>
const all=[...document.querySelectorAll('input')];
function sync(){for(const x of all){
 if(x.dataset.room) document.getElementById(x.dataset.room).setAttribute('fill',x.value);
 else document.querySelectorAll('svg .'+x.dataset.layer).forEach(e=>e.style.display=x.checked?'':'none')
}}
all.forEach(x=>x.oninput=sync);
document.getElementById('reset').onclick=()=>{for(const x of all){if(x.dataset.room)x.value=x.defaultValue;else x.checked=true}sync()};
document.getElementById('save').onclick=()=>{
 const floors=Object.fromEntries(all.filter(x=>x.dataset.room).map(x=>[x.dataset.room,x.value]));
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({version:1,floors},null,2)],{type:'application/json'}));a.download='acabados.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
};sync()
</script></html>"""
if __name__=='__main__':
    path=Path(sys.argv[1]);content=panel(path)
    with path.with_name('acabados.html').open('x',encoding='utf8') as f:f.write(content)