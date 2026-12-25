"""Behaviour of assets/index.html, run in Node with a stub DOM (no browser needed)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).resolve().parents[1] / "assets" / "index.html"

STUB = """
const els={},el=s=>els[s]??={innerHTML:'',textContent:'',checked:false,classList:{add(){}},insertAdjacentHTML(p,h){this.innerHTML+=h},scrollIntoView(){}};
globalThis.document={title:'T',querySelector:el,querySelectorAll:()=>[],addEventListener(){}};
globalThis.innerHeight=800;globalThis.location={search:''};globalThis.localStorage={getItem:()=>null,setItem(k,v){this[k]=v}};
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


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_show_answer_is_not_scored_and_stops_the_clock(tmp_path):
    script = re.search(r"<script>\n(.*?)</script>", HTML.read_text(encoding="utf-8"), re.S)[1]
    f = tmp_path / "quiz.js"
    f.write_text(STUB + script + SCENARIO, encoding="utf-8")
    r = subprocess.run(["node", str(f)], capture_output=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert "Answer shown" in out["shown"] and "B. y" in out["shown"] and "because" in out["shown"]
    assert out["saved"] == 0
    assert out["stopwatch"].endswith("0:02")
    assert out["resumed"].endswith("0:03")
    assert "s → No" in out["matrix"]
    assert out["ok"] is True and "✓ Correct" in out["checked"]
    assert out["countdown"].endswith("58s") and out["savedAfter"] == 1
