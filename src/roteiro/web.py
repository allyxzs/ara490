"""Interface web: um mapa rodoviário dobrável aberto sobre a mesa.

Papel creme com vincos de dobra, rota riscada à caneta vermelha,
alfinetes numerados e anotações à mão nas margens. Sem fontes nem
recursos externos: tudo desenhado com CSS/SVG e fontes do sistema.
"""

from __future__ import annotations

import html
import json

from .core import DEMO, demo, fmt_brl, fmt_num
from .grafico import projetar


def _e(texto):
    return html.escape(str(texto), quote=True)


def _mapa_svg(a):
    pontos = projetar(a["paradas"], 50, 40, 620, 330)
    partes = [
        '<svg id="mapa" viewBox="0 0 720 420" role="img" '
        'aria-label="Mapa esquemático da rota">',
        # curvas de nível e rio desenhados à mão
        '<path d="M-10 330 C140 280 210 360 360 315 S610 250 730 300" fill="none" '
        'stroke="#7fa8c9" stroke-width="7" stroke-linecap="round" opacity=".65"/>',
        '<path d="M-10 90 C160 130 300 40 470 95 S650 150 730 110" fill="none" '
        'stroke="#cbbd93" stroke-width="2" stroke-dasharray="7 6"/>',
        '<path d="M60 430 C150 300 120 190 230 90 S420 -10 520 -20" fill="none" '
        'stroke="#d9c27a" stroke-width="9" opacity=".55"/>',
        '<path d="M-10 210 C200 190 430 240 730 185" fill="none" '
        'stroke="#e3d3a1" stroke-width="11" opacity=".6"/>',
        '<g stroke="#b9c4a5" stroke-width="1.4" fill="none" opacity=".8">'
        '<ellipse cx="150" cy="120" rx="90" ry="42"/>'
        '<ellipse cx="150" cy="120" rx="58" ry="26"/>'
        '<ellipse cx="580" cy="330" rx="105" ry="45"/>'
        '<ellipse cx="580" cy="330" rx="66" ry="27"/></g>',
        '<text x="676" y="34" class="rosa">N ↑</text>',
    ]
    if len(pontos) > 1:
        caminho = " ".join(f"{x:.1f},{y:.1f}" for x, y in pontos)
        partes.append(f'<polyline id="rota" points="{caminho}" fill="none" '
                      'stroke="#b3271e" stroke-width="3.5" stroke-linecap="round" '
                      'stroke-linejoin="round"/>')
    partes.append('<g id="alfinetes">')
    for i, (p, (x, y)) in enumerate(zip(a["paradas"], pontos), 1):
        ancora = "start" if x < 520 else "end"
        dx = 17 if ancora == "start" else -17
        dy = -16 if i % 2 else 24  # alterna para vizinhas não colidirem
        partes.append(
            f'<g class="alfinete"><ellipse cx="{x:.1f}" cy="{y + 13:.1f}" rx="10" ry="3.5" '
            f'fill="#000" opacity=".18"/><circle cx="{x:.1f}" cy="{y:.1f}" r="12" '
            f'fill="#b3271e" stroke="#fff8e7" stroke-width="2.5"/>'
            f'<text x="{x:.1f}" y="{y + 4.5:.1f}" class="num">{i}</text>'
            f'<text x="{x + dx:.1f}" y="{y + dy:.1f}" class="rotulo" '
            f'text-anchor="{ancora}">{_e(p["nome"])}</text>'
            f'<text x="{x + dx:.1f}" y="{y + dy + 15:.1f}" class="rotulo-dia" '
            f'text-anchor="{ancora}">dia {p["dia"]}</text></g>')
    partes.append("</g></svg>")
    return "".join(partes)


def pagina():
    a = demo()
    orc = a["orcamento"]
    chk = a["checklist"]
    maior = max((c["valor"] for c in orc["categorias"]), default=1.0) or 1.0

    paradas_html = "".join(
        f'<li><span class="pin">{i}</span><div><strong>{_e(p["nome"])}</strong> '
        f'<small>dia {p["dia"]} · {fmt_num(p["lat"], 4)}, {fmt_num(p["lon"], 4)}</small>'
        + (f'<em>{_e(p["notas"])}</em>' if p["notas"] else "")
        + "</div></li>"
        for i, p in enumerate(a["paradas"], 1))

    trechos_html = "".join(
        f'<tr><td>{_e(t["de"])} → {_e(t["para"])}</td>'
        f'<td class="n">{fmt_num(t["km"])} km</td>'
        f'<td class="n">{fmt_num(t["rumo_graus"], 1)}° {_e(t["ponto_cardeal"])}</td>'
        f'<td class="n">~{fmt_num(t["horas_estimadas"])} h</td></tr>'
        for t in a["trechos"])

    dias_html = "".join(
        f'<div class="dia"><h3>Dia {d["dia"]}</h3><p>'
        + (_e(", ".join(d["paradas"])) if d["paradas"] else "sem paradas")
        + f'</p><small>{fmt_num(d["km_chegada"])} km de chegada</small></div>'
        for d in a["dias"])

    orc_html = "".join(
        f'<tr><td>{_e(c["categoria"])}</td><td class="barra">'
        f'<span style="width:{100.0 * c["valor"] / maior:.1f}%"></span></td>'
        f'<td class="n">{fmt_brl(c["valor"])}</td>'
        f'<td class="n">{fmt_num(c["percentual"], 1)}%</td></tr>'
        for c in orc["categorias"])

    chk_html = "".join(
        f'<li><label><input type="checkbox" class="chk"'
        f'{" checked" if item["feito"] else ""}> {_e(item["item"])}</label></li>'
        for item in chk["itens"])

    estado = json.dumps(DEMO, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 490 Roteiro — mapa rodoviário dobrável</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;padding:26px 14px 44px;background:#33523f;
 background-image:repeating-linear-gradient(93deg,#00000014 0 2px,transparent 2px 90px),
 repeating-linear-gradient(2deg,#ffffff0d 0 1px,transparent 1px 64px);
 font-family:Georgia,'Times New Roman',serif;color:#274156}}
.folha{{position:relative;max-width:1160px;margin:0 auto;background:#f4ecd8;
 background-image:linear-gradient(90deg,transparent 24.7%,#0000001c 25%,#ffffff70 25.35%,transparent 25.8%),
 linear-gradient(90deg,transparent 49.7%,#0000001c 50%,#ffffff70 50.35%,transparent 50.8%),
 linear-gradient(90deg,transparent 74.7%,#0000001c 75%,#ffffff70 75.35%,transparent 75.8%),
 linear-gradient(0deg,transparent 49.6%,#00000014 50%,#ffffff59 50.4%,transparent 50.9%),
 radial-gradient(ellipse at 18% 8%,#fff9e8,transparent 55%);
 box-shadow:0 18px 44px #0009,0 3px 0 #d8c9a3;padding:0 0 30px;overflow:hidden}}
.capa{{display:flex;flex-wrap:wrap;gap:8px 22px;align-items:baseline;
 background:linear-gradient(#274156,#1d3247);color:#f4ecd8;padding:16px 30px 13px;
 border-bottom:6px solid #b3271e}}
.capa .num-ara{{font-family:'Trebuchet MS',Verdana,sans-serif;letter-spacing:.22em;
 font-size:12px;text-transform:uppercase;color:#e8c87a}}
.capa h1{{margin:0;font-size:44px;letter-spacing:.04em;font-variant:small-caps}}
.capa p{{margin:0;font-style:italic;color:#d9e2ea}}
.selo{{margin-left:auto;border:2px solid #e8c87a;border-radius:50%;width:78px;height:78px;
 display:grid;place-items:center;text-align:center;font-size:11px;line-height:1.25;
 transform:rotate(8deg);color:#e8c87a;font-family:'Trebuchet MS',sans-serif}}
.margem{{font-family:'Segoe Script','Bradley Hand','Comic Sans MS',cursive;color:#2456a6}}
.nota-topo{{position:absolute;right:26px;top:118px;transform:rotate(3deg);font-size:17px;z-index:3}}
.nota-rota{{position:absolute;left:30px;bottom:16px;transform:rotate(-2deg);
 color:#b3271e;font-size:16px}}
main{{padding:20px 30px 8px}}
h2{{font-variant:small-caps;letter-spacing:.06em;border-bottom:2px solid #274156;
 padding-bottom:3px;margin:26px 0 12px;font-size:22px}}
.titulo-roteiro{{font-size:24px;margin:4px 0 2px}}
.legenda{{font-size:13.5px;color:#6b5b3e;font-style:italic;margin:0 0 12px}}
.grade{{display:grid;grid-template-columns:minmax(0,1.9fr) minmax(250px,1fr);gap:22px}}
.mapa-caixa{{border:2px solid #274156;background:#efe4c6;position:relative;
 background-image:repeating-linear-gradient(0deg,#27415612 0 1px,transparent 1px 56px),
 repeating-linear-gradient(90deg,#27415612 0 1px,transparent 1px 56px)}}
#mapa{{display:block;width:100%;height:auto}}
#mapa .num{{fill:#fff8e7;font:bold 12px 'Trebuchet MS',sans-serif;text-anchor:middle}}
#mapa .rotulo{{fill:#274156;font:bold 15px Georgia,serif}}
#mapa .rotulo-dia{{fill:#6b5b3e;font:italic 12px Georgia,serif}}
#mapa .rosa{{fill:#274156;font:bold 17px Georgia,serif}}
.escala{{display:flex;justify-content:space-between;padding:5px 10px;font-size:12px;
 color:#6b5b3e;border-top:1px solid #27415666;font-family:'Trebuchet MS',sans-serif}}
.indice{{border:1.5px solid #8a7648;padding:12px 16px;background:#f8f1dc;align-self:start}}
.indice h2{{margin-top:2px;font-size:18px}}
.indice ol{{list-style:none;margin:0;padding:0}}
.indice li{{display:flex;gap:10px;padding:7px 0;border-bottom:1px dotted #8a7648}}
.indice li:last-child{{border-bottom:0}}
.pin{{flex:0 0 24px;height:24px;border-radius:50%;background:#b3271e;color:#fff8e7;
 display:grid;place-items:center;font:bold 13px 'Trebuchet MS',sans-serif;
 box-shadow:2px 3px 3px #0004}}
.indice small,.indice em{{display:block;color:#6b5b3e;font-size:12.5px}}
.indice em{{font-family:'Segoe Script','Comic Sans MS',cursive;color:#2456a6;font-size:14px}}
.totais{{display:flex;flex-wrap:wrap;gap:10px;margin-top:14px}}
.totais div{{border:1.5px solid #274156;padding:8px 14px;background:#fff8e7;min-width:150px}}
.totais b{{display:block;font-size:21px;color:#b3271e}}
.totais span{{font-size:12px;text-transform:uppercase;letter-spacing:.08em;color:#6b5b3e;
 font-family:'Trebuchet MS',sans-serif}}
table{{border-collapse:collapse;width:100%;font-size:15px}}
th{{text-align:left;font-variant:small-caps;letter-spacing:.05em;border-bottom:2px solid #274156;padding:5px 8px}}
td{{border-bottom:1px dotted #8a7648;padding:6px 8px}}
td.n,th.n{{text-align:right;font-variant-numeric:tabular-nums}}
td.barra{{width:34%}}td.barra span{{display:block;height:12px;background:#2e6f5e}}
.dias{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}}
.dia{{border:1.5px solid #8a7648;background:#f8f1dc;padding:10px 14px;
 box-shadow:3px 3px 0 #d8c9a3}}
.dia h3{{margin:0 0 4px;color:#b3271e;font-variant:small-caps}}
.dia p{{margin:0 0 4px}}.dia small{{color:#6b5b3e;font-style:italic}}
.duas{{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(240px,1fr);gap:26px}}
.checklist{{list-style:none;margin:0;padding:6px 14px;background:#fffdf4;
 background-image:repeating-linear-gradient(0deg,transparent 0 29px,#a9c3dd 29px 30px);
 border-left:3px double #d88}}
.checklist li{{line-height:30px}}
.checklist input{{accent-color:#b3271e;width:16px;height:16px;vertical-align:-2px}}
form.anotar{{display:flex;flex-wrap:wrap;gap:10px;align-items:end;
 border:1.5px dashed #2456a6;padding:14px;background:#f8f1dc}}
form.anotar label{{display:grid;gap:3px;font-size:12.5px;text-transform:uppercase;
 letter-spacing:.07em;color:#6b5b3e;font-family:'Trebuchet MS',sans-serif}}
form.anotar input{{font:16px Georgia,serif;padding:6px 8px;border:0;border-bottom:2px solid #2456a6;
 background:transparent;color:#1d3247;width:150px}}
form.anotar input[type=number]{{width:104px}}
button{{font:bold 15px Georgia,serif;background:#b3271e;color:#fff8e7;border:0;
 padding:9px 18px;cursor:pointer;box-shadow:2px 3px 0 #7c1a13}}
button:hover{{background:#c93a30}}
#recado{{min-height:24px;font-size:17px}}
footer{{padding:6px 30px 0;color:#6b5b3e;font-size:13px;font-style:italic}}
@media(max-width:820px){{.grade,.duas{{grid-template-columns:1fr}}
 .nota-topo{{display:none}}.capa h1{{font-size:34px}}main{{padding:16px 16px 4px}}}}
</style>
</head>
<body>
<div class="folha">
<header class="capa">
 <div><div class="num-ara">ARA 490 · agente local</div>
 <h1>Roteiro</h1><p>Dobre o mapa, não o orçamento.</p></div>
 <div class="selo">100%<br>local<br>sem nuvem</div>
</header>
<div class="margem nota-topo">conferir o pedágio! →</div>
<main>
 <p class="titulo-roteiro" id="titulo">{_e(a["titulo"])}</p>
 <p class="legenda">Distâncias estimadas em <strong>linha reta</strong> (haversine) a partir das
 coordenadas informadas — não são distâncias de estrada e nada sai desta máquina.</p>
 <div class="grade">
  <section>
   <div class="mapa-caixa">{_mapa_svg(a)}
    <div class="escala"><span>esquema sem escala cartográfica</span>
    <span>rota à caneta vermelha</span><span>127.0.0.1:4900</span></div>
   </div>
   <div class="totais">
    <div><b id="t-km">{fmt_num(a["total_km"])} km</b><span>em linha reta</span></div>
    <div><b id="t-horas">~{fmt_num(a["horas_estimadas_total"])} h</b><span>deslocamento estimado</span></div>
    <div><b id="t-orc">{fmt_brl(orc["total"])}</b><span>orçamento · {fmt_brl(orc["por_dia"])}/dia</span></div>
    <div><b id="t-chk">{chk["feitos"]}/{chk["total"]}</b><span>checklist ({fmt_num(chk["percentual"], 1)}%)</span></div>
   </div>
  </section>
  <aside class="indice"><h2>Índice de paradas</h2>
   <ol id="lista-paradas">{paradas_html}</ol>
   <p class="margem" style="transform:rotate(-1.5deg)">sair cedo no dia 1!!</p>
  </aside>
 </div>

 <h2>Trechos riscados no mapa</h2>
 <table><thead><tr><th>Trecho</th><th class="n">Linha reta</th>
 <th class="n">Rumo inicial</th><th class="n">Tempo estimado</th></tr></thead>
 <tbody id="lista-trechos">{trechos_html}</tbody></table>

 <h2>Distribuição por dias</h2>
 <div class="dias" id="lista-dias">{dias_html}</div>

 <div class="duas">
  <section><h2>Orçamento por categoria</h2>
   <table><tbody>{orc_html}
   <tr><td><strong>total</strong></td><td></td>
   <td class="n"><strong>{fmt_brl(orc["total"])}</strong></td>
   <td class="n">{fmt_brl(orc["por_dia"])}/dia</td></tr></tbody></table>
  </section>
  <section><h2>Checklist de viagem</h2>
   <ul class="checklist">{chk_html}</ul>
   <p class="margem" id="recado-checklist">{chk["feitos"]} de {chk["total"]} prontos — faltam {len(chk["pendentes"])}.</p>
  </section>
 </div>

 <h2>Anotar uma nova parada na margem</h2>
 <form class="anotar" id="form-parada">
  <label>Nome<input name="nome" required maxlength="80" placeholder="ex.: Ouro Branco"></label>
  <label>Latitude<input name="lat" type="number" step="any" min="-90" max="90" required placeholder="-20.52"></label>
  <label>Longitude<input name="lon" type="number" step="any" min="-180" max="180" required placeholder="-43.69"></label>
  <label>Dia<input name="dia" type="number" min="1" max="365" value="4" required></label>
  <button type="submit">Espetar alfinete</button>
 </form>
 <p class="margem" id="recado" role="status"></p>
</main>
<footer>ARA 490 Roteiro · coordenadas informadas pelo usuário, sem geocodificação externa ·
API local em /api/demo e /api/analise · estimativa em linha reta, confira a estrada de verdade.</footer>
<div class="margem nota-rota">boa viagem!</div>
</div>
<script>
const roteiro = {estado};
const fmt = (v,c=2)=>v.toLocaleString('pt-BR',{{minimumFractionDigits:c,maximumFractionDigits:c}});
function projetar(paradas){{
  const latM = paradas.reduce((s,p)=>s+p.lat,0)/paradas.length;
  const corr = Math.max(.2, Math.cos(latM*Math.PI/180));
  let xs = paradas.map(p=>p.lon*corr), ys = paradas.map(p=>p.lat);
  let [minX,maxX,minY,maxY] = [Math.min(...xs),Math.max(...xs),Math.min(...ys),Math.max(...ys)];
  if(maxX-minX<.2){{minX-=.1;maxX+=.1}} if(maxY-minY<.2){{minY-=.1;maxY+=.1}}
  const fx=(maxX-minX)*.12, fy=(maxY-minY)*.12; minX-=fx;maxX+=fx;minY-=fy;maxY+=fy;
  return paradas.map((p,i)=>[50+(xs[i]-minX)/(maxX-minX)*620, 40+330-(ys[i]-minY)/(maxY-minY)*330]);
}}
function redesenhar(a){{
  document.getElementById('t-km').textContent = fmt(a.total_km)+' km';
  document.getElementById('t-horas').textContent = '~'+fmt(a.horas_estimadas_total)+' h';
  const lista = document.getElementById('lista-paradas'); lista.textContent='';
  a.paradas.forEach((p,i)=>{{
    const li=document.createElement('li');
    const pin=document.createElement('span'); pin.className='pin'; pin.textContent=i+1;
    const div=document.createElement('div');
    const strong=document.createElement('strong'); strong.textContent=p.nome;
    const small=document.createElement('small');
    small.textContent='dia '+p.dia+' · '+fmt(p.lat,4)+', '+fmt(p.lon,4);
    div.append(strong,small); li.append(pin,div); lista.append(li);
  }});
  const corpo=document.getElementById('lista-trechos'); corpo.textContent='';
  a.trechos.forEach(t=>{{
    const tr=document.createElement('tr');
    [t.de+' → '+t.para, fmt(t.km)+' km',
     (t.rumo_graus===null?'—':fmt(t.rumo_graus,1)+'° '+t.ponto_cardeal),
     '~'+fmt(t.horas_estimadas)+' h'].forEach((v,j)=>{{
      const td=document.createElement('td'); if(j)td.className='n'; td.textContent=v; tr.append(td);
    }});
    corpo.append(tr);
  }});
  const dias=document.getElementById('lista-dias'); dias.textContent='';
  a.dias.forEach(d=>{{
    const div=document.createElement('div'); div.className='dia';
    const h=document.createElement('h3'); h.textContent='Dia '+d.dia;
    const p=document.createElement('p'); p.textContent=d.paradas.join(', ')||'sem paradas';
    const s=document.createElement('small'); s.textContent=fmt(d.km_chegada)+' km de chegada';
    div.append(h,p,s); dias.append(div);
  }});
  const svg=document.getElementById('mapa');
  const pts=projetar(a.paradas);
  let rota=document.getElementById('rota');
  if(!rota){{rota=document.createElementNS('http://www.w3.org/2000/svg','polyline');
    rota.id='rota'; rota.setAttribute('fill','none'); rota.setAttribute('stroke','#b3271e');
    rota.setAttribute('stroke-width','3.5'); svg.insertBefore(rota,document.getElementById('alfinetes'));}}
  rota.setAttribute('points',pts.map(p=>p[0].toFixed(1)+','+p[1].toFixed(1)).join(' '));
  const grupo=document.getElementById('alfinetes'); grupo.textContent='';
  const NS='http://www.w3.org/2000/svg';
  a.paradas.forEach((p,i)=>{{
    const [x,y]=pts[i];
    const c=document.createElementNS(NS,'circle');
    c.setAttribute('cx',x);c.setAttribute('cy',y);c.setAttribute('r',12);
    c.setAttribute('fill','#b3271e');c.setAttribute('stroke','#fff8e7');c.setAttribute('stroke-width','2.5');
    const n=document.createElementNS(NS,'text');
    n.setAttribute('x',x);n.setAttribute('y',y+4.5);n.setAttribute('class','num');n.textContent=i+1;
    const r=document.createElementNS(NS,'text');
    const ancora=x<520?'start':'end';
    r.setAttribute('x',x+(ancora==='start'?17:-17));r.setAttribute('y',y-6);
    r.setAttribute('class','rotulo');r.setAttribute('text-anchor',ancora);r.textContent=p.nome;
    grupo.append(c,n,r);
  }});
}}
document.getElementById('form-parada').addEventListener('submit', async (ev)=>{{
  ev.preventDefault();
  const f=new FormData(ev.target);
  roteiro.paradas.push({{nome:f.get('nome'),lat:Number(f.get('lat')),
    lon:Number(f.get('lon')),dia:Number(f.get('dia')),notas:''}});
  const recado=document.getElementById('recado');
  try{{
    const resp=await fetch('/api/analise',{{method:'POST',
      headers:{{'Content-Type':'application/json'}},body:JSON.stringify(roteiro)}});
    const dados=await resp.json();
    if(!resp.ok) throw new Error(dados.erro||('HTTP '+resp.status));
    redesenhar(dados);
    recado.textContent='alfinete espetado: '+dados.paradas.length+' paradas, '+
      fmt(dados.total_km)+' km em linha reta.';
    ev.target.reset(); ev.target.dia.value=roteiro.paradas[roteiro.paradas.length-1].dia;
  }}catch(e){{ roteiro.paradas.pop(); recado.textContent='ops: '+e.message; }}
}});
document.querySelectorAll('.chk').forEach(c=>c.addEventListener('change',()=>{{
  const caixas=[...document.querySelectorAll('.chk')];
  const feitos=caixas.filter(x=>x.checked).length;
  document.getElementById('t-chk').textContent=feitos+'/'+caixas.length;
  document.getElementById('recado-checklist').textContent=
    feitos+' de '+caixas.length+' prontos — faltam '+(caixas.length-feitos)+'.';
}}));
</script>
</body>
</html>
"""
