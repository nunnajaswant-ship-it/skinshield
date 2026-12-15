"""E4 - build a manual label-audit kit (sample images + a browser review page).

Samples N images per class, copies them into one folder, and writes a single
self-contained HTML page. You open the page, judge each image with one keystroke,
and export a CSV at the end. Nothing is uploaded; everything stays on the machine.

    python e4_make_audit.py --subset D:\\SkinShield\\e2_subset --per-class 40 \
        --out D:\\SkinShield\\audit

Verdicts:
    1 Correct      - the image shows the claimed condition
    2 Wrong label  - it is a skin lesion, but not the claimed condition
    3 No lesion    - no visible skin lesion (body part, scene, face, document)
    4 Unsure       - cannot tell
"""
import argparse
import json
import os
import shutil

import pandas as pd

HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>SkinShield label audit</title>
<style>
 body{font-family:Segoe UI,Arial,sans-serif;background:#0f1720;color:#e8eef5;margin:0}
 #wrap{max-width:1100px;margin:0 auto;padding:18px}
 #bar{height:8px;background:#22303f;border-radius:4px;overflow:hidden;margin-bottom:14px}
 #fill{height:100%;background:#0b5d57;width:0%}
 #top{display:flex;justify-content:space-between;font-size:14px;color:#9fb0c0;margin-bottom:8px}
 #claim{font-size:22px;font-weight:700;margin:6px 0 14px}
 #claim span{color:#5ad1c2}
 #imgbox{background:#000;border-radius:8px;display:flex;align-items:center;justify-content:center;height:60vh}
 img{max-width:100%;max-height:100%;object-fit:contain}
 #btns{display:flex;gap:10px;margin-top:16px;flex-wrap:wrap}
 button{flex:1;min-width:150px;padding:14px;border-radius:8px;border:1px solid #2a3a4a;background:#18242f;color:#e8eef5;font-size:15px;cursor:pointer}
 button:hover{background:#22303f}
 button b{display:block;font-size:18px;margin-bottom:2px}
 #ok{border-color:#0b5d57} #ok:hover{background:#0b5d57}
 #bad{border-color:#7a2e2e} #bad:hover{background:#7a2e2e}
 #none{border-color:#6b5a1e} #none:hover{background:#6b5a1e}
 #uns{border-color:#334} #uns:hover{background:#334}
 #foot{margin-top:14px;color:#9fb0c0;font-size:13px;line-height:1.6}
 a{color:#5ad1c2}
 #done{display:none;padding:30px;background:#132b26;border:1px solid #0b5d57;border-radius:10px}
</style></head><body><div id="wrap">
<div id="top"><span id="pos"></span><span id="counts"></span></div>
<div style="font-size:12px;color:#6f8296;margin-bottom:6px">images in this kit: __N__</div>
<div id="bar"><div id="fill"></div></div>
<div id="claim">Claimed class: <span id="cls"></span></div>
<div id="imgbox"><img id="im" alt="" onerror="this.style.display='none';var e=document.getElementById('err');e.style.display='block';e.textContent='Could not load: '+this.src;"></div>
<div id="err" style="display:none;color:#ff8080;font-size:14px;margin-top:8px"></div>
<div id="btns">
  <button id="ok"  onclick="v('correct')"><b>1</b>Correct</button>
  <button id="bad" onclick="v('wrong')"><b>2</b>Wrong label</button>
  <button id="none" onclick="v('no_lesion')"><b>3</b>No lesion</button>
  <button id="uns" onclick="v('unsure')"><b>4</b>Unsure</button>
</div>
<div id="foot">
 Keys: <b>1</b> correct, <b>2</b> wrong, <b>3</b> no lesion, <b>4</b> unsure, <b>Backspace</b> undo last.<br>
 Progress is saved in this browser automatically. When finished click <a href="#" onclick="exp();return false">Export CSV</a>.
</div>
<div id="done"><h2>All images judged</h2><p><a href="#" onclick="exp();return false">Export the CSV now</a>, then give it to Athena.</p></div>
</div>
<script>
const DATA = __DATA__;
const KEY = "skinshield_audit_v1";
let i = 0;
let verdicts = JSON.parse(localStorage.getItem(KEY) || "{}");
function save(){ localStorage.setItem(KEY, JSON.stringify(verdicts)); }
function render(){
  if (i >= DATA.length){
    document.getElementById("im").style.display="none";
    document.getElementById("done").style.display="block";
    document.getElementById("pos").textContent = "complete";
  } else {
    const d = DATA[i];
    document.getElementById("im").src = d.f;
    document.getElementById("cls").textContent = d.c;
    document.getElementById("pos").textContent = (i+1) + " of " + DATA.length;
  }
  const n = Object.keys(verdicts).length;
  document.getElementById("counts").textContent = n + " judged";
  document.getElementById("fill").style.width = (100*n/DATA.length).toFixed(1) + "%";
}
function v(x){ if (i>=DATA.length) return; verdicts[DATA[i].f] = x; save(); i++; render(); }
function back(){ if (i>0){ i--; delete verdicts[DATA[i].f]; save(); render(); } }
document.addEventListener("keydown", e=>{
  if (e.key==="1") v("correct");
  else if (e.key==="2") v("wrong");
  else if (e.key==="3") v("no_lesion");
  else if (e.key==="4") v("unsure");
  else if (e.key==="Backspace"){ e.preventDefault(); back(); }
});
function exp(){
  let rows = [["file","claimed","verdict"]];
  for (const d of DATA) rows.push([d.f, d.c, verdicts[d.f] || "unjudged"]);
  const csv = rows.map(r=>r.map(x=>'"'+String(x).replace(/"/g,'""')+'"').join(",")).join("\\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([csv], {type:"text/csv"}));
  a.download = "audit_verdicts.csv"; a.click();
}
render();
</script></body></html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subset", default=r"D:\SkinShield\e2_subset")
    ap.add_argument("--per-class", type=int, default=40)
    ap.add_argument("--out", default=r"D:\SkinShield\audit")
    ap.add_argument("--seed", type=int, default=11)
    args = ap.parse_args()

    df = pd.read_csv(os.path.join(args.subset, "subset.csv"))
    df = df[df["split"] == "train"]
    parts = []
    for cls, g in df.groupby("condition"):
        parts.append(g.sample(min(len(g), args.per_class), random_state=args.seed))
    samp = pd.concat(parts).reset_index(drop=True)
    print("[e4] sampled %d images across %d classes" % (len(samp), samp["condition"].nunique()))

    os.makedirs(os.path.join(args.out, "images"), exist_ok=True)
    cache = os.path.join(args.subset, "images_cache")
    records = []
    for n, (_, row) in enumerate(samp.iterrows()):
        rel = str(row["rel_path"]).replace("/", os.sep)
        src = os.path.join(cache, os.path.basename(rel))
        if not os.path.exists(src):
            src = os.path.join(args.subset, rel)
        dst_name = "a%05d.jpg" % n
        shutil.copyfile(src, os.path.join(args.out, "images", dst_name))
        abs_dir = os.path.abspath(args.out).replace("\\", "/")
        records.append({"f": "file:///" + abs_dir + "/images/" + dst_name,
                        "c": str(row["condition"]),
                        "src": str(row["filename"])})

    pd.DataFrame(records).to_csv(os.path.join(args.out, "audit_index.csv"), index=False)
    html = HTML.replace("__N__", str(len(records))).replace("__DATA__", json.dumps(records))
    with open(os.path.join(args.out, "audit.html"), "w", encoding="utf-8") as f:
        f.write(html)
    print("[e4] wrote", os.path.join(args.out, "audit.html"))
    print("[e4] open that file in a browser, judge with keys 1-4, export the CSV at the end")


if __name__ == "__main__":
    main()
