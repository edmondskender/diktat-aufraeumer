#!/usr/bin/env python3
"""Lokale Prüfseite mit Abspielknopf (Entscheidungen 50 und 54), nur auf diesem Rechner erreichbar.

  python3 pruefseite.py      dann http://127.0.0.1:5066 öffnen

Test:     50 Diktate anhören, Gemini-Entwurf korrigieren  -> data/test2_referenz.jsonl
Strittig: Fassung A, B oder eigene wählen                 -> data/strittig_entscheidungen.jsonl
Training: alle Labels der echten Diktate, freiwillig       -> dieselbe Datei; die Fassung des Nutzers hat Vorrang
Jede Speicherung ist sofort auf der Platte; Unterbrechen und Weitermachen ist jederzeit möglich.
"""

import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from gemeinsam import DATEN, lese_jsonl
from strittig import HOECHSTENS, aufteilen

PORT = 5066
AUDIO = DATEN / "hex-spiegel/history-audio"
REFERENZ = DATEN / "test2_referenz.jsonl"
ENTSCHEIDUNGEN = DATEN / "strittig_entscheidungen.jsonl"
SPERRE = threading.Lock()


def ersetze(pfad, eintrag: dict) -> None:
    """Schreibt den Eintrag neu oder ersetzt den alten mit derselben id."""
    with SPERRE:
        alle = {e["id"]: e for e in lese_jsonl(pfad)} | {eintrag["id"]: eintrag}
        tmp = pfad.with_suffix(".tmp")
        tmp.write_text("".join(json.dumps(alle[i], ensure_ascii=False) + "\n" for i in sorted(alle)))
        tmp.replace(pfad)


def daten() -> dict:
    whisper = {e["id"]: e["whisper"] for e in lese_jsonl(DATEN / "whisper.jsonl")}
    entwurf = {e["id"]: e["entwurf"] for e in lese_jsonl(DATEN / "test2_entwurf.jsonl")}
    fertig = {e["id"]: e["referenz"] for e in lese_jsonl(REFERENZ)}
    entschieden = {e["id"]: e for e in lese_jsonl(ENTSCHEIDUNGEN)}

    def basis(i: int) -> dict:
        return {"id": i, "whisper": whisper.get(i, ""), "audio": (AUDIO / f"{i}.wav").exists()}

    test = [basis(d["id"]) | {"roh": d["raw_text"].strip(), "text": fertig.get(d["id"], entwurf.get(d["id"], "")),
                              "fertig": d["id"] in fertig} for d in lese_jsonl(DATEN / "test2_roh.jsonl")]
    einig, streit = aufteilen()
    strittig = [basis(f["id"]) | {k: f[k] for k in ("roh", "a", "b", "gruende", "unklar")}
                | {"fertig": f["id"] in entschieden, "text": (entschieden.get(f["id"]) or {}).get("sauber")}
                for f in streit[:HOECHSTENS]]
    offen = {f["id"] for f in streit} - set(entschieden)
    training = [basis(f["id"]) | {"roh": f["roh"], "unklar": f["unklar"], "strittig": f["id"] in offen,
                                  "fertig": f["id"] in entschieden,
                                  "text": entschieden[f["id"]]["sauber"] if f["id"] in entschieden else f["a"],
                                  "vorschlag": f["a"]}
                for f in sorted(einig + streit, key=lambda f: -f["id"])]  # neueste zuerst
    return {"test": test, "strittig": strittig, "training": training}


class Seite(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def antwort(self, code: int, inhalt: bytes = b"", typ: str = "text/plain", kopf: dict | None = None) -> None:
        self.send_response(code)
        for k, v in ({"Content-Type": typ, "Content-Length": str(len(inhalt)), "Cache-Control": "no-store"}
                     | (kopf or {})).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(inhalt)

    def lokal(self) -> bool:
        """Nur Aufrufe an 127.0.0.1/localhost und nur von der eigenen Seite."""
        erlaubt = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
        herkunft = self.headers.get("Origin")
        return self.headers.get("Host") in erlaubt and (not herkunft or herkunft.removeprefix("http://") in erlaubt)

    def do_GET(self) -> None:
        if not self.lokal():
            return self.antwort(403)
        if self.path == "/":
            return self.antwort(200, HTML.encode(), "text/html; charset=utf-8")
        if self.path == "/daten":
            return self.antwort(200, json.dumps(daten(), ensure_ascii=False).encode(), "application/json")
        if m := re.fullmatch(r"/audio/(\d+)", self.path):
            datei = AUDIO / f"{m[1]}.wav"
            if datei.exists():
                b = datei.read_bytes()
                if r := re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", "")):  # zum Vorspulen
                    von, bis = int(r[1]), min(int(r[2] or len(b) - 1), len(b) - 1)
                    return self.antwort(206, b[von:bis + 1], "audio/wav",
                                        {"Content-Range": f"bytes {von}-{bis}/{len(b)}", "Accept-Ranges": "bytes"})
                return self.antwort(200, b, "audio/wav", {"Accept-Ranges": "bytes"})
        self.antwort(404)

    def do_POST(self) -> None:
        if not self.lokal() or self.headers.get("Content-Type") != "application/json":
            return self.antwort(403)
        e = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        text = e["text"].strip() if e["text"] else None
        if self.path == "/test" and text:
            roh = {d["id"]: d["raw_text"] for d in lese_jsonl(DATEN / "test2_roh.jsonl")}
            ersetze(REFERENZ, {"id": e["id"], "raw_text": roh[e["id"]], "referenz": text})
        elif self.path in ("/strittig", "/training"):  # text = None heißt: weglassen
            ersetze(ENTSCHEIDUNGEN, {"id": e["id"], "sauber": text})
        else:
            return self.antwort(400)
        self.antwort(204)


HTML = """<!doctype html><html lang="de"><meta charset="utf-8"><title>Diktate prüfen</title>
<meta name="viewport" content="width=device-width">
<style>
:root{color-scheme:light dark;--rand:light-dark(#d5d8dc,#3a3f45);--grau:light-dark(#5b6470,#a0a8b2);
--akz:light-dark(#0b62c4,#6cb0ff);--marke:light-dark(#fff0b3,#5c4a00);--flaeche:light-dark(#f6f7f9,#1d2125)}
body{font:16px/1.55 system-ui,sans-serif;max-width:860px;margin:0 auto;padding:20px 16px 60px}
nav,.reihe{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
button{font:inherit;padding:7px 14px;border:1px solid var(--rand);border-radius:7px;background:var(--flaeche);cursor:pointer}
input{font:inherit;padding:6px 10px;border:1px solid var(--rand);border-radius:7px;background:var(--flaeche);color:inherit;min-width:0;flex:1 1 200px}
button[aria-current=true],button.haupt{border-color:var(--akz);color:var(--akz);font-weight:600}
h2{font-size:14px;color:var(--grau);margin:18px 0 4px;font-weight:600}
.box{white-space:pre-wrap;background:var(--flaeche);border:1px solid var(--rand);border-radius:7px;padding:10px 12px}
.wahl{cursor:pointer}.wahl:hover{border-color:var(--akz)}
mark{background:var(--marke);color:inherit;border-radius:3px}
textarea{font:inherit;width:100%;box-sizing:border-box;min-height:130px;padding:10px 12px;border:1px solid var(--akz);border-radius:7px;field-sizing:content}
audio{width:100%;margin-top:14px}.stand{margin-left:auto;color:var(--grau)}small{color:var(--grau)}.reihe{margin-top:14px}
</style>
<nav><button id="n-test">Test</button><button id="n-strittig">Strittig</button><button id="n-training">Training</button><input id="suche" type="search" placeholder="Suchen, Enter = nächster Treffer" aria-label="Suchen"><span class="stand" id="stand"></span></nav>
<main id="m"></main>
<script>
let D, art='test', i=0;
const NAMEN={test:'Test',strittig:'Strittig',training:'Training'},ARTEN=Object.keys(NAMEN);
const el=(t,p={},...k)=>{const e=Object.assign(document.createElement(t),p);e.append(...k);return e};
const teile=s=>s.split(/(\\s+)/).filter(x=>x!=='');
function markiert(text, andere){ // markiert Wörter, die in der anderen Fassung fehlen (längste gemeinsame Folge)
  const a=teile(text),b=teile(andere),L=Array.from({length:a.length+1},()=>new Uint16Array(b.length+1));
  for(let x=a.length-1;x>=0;x--)for(let y=b.length-1;y>=0;y--)L[x][y]=a[x]===b[y]?1+L[x+1][y+1]:Math.max(L[x+1][y],L[x][y+1]);
  const out=[];let x=0,y=0;
  while(x<a.length){if(y<b.length&&a[x]===b[y]){out.push(a[x]);x++;y++}else if(y<b.length&&L[x][y+1]>=L[x+1][y])y++;
    else{out.push(/\\S/.test(a[x])?el('mark',{textContent:a[x]}):a[x]);x++}}
  return out}
async function speichern(text){
  const f=D[art][i];
  const r=await fetch('/'+art,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:f.id,text})});
  if(!r.ok){alert('Nicht gespeichert (Fehler '+r.status+')');return}
  f.fertig=true;f.text=text;
  for(const a of ['strittig','training'])if(art!=='test'&&a!==art){const g=D[a].find(x=>x.id===f.id);if(g){g.fertig=true;g.text=text;g.strittig=false}}
  f.strittig=false;const n=D[art].findIndex((x,k)=>k>i&&!x.fertig);
  i=n>=0?n:Math.max(0,D[art].findIndex(x=>!x.fertig));zeige()}
function zeige(){
  for(const a of ARTEN){const b=document.getElementById('n-'+a);b.setAttribute('aria-current',a===art);
    b.textContent=NAMEN[a]+' '+D[a].filter(x=>x.fertig).length+'/'+D[a].length}
  const m=document.getElementById('m'),f=D[art][i];m.replaceChildren();
  if(!f){m.append(el('p',{textContent:'Hier gibt es (noch) nichts zu prüfen.'}));return}
  document.getElementById('stand').textContent='Nr. '+(i+1)+(f.fertig?' ✓':'');
  if(D[art].every(x=>x.fertig))m.append(el('p',{textContent:'Alles fertig. Du kannst trotzdem noch etwas ändern.'}));
  if(f.audio)m.append(el('audio',{controls:true,src:'/audio/'+f.id}));
  else m.append(el('p',{},el('small',{textContent:'Kein Audio (älteres Diktat).'})));
  const T=el('textarea',{value:f.text??(f.a||f.vorschlag||''),id:'t'});
  m.append(el('h2',{textContent:'Rohtext'}),el('div',{className:'box'},...markiert(f.roh,art==='strittig'?f.a:T.value)));
  if(f.whisper)m.append(el('h2',{textContent:'Zweite Hörung (Whisper)'}),el('div',{className:'box',textContent:f.whisper}));
  if(art==='training'){
    const h=[f.fertig&&f.text===null?'Von dir weggelassen, kommt nicht ins Training':'',f.strittig?'Strittig: kommt nur ins Training, wenn du es speicherst':'',f.unklar.length?'unklar: '+f.unklar.join('; '):''].filter(Boolean);
    if(h.length)m.append(el('p',{},el('small',{textContent:h.join(' · ')})))}
  if(art==='strittig'){
    m.append(el('p',{},el('small',{textContent:'Grund: '+f.gruende.join('; ')+(f.unklar.length?' · unklar: '+f.unklar.join('; '):'')})));
    for(const [n,o] of [['a','b'],['b','a']])m.append(el('h2',{textContent:'Fassung '+n.toUpperCase()+' (anklicken übernimmt)'}),
      el('div',{className:'box wahl',tabIndex:0,onclick:()=>speichern(f[n])},...markiert(f[n],f[o])))}
  m.append(el('h2',{textContent:art==='strittig'?'Oder eigene Fassung':'Lösung (hier korrigieren)'}),T);
  const r=el('div',{className:'reihe'},
    el('button',{className:'haupt',textContent:'Speichern und weiter (Strg+Enter)',onclick:()=>speichern(T.value)}));
  if(art!=='test')r.append(el('button',{textContent:'Weglassen',onclick:()=>speichern(null)}));
  r.append(el('button',{textContent:'Zurück',onclick:()=>{i=Math.max(0,i-1);zeige()}}),
    el('button',{textContent:'Überspringen',onclick:()=>{i=Math.min(D[art].length-1,i+1);zeige()}}));
  m.append(r)}
function wechsel(a){art=a;i=Math.max(0,D[a].findIndex(x=>!x.fertig));zeige()}
document.getElementById('suche').onkeydown=e=>{if(e.key!=='Enter'||e.ctrlKey)return;
  const s=e.target.value.trim().toLowerCase(),L=D[art];if(!s)return;
  for(let k=1;k<=L.length;k++){const n=(i+k)%L.length,f=L[n];
    if([f.roh,f.text,f.a,f.b,f.whisper].some(t=>t&&t.toLowerCase().includes(s))){i=n;zeige();return}}
  document.getElementById('stand').textContent='Kein Treffer'};
for(const a of ARTEN)document.getElementById('n-'+a).onclick=()=>wechsel(a);
addEventListener('keydown',e=>{if(e.ctrlKey&&e.key==='Enter'&&document.getElementById('t'))speichern(document.getElementById('t').value)});
fetch('/daten').then(r=>r.json()).then(d=>{D=d;wechsel('test')});
</script></html>"""


if __name__ == "__main__":
    print(f"Prüfseite: http://127.0.0.1:{PORT}  (beenden mit Strg+C)")
    ThreadingHTTPServer(("127.0.0.1", PORT), Seite).serve_forever()
