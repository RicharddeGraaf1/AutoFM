"""Telefoonpagina voor AutoFM: doorspelen tot een datum, uitslagen, wat er gebeurde, stoppen.

    python -m autofm.mod.afstand --sleutel 02da62d8 [--poort 8766]
Open op de telefoon (zelfde wifi): http://<pc-ip>:8766/?k=<sleutel>

De mod in FM (poort 8765) kijkt en drukt alleen knoppen in; alle logica en deze pagina zitten hier.
"""
import argparse
import datetime
import json
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from autofm.mod.beslisser import VERBODEN
from autofm.mod.client import Mod, fm_starten
from autofm.mod.speel import GAMES, LOG, TRANSFERRAMEN, meld, speel, telegram

import pathlib
INSTELLINGEN = pathlib.Path(__file__).resolve().parents[2] / "config" / "regie.json"
STANDAARD = {"save": "", "opnieuw": True, "opslaan": True, "afsluiten": False, "transferstop": True, "telegram": True,
             "benchmark": True}


def instellingen() -> dict:
    try:
        return {**STANDAARD, **json.loads(INSTELLINGEN.read_text(encoding="utf-8"))}
    except (OSError, ValueError):
        return dict(STANDAARD)


def bewaar_instellingen(**nieuw):
    i = instellingen(); i.update({k: v for k, v in nieuw.items() if k in STANDAARD})
    INSTELLINGEN.write_text(json.dumps(i, ensure_ascii=False, indent=1), encoding="utf-8")
    return i


def archief_naam(save: str = "") -> str:
    from autofm.mod import archief
    return instellingen().get("carriere") or archief.carriere(save or instellingen()["save"] or laatste_save())


def doel_datum(duur: str, nu: datetime.date) -> datetime.date:
    """'7' / '14' / '30' dagen, 'transfer' (dag vóór de volgende transferperiode) of 'JJJJ-MM-DD'."""
    if duur == "transfer":
        return datetime.date.fromisoformat(volgend_raam(nu))
    if duur.isdigit():
        return nu + datetime.timedelta(days=int(duur))
    return datetime.date.fromisoformat(duur)

from autofm.mod import club as _club
CLUBS = {_club.AJAX: "Ajax", **({_club.NEDERLAND: "Nederland"} if _club.NEDERLAND else {})}          # interne clubindex → naam (zie fm_uitslagen.py)

# FM's toestand van de knop rechtsboven, in gewone taal
TOESTAND = {
    "CanContinue": "klaar om door te gaan", "Messages": "nieuwe berichten", "NeedAction": "wacht op een keuze",
    "SubmitTeam": "wedstrijd klaarzetten", "Processing": "FM rekent", "Waiting": "FM wacht",
    "Saving": "opslaan", "Match": "wedstrijd bezig", "PressConference": "persconferentie",
    "TeamTalk": "teambespreking", "OnHoliday": "op vakantie",
}

PAGINA = """<!doctype html><html lang="nl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#0f1115"><title>AutoFM</title>
<style>
:root{--bg:#0f1115;--kaart:#191c23;--lijn:#262a33;--tekst:#eceef2;--zacht:#8b919c;--paars:#7c3aed;
--groen:#22c55e;--geel:#eab308;--rood:#ef4444;--blauw:#3b82f6}
@media (prefers-color-scheme: light){:root{--bg:#f4f5f7;--kaart:#fff;--lijn:#e5e7eb;--tekst:#14161a;--zacht:#6b7280}}
*{box-sizing:border-box}html,body{margin:0}
body{font:16px/1.4 system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--tekst);
padding:16px;padding-bottom:40px;max-width:520px;margin:0 auto}
.kaart{background:var(--kaart);border-radius:16px;padding:16px;margin-bottom:12px}
.klein{font-size:13px;color:var(--zacht)}
h2{font-size:13px;font-weight:600;color:var(--zacht);text-transform:uppercase;letter-spacing:.04em;margin:0 0 10px}
#datum{font-size:26px;font-weight:700;margin:2px 0 8px}
.pil{display:inline-flex;align-items:center;gap:6px;font-size:14px;padding:4px 10px;border-radius:999px;background:var(--lijn)}
.pil i{width:8px;height:8px;border-radius:50%;background:var(--zacht)}
.pil.loopt i{background:var(--groen)}.pil.wacht i{background:var(--geel)}.pil.fout i{background:var(--rood)}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:4px 0 12px}
.chip{border:1px solid var(--lijn);background:transparent;color:var(--tekst);border-radius:999px;padding:8px 14px;font-size:15px}
.chip.aan{background:var(--paars);border-color:var(--paars);color:#fff}
input[type=date],input[type=text]{width:100%;font-size:16px;padding:10px 12px;border-radius:10px;
border:1px solid var(--lijn);background:var(--bg);color:var(--tekst)}
.hoofd{width:100%;border:0;border-radius:14px;padding:16px;font-size:18px;font-weight:600;color:#fff;background:var(--paars)}
.hoofd.stop{background:var(--rood)}.hoofd:disabled{opacity:.5}
.balk{height:6px;background:var(--lijn);border-radius:3px;overflow:hidden;margin:10px 0 14px}
.balk div{height:100%;background:var(--groen);width:0}
.rij{display:flex;justify-content:space-between;align-items:center;padding:10px 0;border-top:1px solid var(--lijn);gap:10px}
.rij:first-child{border-top:0}
.uit{font-variant-numeric:tabular-nums;font-weight:700}
.wgv{min-width:26px;text-align:center;border-radius:6px;font-size:13px;font-weight:700;padding:2px 6px;color:#fff}
.W{background:var(--groen)}.G{background:var(--geel);color:#111}.V{background:var(--rood)}
.gebeurd{padding:9px 0;border-top:1px solid var(--lijn)}.gebeurd:first-child{border-top:0}
.gebeurd .w{color:var(--zacht);font-size:13px;margin-top:2px;display:none}.gebeurd.open .w{display:block}
details summary{cursor:pointer;color:var(--zacht);font-size:15px;list-style:none;padding:4px 0}
details summary::before{content:"▸ ";}details[open] summary::before{content:"▾ ";}
.knop2{border:1px solid var(--lijn);background:transparent;color:var(--tekst);border-radius:10px;padding:10px 12px;
font-size:15px;margin:6px 6px 0 0}
label.schakel{display:flex;justify-content:space-between;align-items:center;padding:8px 0;gap:12px}
label.schakel input{width:22px;height:22px}
.leeg{color:var(--zacht);font-size:14px}
</style></head><body>

<div class="kaart">
  <div class="klein" id="club">AutoFM</div>
  <div id="datum">…</div>
  <span class="pil" id="pil"><i></i><span id="toestand">verbinden…</span></span>
</div>

<div class="kaart" id="kaart-start">
  <h2>Doorspelen</h2>
  <div class="chips" id="chips"></div>
  <div id="eigen" style="display:none;margin-bottom:12px"><input type="date" id="tot"></div>
  <button class="hoofd" id="startknop" onclick="start()">Speel door</button>
  <details style="margin-top:12px"><summary>Instellingen</summary>
    <label class="schakel">Verloren wedstrijd opnieuw spelen<input type="checkbox" id="opnieuw" onchange="zet(this)"></label>
    <label class="schakel">Opslaan als hij klaar is<input type="checkbox" id="opslaan" onchange="zet(this)"></label>
    <label class="schakel">FM afsluiten na afloop (slaat eerst op)<input type="checkbox" id="afsluiten" onchange="zet(this)"></label>
    <label class="schakel">Telegram-meldingen<input type="checkbox" id="telegram" onchange="zet(this)"></label>
    <div class="klein" style="margin:6px 0 4px">Save in FM</div><input type="text" id="save" onchange="zet(this)">
  </details>
</div>

<div class="kaart" id="kaart-loopt" style="display:none">
  <h2>Bezig</h2>
  <div id="doel" style="font-size:18px;font-weight:600"></div>
  <div class="balk"><div id="voortgang"></div></div>
  <button class="hoofd" id="pauzeknop" onclick="post('pauze')">⏸ Pauze (ik neem over)</button>
  <button class="hoofd stop" onclick="post('stop')">Stop</button>
</div>

<div class="kaart"><h2>Uitslagen</h2><div id="uitslagen"><div class="leeg">Nog geen wedstrijden gespeeld.</div></div></div>

<div class="kaart"><h2>Wat er gebeurde</h2><div id="gebeurd"><div class="leeg">Nog niets.</div></div></div>

<div class="kaart" id="kaart-archief">
  <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px">
    <h2 style="margin:0">Archief</h2>
    <select id="seizoen" onchange="archief(this.value)" style="font-size:15px;padding:6px 8px;border-radius:8px;
      border:1px solid var(--lijn);background:var(--bg);color:var(--tekst)"></select>
  </div>
  <div class="chips" id="archief-tabs"></div>
  <div id="archief-inhoud"><div class="leeg">Nog niets gearchiveerd.</div></div>
</div>

<div class="kaart"><details><summary>Zelf ingrijpen</summary>
  <div class="klein" style="margin:8px 0">Alleen nodig als hij vastzit.</div>
  <button class="knop2" onclick="post('hoek')">Door naar volgende</button>
  <button class="knop2" onclick="post('opslaan')">Nu opslaan</button>
  <div class="klein" style="margin:12px 0 0">Knoppen in FM op dit moment:</div><div id="knoppen"></div>
</details></div>

<script>
const k=new URLSearchParams(location.search).get('k');const $=id=>document.getElementById(id);
let keuze='7',status=null,instGezet=false;
const MAAND=['jan','feb','mrt','apr','mei','jun','jul','aug','sep','okt','nov','dec'];
const DAG=['zo','ma','di','wo','do','vr','za'];
const fmt=d=>DAG[d.getDay()]+' '+d.getDate()+' '+MAAND[d.getMonth()]+' '+d.getFullYear();
const kort=d=>d.getDate()+' '+MAAND[d.getMonth()];
const plus=(d,n)=>{const x=new Date(d);x.setDate(x.getDate()+n);return x};
async function post(p,extra=''){await fetch('/'+p+'?k='+k+extra,{method:'POST'});setTimeout(ververs,600)}
function zet(el){const v=el.type==='checkbox'?(el.checked?1:0):encodeURIComponent(el.value);post('instellingen','&'+el.id+'='+v)}
const OPTIES=[['7','1 week'],['14','2 weken'],['30','1 maand'],['transfer','Tot transferperiode'],['datum','Andere datum']];
function doelVan(nu){if(keuze==='datum')return $('tot').value?new Date($('tot').value):null;
 if(keuze==='transfer')return status&&status.raam?new Date(status.raam):null;return nu?plus(nu,+keuze):null}
function tekenChips(nu){const c=$('chips');c.innerHTML='';
 for(const [w,naam] of OPTIES){if(w==='transfer'&&nu&&!status.raam)continue;
  const b=document.createElement('button');b.className='chip'+(keuze===w?' aan':'');b.textContent=naam;
  b.onclick=()=>{keuze=w;$('eigen').style.display=w==='datum'?'block':'none';tekenChips(nu);knoptekst(nu)};c.appendChild(b)}}
function knoptekst(nu){const d=doelVan(nu),b=$('startknop');
 if(keuze==='datum'&&!d){b.disabled=true;b.textContent='Kies een datum';return}b.disabled=false;
 const naam=OPTIES.find(o=>o[0]===keuze)[1].toLowerCase();
 b.textContent=(status&&!status.aan?'Start FM en speel ':'Speel door ')+(d?'tot '+kort(d):naam)}
function start(){const duur=keuze==='datum'?$('tot').value:keuze;post('start','&duur='+duur)}
async function ververs(){
 try{status=await (await fetch('/status?k='+k)).json()}catch(e){$('toestand').textContent='geen verbinding met de pc';
  $('pil').className='pil fout';return}
 const s=status,nu=s.datum?new Date(s.datum):null;
 $('datum').textContent=nu?fmt(nu):(s.aan?'Geen spel geladen':'FM is dicht');
 $('toestand').textContent=s.loopt?(s.toestand==='FM opstarten'?'FM wordt gestart…':'speelt door'):(s.melding||s.toestand||'');
 $('pil').className='pil '+(s.loopt?'loopt':(s.melding.startsWith('vast')?'fout':(s.melding?'wacht':'')));
 if(!instGezet){const i=s.instellingen;$('opnieuw').checked=i.opnieuw;$('opslaan').checked=i.opslaan;
  $('afsluiten').checked=i.afsluiten;$('telegram').checked=i.telegram;$('save').value=i.save||'';instGezet=true}
 $('kaart-start').style.display=s.loopt?'none':'block';$('kaart-loopt').style.display=s.loopt?'block':'none';
 $('pauzeknop').textContent=s.pauze?'▶ Hervat bot':'⏸ Pauze (ik neem over)';
 if(s.loopt){if(s.tot&&nu){const tot=new Date(s.tot),van=new Date(s.van||s.datum);$('doel').textContent='Tot '+fmt(tot);
  $('voortgang').style.width=(Math.max(0,Math.min(1,(nu-van)/Math.max(1,tot-van)))*100)+'%'}else $('doel').textContent=s.toestand}
 else{tekenChips(nu);knoptekst(nu)}
 $('uitslagen').innerHTML=s.uitslagen.length?s.uitslagen.map(u=>'<div class="rij"><div><div>'+u.club+' <span class="klein">'+u.datum+'</span></div>'
  +(u.pogingen>1?'<div class="klein">na '+u.pogingen+' pogingen</div>':'')+'</div><div style="display:flex;gap:10px;align-items:center"><span class="uit">'
  +u.voor+' - '+u.tegen+'</span><span class="wgv '+u.r+'">'+u.r+'</span></div></div>').join(''):'<div class="leeg">Nog geen wedstrijden gespeeld.</div>';
 $('gebeurd').innerHTML=s.gebeurd.length?s.gebeurd.map(g=>'<div class="gebeurd" onclick="this.classList.toggle(\\'open\\')"><div>'
  +g.icoon+' '+g.tekst+' <span class="klein">'+g.tijd+'</span></div>'+(g.waarom?'<div class="w">'+g.waarom+'</div>':'')+'</div>').join(''):'<div class="leeg">Nog niets.</div>';
 const kn=$('knoppen');kn.innerHTML='';for(const t of s.knoppen){const b=document.createElement('button');b.className='knop2';b.textContent=t;
  b.onclick=()=>{if(confirm('In FM op "'+t+'" drukken?'))post('klik','&t='+encodeURIComponent(t))};kn.appendChild(b)}
}
let arch=null,archTab='uitslagen';
const DAT=s=>{const d=new Date(s);return d.getDate()+' '+MAAND[d.getMonth()]};
const SOORT={praise:'🏋️ Praise',scouting:'🔭 Scouting',contract:'📝 Contract',transfer:'💶 Transfer',
 verlenging:'📝 Verlenging',staf:'🧑‍🏫 Staf',verkoop:'💶 Verkoop',verhuur:'🔁 Verhuur',jeugd:'🌱 Jeugd',meting:'📊 Meting'};
async function archief(sz){
 try{arch=await (await fetch('/archief?k='+k+(sz?'&seizoen='+encodeURIComponent(sz):''))).json()}catch(e){return}
 const sel=$('seizoen');if(!sz){sel.innerHTML=arch.seizoenen.map(s=>'<option>'+s+'</option>').join('')}
 sel.value=arch.seizoen||'';tekenArchief()}
function tekenArchief(){
 const tabs=[['uitslagen','Uitslagen'],['besluiten','Besluiten'],['verslag','Seizoensverslag'],['benchmark','Benchmark']];
 $('archief-tabs').innerHTML='';for(const [w,n] of tabs){const b=document.createElement('button');
  b.className='chip'+(archTab===w?' aan':'');b.textContent=n;b.onclick=()=>{archTab=w;tekenArchief()};$('archief-tabs').appendChild(b)}
 const a=arch||{},el=$('archief-inhoud');
 if(!a.seizoen){el.innerHTML='<div class="leeg">Nog niets gearchiveerd.</div>';return}
 if(archTab==='uitslagen'){el.innerHTML=a.uitslagen.length?a.uitslagen.map(u=>{const r=u.voor>u.tegen?'W':u.voor==u.tegen?'G':'V';
  return '<div class="rij"><div><div>'+u.team+(u.tegenstander?' – '+u.tegenstander+' <span class="klein">('+u.thuis+')</span>':'')+'</div><div class="klein">'
  +DAT(u.datum)+(u.competitie?' · '+u.competitie:'')+(u.pogingen>1?' · na '+u.pogingen+' pogingen':'')+'</div></div>'
  +'<div style="display:flex;gap:10px;align-items:center"><span class="uit">'+u.voor+' - '+u.tegen+'</span><span class="wgv '+r+'">'+r+'</span></div></div>'}).join('')
  :'<div class="leeg">Geen uitslagen in dit seizoen.</div>'}
 else if(archTab==='besluiten'){el.innerHTML=a.besluiten.length?a.besluiten.map(b=>'<div class="gebeurd"><div>'+(SOORT[b.soort]||b.soort)
  +' · '+b.speler+' <span class="klein">'+DAT(b.datum)+'</span></div>'+(b.inhoud&&b.inhoud!==b.speler?'<div class="klein">'+b.inhoud+'</div>':'')
  +(b.reden?'<div class="klein">'+b.reden+'</div>':'')+'</div>').join(''):'<div class="leeg">Geen besluiten in dit seizoen.</div>'}
 else if(archTab==='verslag'){const v=a.verslag;let h='';
  for(const [t,s] of Object.entries(v.teams)){h+='<div class="rij"><div><b>'+t+'</b><div class="klein">'+s.gespeeld+' gespeeld · '+s.voor+'-'+s.tegen
   +(s.opnieuw?' · '+s.opnieuw+'× opnieuw gespeeld':'')+'</div></div><div><span class="wgv W">'+s.W+'</span> <span class="wgv G">'+s.G
   +'</span> <span class="wgv V">'+s.V+'</span></div></div>'}
  const bs=Object.entries(v.besluiten||{});if(bs.length)h+='<div class="klein" style="margin-top:10px">'+bs.map(([s,n])=>(SOORT[s]||s)+': '+n).join(' · ')+'</div>';
  if(v.selectie)h+='<div class="klein" style="margin-top:10px">Selectie: '+v.selectie.spelers+' spelers, '+v.selectie.nederlanders
   +' Nederlanders · Model Citizens: '+(v.selectie.model_citizens.join(', ')||'geen')+'</div>';
  if(v.ontwikkeling&&v.ontwikkeling.spelers.length){h+='<h2 style="margin-top:14px">Ontwikkeling '+DAT(v.ontwikkeling.van)+' → '+DAT(v.ontwikkeling.tot)+'</h2>'
   +v.ontwikkeling.spelers.map(s=>'<div class="rij"><div>'+s.naam+' <span class="klein">'+s.leeftijd+' jr</span></div><div class="klein">CA '+s.ca_van+' → <b>'+s.ca+'</b> / PA '+s.pa+'</div></div>').join('')}
  el.innerHTML=h||'<div class="leeg">Nog geen verslag.</div>'}
 if(archTab==='benchmark'){const bm=a.benchmarks||[];if(!bm.length){el.innerHTML='<div class="leeg">Nog geen benchmark in dit seizoen.</div>';return}
  const b=bm[0],n=b.niveau||{},v=b.vergelijking,no=v&&v.niveau_oud||{};
  const delta=(x,y)=>x==null||y==null?'':' <span class="klein">('+(y-x>=0?'+':'')+(y-x)+')</span>';
  let h='<div class="rij"><div><b>Totaal</b><div class="klein">'+DAT(b.datum)+(v?' · t.o.v. '+DAT(v.oud.datum):'')+' · dekking '+n.dekking+'%</div></div>'
   +'<div><span class="uit">'+n.totaal+'</span>'+(no.dekking!=null&&no.dekking!==n.dekking?delta(no.totaal_gedeeld,n.totaal_gedeeld)+'<div class="klein">gedeelde categorieën</div>':delta(no.totaal,n.totaal))+'</div></div>';
  for(const [c,s] of Object.entries(n.categorieen||{}))h+='<div class="rij"><div>'+c+'<div style="background:#2a3340;border-radius:4px;height:6px;width:160px;margin-top:4px">'
   +'<div style="background:#3fb950;height:6px;border-radius:4px;width:'+(1.6*s)+'px"></div></div></div><div>'+s+delta((no.categorieen||{})[c],s)+'</div></div>';
  if(v){h+='<h2 style="margin-top:14px">Leerpunten</h2>'+(v.leerpunten.map(l=>'<div class="gebeurd"><div class="klein">'+l+'</div></div>').join('')||'<div class="leeg">Geen.</div>');
   const ic={beter:'⬆️',slechter:'⬇️','=':'＝'};
   h+='<h2 style="margin-top:14px">Per punt</h2>'+v.rijen.filter(r=>r.nieuw!=null).map(r=>'<div class="rij"><div class="klein">'+r.omschrijving+'</div><div class="klein">'
    +(r.oud==null?'':r.oud+' → ')+'<b>'+r.nieuw+'</b> '+(ic[r.oordeel]||'')+'</div></div>').join('')}
  const pl=a.plan;if(pl){const tv=pl.toetsing_vorig;
   if(tv&&tv.doelen&&tv.doelen.length)h+='<h2 style="margin-top:14px">Vorig plan: '+tv.pct+'% gehaald</h2>'+tv.doelen.map(d=>'<div class="rij"><div class="klein">'+d.omschrijving+'</div><div class="klein">'+d.richting+' '+d.doel+' (nu '+d.nu+') '+(d.gehaald?'✅':'❌')+'</div></div>').join('');
   h+='<h2 style="margin-top:14px">Plan tot de volgende meting (doel ≥ '+pl.niveau_doel+')</h2>'+pl.doelen.map(d=>'<div class="rij"><div class="klein">'+d.omschrijving+'</div><div class="klein">'+d.nu+' → <b>'+d.richting+' '+d.doel+'</b></div></div>').join('')
    +pl.acties.map((x,i)=>'<div class="gebeurd"><div class="klein">'+(i+1)+'. '+x.wat+'</div></div>').join('')}
  if(bm.length>1)h+='<h2 style="margin-top:14px">Eerdere metingen</h2>'+bm.slice(1).map(x=>'<div class="rij"><div>'+DAT(x.datum)+' <span class="klein">'+x.save+'</span></div><div>'+(x.niveau||{}).totaal+'</div></div>').join('');
  el.innerHTML=h}}
$('tot').onchange=()=>knoptekst(status&&status.datum?new Date(status.datum):null);setInterval(ververs,2500);ververs();archief();
</script></body></html>"""


def esc(t: str) -> str:
    return (t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def volgend_raam(d: datetime.date) -> str:
    """Eerstvolgende start van een transferperiode na datum d (de lus stopt daar toch)."""
    for jaar in (d.year, d.year + 1):
        for (m, dag), _ in sorted(TRANSFERRAMEN):
            start = datetime.date(jaar, m, dag)
            if start > d:
                return (start - datetime.timedelta(days=1)).isoformat()
    return ""


def laatste_save() -> str:
    """Meest recent opgeslagen save (zonder hulpbestanden): standaard voor 'opnieuw bij verlies'."""
    fms = [p for p in GAMES.glob("*.fm") if " - voor wedstrijd" not in p.stem and "backup" not in p.stem]
    return max(fms, key=lambda p: p.stat().st_mtime).stem if fms else ""


# veelvoorkomende keuzes in gewone taal
KEUZE_NL = {
    "Send Assistant": ("🎙", "Persconferentie: assistent gestuurd"),
    "Leave To Physio": ("🏥", "Blessure: aan de medische staf overgelaten"),
    "Leave To Physio (Free)": ("🏥", "Blessure: aan de medische staf overgelaten"),
    "Accept Invitation": ("🤝", "Uitnodiging voor oefenwedstrijd geaccepteerd"),
    "Reject Invitation": ("✋", "Uitnodiging afgewezen"),
    "Reject": ("✋", "Bod of voorstel afgewezen"),
    "Decline": ("✋", "Afgeslagen"),
}
MAAND = ["jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec"]


def melding_nl(t: str) -> tuple[str, str]:
    """Meldingen van de lus → (icoon, tekst); ('', '') = niet tonen (staat al bij Uitslagen)."""
    if t.startswith(("✅", "💾 20")) or t.startswith("💾 Opgeslagen"):
        return "", ""
    if t.startswith("🏁"):
        return "🏁", "Klaar: einddatum bereikt" + (" en opgeslagen" if "opgeslagen" in t else "")
    if t.startswith("🔁"):
        return "🔁", "Verloren → wedstrijd wordt opnieuw gespeeld"
    if t.startswith("🛑"):
        return "🛑", "Gestopt: transferperiode begonnen (transfers doe jij)"
    return t[:2].strip(), t[2:].strip()[:160]


def gebeurtenissen(n: int = 25):
    """(uitslagen, gebeurd) uit het logboek, in gewone taal, nieuwste eerst."""
    try:
        regels = LOG.read_text(encoding="utf-8").splitlines()[-400:]
    except OSError:
        return [], []
    uitslagen, gebeurd = [], []
    for r in reversed(regels):
        x = json.loads(r)
        t, soort = x.get("t", "")[11:16], x.get("soort")
        if soort == "uitslag":
            d = datetime.date.fromisoformat(x["datum"])
            for club, voor, tegen in x.get("uitslagen", []):
                uitslagen.append({"club": CLUBS.get(club, f"club {club}"), "datum": f"{d.day} {MAAND[d.month - 1]}",
                                  "voor": voor, "tegen": tegen, "pogingen": x.get("pogingen", 1),
                                  "r": "W" if voor > tegen else "G" if voor == tegen else "V"})
        elif soort == "llm":
            k = x["keuze"]
            if k.get("knop") in ("CORNER BUTTON", "WACHT"):
                continue                                   # technische stappen: niet interessant
            icoon, tekst = KEUZE_NL.get(k.get("knop"), ("🤖", f"Koos “{esc(k.get('knop'))}”"))
            gebeurd.append({"icoon": icoon, "tekst": tekst, "tijd": t, "waarom": esc(k.get("reden", ""))})
        elif soort == "contract":
            gebeurd.append({"icoon": "📝", "tekst": f"Contract: {esc(x.get('uitkomst'))}", "tijd": t})
        elif soort == "praise" and x.get("spelers"):
            gebeurd.append({"icoon": "🏋️", "tekst": "Training geprezen: " + esc(", ".join(x["spelers"])), "tijd": t})
        elif soort == "scouting":
            gebeurd.append({"icoon": "🔭", "tekst": f"Scouting klaar → {esc(x.get('speler'))}: {esc(x.get('uitkomst'))}", "tijd": t})
        elif soort == "selectie":
            gebeurd.append({"icoon": "📋", "tekst": "Selectie laten kiezen door de assistent", "tijd": t})
        elif soort == "opstelling":
            gebeurd.append({"icoon": "🩹", "tekst": "Speler niet beschikbaar → opstelling door FM", "tijd": t})
        elif soort == "melding":
            icoon, tekst = melding_nl(x.get("tekst", ""))
            if tekst:
                gebeurd.append({"icoon": icoon, "tekst": esc(tekst), "tijd": t, "stop": icoon in ("✋", "🛑", "🏁", "💤")})
        if len(gebeurd) >= 3 * n and len(uitslagen) >= 8:
            break
    # opeenvolgende gelijke regels samenvoegen ("Persconferentie: assistent gestuurd ×4")
    samen = []
    for g in gebeurd:
        if samen and samen[-1]["tekst"] == g["tekst"]:
            samen[-1]["n"] = samen[-1].get("n", 1) + 1
        else:
            samen.append(dict(g))
    for g in samen:
        if g.get("n", 1) > 1:
            g["tekst"] += f" <span class='klein'>×{g['n']}</span>"
    return uitslagen[:8], samen[:n]


class Regie:
    def __init__(self, mod: Mod, model: str):
        self.mod, self.model = mod, model
        self.draad, self.stop, self.tot, self.van, self.fase = None, threading.Event(), None, None, ""

    def loopt(self) -> bool:
        return bool(self.draad and self.draad.is_alive())

    def start(self, duur: str) -> str:
        """duur: '7', '14', '30', 'transfer' of 'JJJJ-MM-DD'. Start FM zelf als die dicht is."""
        if self.loopt():
            return "speelt al"
        self.stop.clear()
        self.draad = threading.Thread(target=self._sessie, args=(duur,), daemon=True)
        self.draad.start()
        return "gestart"

    def _snapshot(self, save: str, fm: dict | None = None):
        """Clubmodel en benchmarkmeting uit de save in het archief (op de achtergrond; ±40 s). 'fm' = FM-meting
        van dezelfde stand (fmmeting.meet, direct na het laden). Ligt er een meting van minstens 5 maanden
        eerder, dan ook de vergelijking (docs/BENCHMARK.md). Zonder FM-meting wordt een bestaande meting met
        FM-punten op dezelfde datum niet overschreven."""
        def werk():
            try:
                from autofm.mod import archief, benchmark
                naam = archief_naam(save)
                c = archief.db(naam)
                m = benchmark.meet(str(GAMES / f"{save}.fm"), carriere=naam, log=lambda *_: None, met_spelers=True,
                                   fm=fm)
                archief.snapshot(c, {"speldatum": m["datum"], "save": save, "spelers": m.pop("_spelers")})
                bestaand = c.execute("select meting from benchmarks where datum = ?", (m["datum"],)).fetchone()
                if fm or not bestaand or '"fm"' not in bestaand[0]:
                    from autofm.mod import plan as planmod
                    oud = benchmark.vorige(c, m["datum"])
                    vp = planmod.vorig_plan(c, m["datum"])
                    v = benchmark.vergelijk(oud, m, vp) if oud else None
                    archief.benchmark(c, m, v)
                    # plan voor de volgende periode: doelen + acties (ook acties.json voor de routines)
                    pl = planmod.maak_plan(m, v)
                    pad = planmod.bewaar(c, pl, m["uitleg"].get("plan"))
                    if fm:
                        n = m["niveau"]
                        tekst = " · ".join(f"{k} {w}" for k, w in n["categorieen"].items())
                        meld(f"📊 Benchmark {m['datum']}: totaal {n['totaal']} ({tekst})"
                             + (f"; t.o.v. {v['oud']['datum']}: {v['niveau_oud']['totaal']} → {n['totaal']}" if v else "")
                             + f"; plan: {len(pl['doelen'])} doelen, {len(pl['acties'])} acties ({pad.name})")
                c.close()
                from autofm.mod import dagboek
                dagboek.schrijf(naam)                      # dagboek bijwerken (data/dagboek/<carrière>.md)
            except Exception as e:
                print(f"  [!] snapshot: {e!r}")
        threading.Thread(target=werk, daemon=True).start()

    def _sessie(self, duur: str):
        ins = instellingen()
        save = ins["save"] or laatste_save()
        import autofm.mod.speel as speelmod
        from autofm.mod.client import fm_aantal
        if fm_aantal() > 1:
            meld("✋ Er draaien twee keer FM; sluit er één, dan start ik opnieuw.")
            return
        speelmod.ARCHIEF[0] = archief_naam(save)
        try:
            # spel geladen = de mod ziet FM's ContinueManager ('klaar'); de datum ontbreekt op sommige
            # schermen (opstelling op wedstrijddag), dat betekent niet dat er geen spel is
            if not self.mod.bereikbaar() or not self.mod.staat().get("klaar"):
                self.fase = "FM opstarten"
                meld(f"🚀 FM wordt gestart en '{save}' geladen…")
                if not fm_starten(self.mod, save):
                    meld("✋ FM starten of de save laden is niet gelukt.")
                    return
            from autofm.mod.client import speeldatum
            nu = speeldatum(self.mod.staat())
            if nu is None:                                  # geen datum in beeld (opstellingsscherm): uit de save
                from autofm.mod.kern import speeldatum as save_datum
                nu = save_datum(str(GAMES / f"{save}.fm"))
            from autofm.mod import tijdlijn
            tijdlijn.opschonen(nu)                          # geheugen uit een andere tak (latere datum) weg
            if ins.get("benchmark"):
                # benchmark direct na het laden: FM-schermen lezen (±4 min), de save-kant op de achtergrond
                self.fase = "benchmark meten"
                fm = None
                try:
                    from autofm.mod import fmmeting
                    fm = fmmeting.meet(self.mod, log=lambda *_: None)
                except Exception as e:
                    print(f"  [!] fm-meting: {e!r}")
                self._snapshot(save, fm)
            else:
                self._snapshot(save)                        # stand aan het begin
            self.tot, self.van, self.fase = doel_datum(duur, nu), nu, "spelen"
            meld(f"▶ Speelt door tot {self.tot:%d-%m-%Y}.")
            scum = ({"save": save, "clubs": set(CLUBS), "max": 50, "gelijk": ins.get("ook_gelijk", True)}
                    if ins["opnieuw"] else None)   # tot winst (Richard 29 okt: "we moeten alles winnen")
            for herstart in range(4):
                reden = speel(self.mod, self.tot, self.model, ins["opslaan"] or ins["afsluiten"],
                              stop=self.stop, scum=scum, transferstop=ins["transferstop"])
                if reden != "hangt" or herstart == 3:
                    break
                # FM hangt: hard stoppen, opnieuw starten, laatste save laden en verder
                self.fase = "FM herstarten"
                import subprocess
                subprocess.run(["powershell", "-NoProfile", "-Command",
                                "Stop-Process -Name fm -Force -ErrorAction SilentlyContinue"])
                time.sleep(15)
                if not fm_starten(self.mod, save):
                    meld("✋ FM herstarten is niet gelukt.")
                    break
                self.fase = "spelen"
                meld(f"♻️ FM herstart en '{save}' geladen; ik speel verder.")
            if reden in ("klaar", "transfer"):
                self._snapshot(save)                        # stand aan het eind (net opgeslagen)
            if self.stop.is_set():
                meld("⏹ Gestopt op jouw verzoek.")
            elif ins["afsluiten"] and reden in ("klaar", "transfer"):
                # eind van een run: de laatste uitslag is al gecontroleerd; eerst bevestigd opslaan, dan pas
                # afsluiten (dat zelf nooit opslaat). Zonder bevestigde save blijft FM open.
                self.fase = "FM opslaan"
                if not self.mod.opslaan():
                    meld("✋ Opslaan niet bevestigd; FM blijft open.")
                else:
                    self.fase = "FM afsluiten"
                    ok = self.mod.afsluiten()
                    meld("💤 Opgeslagen en FM afgesloten." if ok else "⚠️ FM reageerde niet op afsluiten; hard gestopt (wel eerst opgeslagen).")
        finally:
            self.fase = ""

    def status(self) -> dict:
        try:
            staat = self.mod.staat()
            vk, _ = self.mod.voorste_laag()
            aan = True
        except Exception:
            staat, vk, aan = {}, [], False
        datum = ""
        try:
            j, m, d = (int(v) for v in staat.get("datum", "").split("-"))
            datum = datetime.date(j, m, d).isoformat()
        except ValueError:
            pass
        loopt = self.loopt()
        uitslagen, gebeurd = gebeurtenissen()
        melding = ""
        if not loopt and gebeurd and gebeurd[0].get("stop"):
            melding = {"🏁": "klaar", "🛑": "gestopt: transferperiode", "✋": "vastgelopen — zie hieronder",
                       "💤": "klaar, FM afgesloten"}.get(gebeurd[0]["icoon"], "")
        toestand = self.fase or (TOESTAND.get(staat.get("knop", ""), staat.get("knop", "")) if aan else "FM is dicht")
        from autofm.mod import pauze as pauzeknop
        return {"datum": datum, "toestand": "gepauzeerd: jij speelt" if pauzeknop.gepauzeerd() else toestand,
                "loopt": loopt, "aan": aan, "pauze": pauzeknop.gepauzeerd(),
                "tot": str(self.tot or ""), "van": str(self.van or ""),
                "raam": (lambda r: r if r and r > datum else "")(volgend_raam(datetime.date.fromisoformat(datum))) if datum else "",
                "instellingen": {**instellingen(), "save": instellingen()["save"] or laatste_save()},
                "melding": melding, "uitslagen": uitslagen, "gebeurd": gebeurd,
                "knoppen": [b for b in vk if len(b) > 2 and not any(v in b.lower() for v in VERBODEN)][:12]}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--sleutel", required=True); a.add_argument("--poort", type=int, default=8766)
    a.add_argument("--model", default="qwen2.5:7b-instruct")
    x = a.parse_args()
    regie = Regie(Mod(x.sleutel), x.model)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def _antwoord(self, code, type_, body):
            b = body.encode("utf-8")
            self.send_response(code); self.send_header("Content-Type", type_)
            self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "no-store")
            self.end_headers(); self.wfile.write(b)

        def _route(self, post: bool):
            u = urllib.parse.urlparse(self.path)
            q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
            if q.get("k") != x.sleutel:
                return self._antwoord(403, "text/plain", "sleutel ontbreekt")
            if u.path == "/":
                return self._antwoord(200, "text/html; charset=utf-8", PAGINA)
            if u.path == "/status":
                return self._antwoord(200, "application/json", json.dumps(regie.status(), ensure_ascii=False))
            if u.path == "/archief":
                from autofm.mod import archief
                c = archief.db(archief_naam())
                lijst = archief.seizoenen(c)
                sz = q.get("seizoen") or (lijst[0] if lijst else "")
                uit = {"carriere": archief_naam(), "seizoenen": lijst, **(archief.overzicht(c, sz) if sz else {})}
                c.close()
                return self._antwoord(200, "application/json", json.dumps(uit, ensure_ascii=False))
            if not post:
                return self._antwoord(404, "text/plain", "onbekend")
            if u.path == "/start":
                regie.start(q.get("duur", "7"))
            elif u.path == "/instellingen":
                bewaar_instellingen(**{k: (v == "1" if k != "save" else v) for k, v in q.items() if k != "k"})
            elif u.path == "/pauze":
                from autofm.mod import pauze as pauzeknop
                pauzeknop.zet(not pauzeknop.gepauzeerd())
            elif u.path == "/stop":
                regie.stop.set()
            elif u.path == "/hoek":
                regie.mod.hoekknop()
            elif u.path == "/opslaan":
                regie.mod.opslaan()
            elif u.path == "/klik":
                regie.mod.klik(q.get("t", ""))
            return self._antwoord(200, "application/json", '{"ok":true}')

        def do_GET(self):
            self._route(False)

        def do_POST(self):
            self._route(True)

    from autofm.mod import telebot
    telebot.start(telegram(), regie, x.poort, x.sleutel)
    print(f"AutoFM op http://{telebot.pc_ip()}:{x.poort}/?k={x.sleutel}")
    ThreadingHTTPServer(("0.0.0.0", x.poort), Handler).serve_forever()


if __name__ == "__main__":
    main()
