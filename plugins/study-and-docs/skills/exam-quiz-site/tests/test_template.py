"""Behaviour of assets/index.html, run in Node with a stub DOM (no browser needed)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).resolve().parents[1] / "assets" / "index.html"

STUB = """
const els={},el=s=>els[s]??={innerHTML:'',textContent:'',checked:false,classList:{add(){}},insertAdjacentHTML(p,h){this.innerHTML+=h},scrollIntoView(){},focus(){}};
globalThis.document={title:'T',querySelector:el,querySelectorAll:()=>[],addEventListener(){}};
globalThis.innerHeight=800;globalThis.root={dataset:{}};globalThis.location={search:''};globalThis.localStorage={getItem:()=>null,setItem(k,v){this[k]=v}};
globalThis.fetch=()=>new Promise(()=>{});
let ticks=new Map(),n=0;globalThis.setInterval=f=>(ticks.set(++n,f),n);globalThis.clearInterval=i=>ticks.delete(i);
const second=()=>[...ticks.values()].forEach(f=>f());
"""

SCENARIO = """
ALL=[{id:1,type:'single',question:'Q',options:[{key:'A',text:'x'},{key:'B',text:'y'}],answer:['B'],explanation:'because'},
     {id:2,type:'matrix',question:'Q',items:[{text:'s',options:['Yes','No'],answer:'No'}],explanation:'why'}];
ALL.forEach(q=>byId[q.id]=q);
const out={};
start('all');second();second();reveal();
out.shown=$('#fb').innerHTML;out.saved=Object.keys(prog).length;second();out.stopwatch=$('#sw').textContent;
go(1);second();out.resumed=$('#sw').textContent;reveal();out.matrix=$('#fb').innerHTML;
go(-1);draft.k=['B'];check();out.checked=$('#fb').innerHTML;out.ok=prog[1].ok;
$('#timed').checked=true;start('all');go(1);second();second();reveal();second();out.countdown=$('#t').textContent;out.savedAfter=Object.keys(prog).length;
console.log(JSON.stringify(out));
"""


PICKER = """
const q=(id,extra)=>({id,type:'single',question:'Q',options:[{key:'A',text:'x'},{key:'B',text:'y'}],answer:['A'],...extra});
const out={};
ALL=[q(1),q(2)];home();out.plain=$('#app').innerHTML;
ALL=[q(1,{chapter:'One',book:'First'}),q(2,{chapter:'Two',book:'First'}),q(3,{chapter:'Two',book:'Second'})];
ALL.forEach(x=>byId[x.id]=x);
const queueFor=v=>{choose(v);start('all');return queue};
home();out.home=$('#app').innerHTML;
out.chapter=queueFor('First|Two');out.book=queueFor('#First');out.all=queueFor('');
choose('Second|Two');out.filtered=$('#app').innerHTML;
console.log(JSON.stringify(out));
"""


def run_js(tmp_path, scenario):
    script = re.search(r"<script>\n(.*?)</script>", HTML.read_text(encoding="utf-8"), re.S)[1]
    f = tmp_path / "quiz.js"
    f.write_text(STUB + script + scenario, encoding="utf-8")
    r = subprocess.run(["node", str(f)], capture_output=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_dark_theme_overrides_every_colour_token():
    css = HTML.read_text(encoding="utf-8").split("</style>")[0]
    light, dark = (set(re.findall(r"(--\w+):#", re.search(sel + r"\{(.*?)\}", css)[1])) for sel in (":root", r"\[data-theme=dark\]"))
    assert light == dark
    rules = css.split("*{box-sizing", 1)[1]
    assert set(re.findall(r"#[0-9a-fA-F]{3,6}\b", rules)) <= {"#000"}  # only the progress strip's mask


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_chapter_picker_only_with_chapters_and_filters_the_pool(tmp_path):
    out = run_js(tmp_path, PICKER)
    assert 'class="pick"' not in out["plain"] and 'class="pick"' in out["home"]
    assert out["chapter"] == [2] and out["book"] == [1, 2] and out["all"] == [1, 2, 3]
    assert out["home"].count('<details class="sec" >') == 2 and 'class="sec" open' not in out["home"]  # books start collapsed
    assert out["filtered"].count('class="sec" open') == 1  # only the chosen chapter's book is open
    assert "1 questions:" in out["filtered"] and "Unanswered (1)" in out["filtered"]


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_show_answer_is_not_scored_and_stops_the_clock(tmp_path):
    out = run_js(tmp_path, SCENARIO)
    assert "Answer shown" in out["shown"] and "B. y" in out["shown"] and "because" in out["shown"]
    assert out["saved"] == 0
    assert out["stopwatch"].endswith("0:02")
    assert out["resumed"].endswith("0:03")
    assert "s: No" in out["matrix"]
    assert out["ok"] is True and ">Correct<" in out["checked"]
    assert out["countdown"].endswith("58s") and out["savedAfter"] == 1
