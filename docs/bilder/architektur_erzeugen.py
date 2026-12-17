# Erzeugt docs/bilder/architektur.html und architektur.svg (Stil: Skill diagram-design, Standardfarben).
# Aufruf: python3 docs/bilder/architektur_erzeugen.py
import os
HIER = os.path.dirname(os.path.abspath(__file__))
P='#f5f5f5'; INK='#2d3142'; MU='#4f5d75'; AC='#bf4520'; LINK='#2e5aa8'; SOFT='#5a6580'
SANS="'Geist', system-ui, -apple-system, 'Segoe UI', sans-serif"; MONO="'Geist Mono', ui-monospace, 'SFMono-Regular', monospace"
o=[]
def zone(x,y,w,h,label,lw):
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="rgba(45,49,66,0.02)" stroke="rgba(45,49,66,0.10)" stroke-width="0.8"/>')
    o.append(f'<rect x="{x+12}" y="{y+4}" width="{lw}" height="12" rx="2" fill="{P}"/>')
    o.append(f'<text x="{x+12+lw/2}" y="{y+13}" fill="{SOFT}" font-size="7" font-family="{MONO}" text-anchor="middle" letter-spacing="0.14em">{label}</text>')
ST={'focal':('rgba(191,69,32,0.08)',AC,'rgba(191,69,32,0.50)',AC),
    'backend':('#ffffff',INK,'rgba(45,49,66,0.40)',INK),
    'store':('rgba(45,49,66,0.05)',MU,'rgba(79,93,117,0.50)',MU),
    'external':('rgba(45,49,66,0.03)','rgba(45,49,66,0.30)','rgba(45,49,66,0.22)',SOFT),
    'input':('rgba(79,93,117,0.10)',SOFT,'rgba(90,101,128,0.40)',SOFT),
    'optional':('rgba(45,49,66,0.02)','rgba(45,49,66,0.20)','rgba(45,49,66,0.22)',SOFT)}
def node(x,y,w,h,typ,tag,name,sub):
    f,s,ts,tc=ST[typ]; dash=' stroke-dasharray="4,3"' if typ=='optional' else ''
    tw=len(tag)*5+10
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{P}"/>')
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{f}" stroke="{s}" stroke-width="1"{dash}/>')
    o.append(f'<rect x="{x+8}" y="{y+8}" width="{tw}" height="12" rx="2" fill="transparent" stroke="{ts}" stroke-width="0.8"/>')
    o.append(f'<text x="{x+8+tw/2}" y="{y+17}" fill="{tc}" font-size="7" font-family="{MONO}" text-anchor="middle" letter-spacing="0.08em">{tag}</text>')
    o.append(f'<text x="{x+w/2}" y="{y+40}" fill="{INK}" font-size="12" font-weight="600" font-family="{SANS}" text-anchor="middle">{name}</text>')
    o.append(f'<text x="{x+w/2}" y="{y+55}" fill="{MU}" font-size="9" font-family="{MONO}" text-anchor="middle">{sub}</text>')
def label(cx,y,text,color=MU):
    w=len(text)*5+8
    o.append(f'<rect x="{cx-w/2}" y="{y}" width="{w}" height="12" rx="2" fill="{P}"/>')
    o.append(f'<text x="{cx}" y="{y+9}" fill="{color}" font-size="8" font-family="{MONO}" text-anchor="middle" letter-spacing="0.08em">{text}</text>')
def arrow(d,color=MU,marker='arrow',dash=False,width=1.2):
    da=' stroke-dasharray="4,3"' if dash else ''
    o.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{1 if dash else width}"{da} marker-end="url(#{marker})"/>')

# Zonen
zone(24,48,864,144,'IM ALLTAG · LAPTOP',112)
zone(24,252,864,116,'EINMALIG · HERSTELLUNG',132)
# Pfeile (vor Knoten)
Y1=108; Y2=284; H=64; m1=Y1+32; m2=Y2+32
arrow(f'M 192,{m1} H 246'); label(220,m1-18,'ROHTEXT')
arrow(f'M 416,{m1} H 470',LINK,'arrow-link'); label(444,m1-18,'HTTP',LINK)
arrow(f'M 656,{m1} H 710'); label(684,m1-18,'SAUBER')
arrow(f'M 332,{Y1} V 100 Q 332,92 340,92 H 780 Q 788,92 788,100 V {Y1}',dash=True); label(560,74,'NACH 1 S: ROHTEXT')
arrow(f'M 192,{m2} H 246'); label(220,m2-18,'DIKTATE')
arrow(f'M 416,{m2} H 470'); label(444,m2-18,'PAARE')
arrow(f'M 656,{m2} H 710'); label(684,m2-18,'ADAPTER')
arrow(f'M 740,{Y2} V 236 Q 740,228 732,228 H 608 Q 600,228 600,220 V {Y1+H}'); label(648,196,'MODELL')
arrow(f'M 116,{Y2+H} V 444 Q 116,452 124,452 H 710',dash=True); label(412,434,'150 EINGEFROREN')
arrow(f'M 788,{Y2+H} V 418'); label(820,382,'TESTEN')
# Knoten
node(40,Y1,152,H,'external','APP','Hex','Spracherkennung')
node(248,Y1,168,H,'backend','TS','Transformation','hex.config.ts')
node(472,Y1,184,H,'focal','GPU','llama-server','LoRA-16 · Lookup · CUDA')
node(712,Y1,152,H,'external','OUT','Text im Fenster','eingefügt')
node(40,Y2,152,H,'store','DATA','Diktat-Verlauf','eigene Diktate')
node(248,Y2,168,H,'external','API','Lehrer: Claude','3.197 Paare')
node(472,Y2,184,H,'focal','GPU','LoRA-Training','Server-GPU · 4,5 min')
node(712,Y2,152,H,'backend','GGUF','Export','Q8_0 · 2,0 GB')
node(712,420,152,H,'optional','TEST','Messung','WER · Zeit')
# Legende
L=512
o.append(f'<line x1="40" y1="{L}" x2="920" y2="{L}" stroke="rgba(45,49,66,0.10)" stroke-width="0.8"/>')
o.append(f'<text x="40" y="{L+16}" fill="{MU}" font-size="8" font-family="{MONO}" letter-spacing="0.18em">LEGENDE</text>')
items=[('rect','rgba(191,69,32,0.08)',AC,'Kern: lernt / läuft',''),('rect','#ffffff',INK,'Eigener Code',''),('rect','rgba(45,49,66,0.05)',MU,'Daten (lokal)',''),('rect','rgba(45,49,66,0.03)','rgba(45,49,66,0.30)','Extern',''),('drect','rgba(45,49,66,0.02)','rgba(45,49,66,0.20)','Messung',''),('dash','','','Notbremse / Abzweig',''),('link','','','HTTP-Aufruf','')]
x=40
for k,f,s,t,_ in items:
    if k=='drect': o.append(f'<rect x="{x}" y="{L+28}" width="14" height="10" rx="2" fill="{f}" stroke="{s}" stroke-width="1" stroke-dasharray="4,3"/>'); tx=x+20
    elif k=='rect': o.append(f'<rect x="{x}" y="{L+28}" width="14" height="10" rx="2" fill="{f}" stroke="{s}" stroke-width="1"/>'); tx=x+20
    elif k=='dash': o.append(f'<line x1="{x}" y1="{L+33}" x2="{x+28}" y2="{L+33}" stroke="{MU}" stroke-width="1" stroke-dasharray="4,3" marker-end="url(#arrow)"/>'); tx=x+36
    else: o.append(f'<line x1="{x}" y1="{L+33}" x2="{x+28}" y2="{L+33}" stroke="{LINK}" stroke-width="1.2" marker-end="url(#arrow-link)"/>'); tx=x+36
    o.append(f'<text x="{tx}" y="{L+36}" fill="{MU}" font-size="8.5" font-family="{SANS}">{t}</text>')
    x=tx+len(t)*5+28
body="\n        ".join(o)
svg=f'''<svg viewBox="0 0 960 568" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="architektur-title architektur-desc">
        <title id="architektur-title">Diktat-Aufräumer: Architektur</title>
        <desc id="architektur-desc">Im Alltag schickt Hex jedes Diktat über eine Transformation an einen lokalen llama-server mit dem feingetunten Modell; einmalig wird dieses Modell aus eigenen Diktaten mit einem Lehrermodell erzeugt, auf einem GPU-Server trainiert, exportiert und an 150 eingefrorenen Testdiktaten gemessen.</desc>
        <defs>
          <marker id="arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{MU}"/></marker>
          <marker id="arrow-link" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{LINK}"/></marker>
        </defs>
        <rect width="100%" height="100%" fill="{P}"/>
        {body}
      </svg>'''
html=f'''<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Diktat-Aufräumer: Architektur</title>
  <link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500;600&display=swap" rel="stylesheet">
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: 'Geist', system-ui, sans-serif; background: {P}; color: {INK}; min-height: 100vh;
      display: flex; align-items: center; justify-content: center; padding: 3rem 2rem; }}
    .frame {{ max-width: 1200px; width: 100%; }}
    .diagram-container {{ width: 100%; overflow-x: auto; }}
    .eyebrow {{ font-family: 'Geist Mono', monospace; font-size: 0.66rem; font-weight: 500; letter-spacing: 0.18em;
      text-transform: uppercase; color: {MU}; margin-bottom: 0.5rem; }}
    h1 {{ font-family: 'Instrument Serif', serif; font-size: clamp(1.5rem, 2.4vw + 0.75rem, 2rem); font-weight: 400;
      letter-spacing: -0.02em; line-height: 1.15; margin-bottom: 1.5rem; }}
    svg {{ width: 100%; min-width: 960px; display: block; }}
    @media print {{ .diagram-container {{ overflow-x: visible; }} svg {{ min-width: 0; }} }}
  </style>
</head>
<body>
  <div class="frame">
    <p class="eyebrow">Architektur · Diktat-Aufräumer</p>
    <h1>Diktat-Aufräumer: Architektur</h1>
    <div class="diagram-container">
      {svg}
    </div>
  </div>
</body>
</html>
'''
open(os.path.join(HIER, 'architektur.html'),'w').write(html)
open(os.path.join(HIER, 'architektur.svg'),'w').write('<?xml version="1.0" encoding="UTF-8"?>\n'+svg.replace('\n        ','\n  ').replace('\n      </svg>','\n</svg>')+'\n')
