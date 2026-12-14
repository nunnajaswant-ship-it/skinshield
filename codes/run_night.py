"""SkinShield - one-command overnight run for the E1 image-accuracy work.

Paste one command, press Enter, walk away. It:

  1. checks Python, the libraries, the disk, and the input files BEFORE starting
  2. keeps the machine awake so Windows sleep cannot stall it (per-process, no admin)
  3. makes sure the sealed split exists (runs E0 if not)
  4. runs E1 feature extraction (multi-layer CLS + patch statistics), resumable
  5. runs E1 training on the sealed split (5 variants + hierarchy head)
  6. writes REPORT_E1.txt and prints the results table, sorted best first

Everything is logged to <out>/night.log. If a phase fails it stops there, says
why, and leaves the partial work in place so a rerun resumes rather than restarts.

Typical use, from E:\\SkinShield:

    python run_night.py

Optional:
    --skip-extract       go straight to training (features already exist)
    --batch 16           extraction batch size
    --out E:\\SkinShield\\e1
"""
import argparse
import ctypes
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import urllib.request

RAW = "https://raw.githubusercontent.com/nunnajaswant-ship-it/skinshield/main/codes/"
SCRIPTS = ("e1_extract.py", "e1_train.py", "e0_sealed_split.py")

ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001


def keep_awake():
    try:
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
        return True
    except Exception:
        return False


def allow_sleep():
    try:
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)
    except Exception:
        pass


def free_gb(path):
    try:
        root = os.path.splitdrive(os.path.abspath(path))[0] + "\\"
        return round(shutil.disk_usage(root).free / 1e9, 1)
    except Exception:
        return -1


def preflight(py, out, manifest, split, image_root, need_images):
    problems = []
    print("[check] python      :", sys.version.split()[0])
    print("[check] cpus        :", os.cpu_count())
    print("[check] free disk   :", free_gb(out), "GB on", os.path.splitdrive(os.path.abspath(out))[0])
    for mod in ("numpy", "pandas", "torch", "open_clip", "sklearn", "PIL", "tqdm"):
        try:
            __import__(mod)
            print("[check] %-12s: ok" % mod)
        except Exception as e:
            problems.append("python package missing: %s (%s)" % (mod, e))
    if not os.path.exists(manifest):
        problems.append("manifest not found: " + manifest)
    if not os.path.exists(split):
        print("[check] sealed split missing -> will run E0 first")
    if need_images:
        roots = [r.strip() for r in image_root.split(";") if r.strip()]
        have_root = any(os.path.isdir(r) for r in roots)
        have_col = False
        try:
            import pandas as pd
            head = pd.read_csv(manifest, nrows=5, low_memory=False)
            if "img_path" in head.columns:
                have_col = float(head["img_path"].astype(str).map(os.path.exists).mean()) > 0.5
                if have_col:
                    print("[check] manifest img_path column: usable")
        except Exception:
            pass
        if not have_root and not have_col:
            problems.append("no image root found (%s) and manifest has no usable img_path column"
                            % image_root)
        elif have_root:
            print("[check] image root ok:", [r for r in roots if os.path.isdir(r)])
    if free_gb(out) >= 0 and free_gb(out) < 8:
        problems.append("less than 8 GB free on the output drive")
    if problems:
        print("\n[check] STOPPING - fix these first:")
        for p in problems:
            print("   -", p)
        return False
    print("[check] all good\n")
    return True


def stream(cmd, log):
    """Run a child process, echo its output to screen and to the log."""
    print("\n$ " + " ".join(cmd) + "\n")
    log.write("\n$ " + " ".join(cmd) + "\n")
    log.flush()
    t0 = time.time()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, bufsize=1, cwd=os.path.dirname(os.path.abspath(__file__)))
    for line in p.stdout:
        sys.stdout.write(line)
        log.write(line)
        log.flush()
    p.wait()
    mins = (time.time() - t0) / 60
    print("\n[run] exit code %d after %.1f min" % (p.returncode, mins))
    log.write("\n[run] exit code %d after %.1f min\n" % (p.returncode, mins))
    return p.returncode


def ensure_scripts():
    here = os.path.dirname(os.path.abspath(__file__))
    for s in SCRIPTS:
        path = os.path.join(here, s)
        if os.path.exists(path):
            continue
        print("[setup] downloading", s)
        try:
            urllib.request.urlretrieve(RAW + s, path)
        except Exception as e:
            print("[setup] could not download %s: %s" % (s, e))
            return False
    return True


def report(out, log):
    p = os.path.join(out, "e1_results.json")
    if not os.path.exists(p):
        print("\n[report] no e1_results.json found - training did not finish")
        return
    r = json.load(open(p))
    res = r["results"]
    order = ["A_cls12", "B_multilayer", "C_plus_patch", "D_plus_text", "E_hierarchy"]
    lines = []
    lines.append("=" * 66)
    lines.append(" SkinShield E1 - results on the sealed split")
    lines.append("=" * 66)
    lines.append(" %-16s %8s %10s %10s" % ("variant", "acc", "balanced", "macro-F1"))
    lines.append(" " + "-" * 62)
    base = res.get("A_cls12", {}).get("macro_f1", 0.0)
    for k in order:
        if k in res:
            v = res[k]
            mark = "  <- best" if k == r.get("best_variant") else ""
            lines.append(" %-16s %8.4f %10.4f %10.4f%s" %
                         (k, v.get("acc", 0), v.get("balanced", 0), v.get("macro_f1", 0), mark))
    if "E_hierarchy" in res:
        lines.append("")
        lines.append(" hierarchy mixing weight (lambda): %.2f, base variant: %s" %
                     (res["E_hierarchy"].get("lambda", 0), res["E_hierarchy"].get("base_variant", "-")))
        lines.append(" delta vs baseline A: %+.4f macro-F1" %
                     (res["E_hierarchy"]["macro_f1"] - base))
    lines.append("")
    lines.append(" per-class table: " + os.path.join(out, "per_class_e1.csv"))
    lines.append("=" * 66)
    text = "\n".join(lines)
    print("\n" + text)
    log.write("\n" + text + "\n")
    with open(os.path.join(out, "REPORT_E1.txt"), "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print("\n[report] saved to " + os.path.join(out, "REPORT_E1.txt"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--image-root", default=r"E:\SkinShield\images;E:\imgs")
    ap.add_argument("--out", default=r"E:\SkinShield\e1")
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--skip-extract", action="store_true")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    log = open(os.path.join(args.out, "night.log"), "a", encoding="utf-8")
    log.write("\n\n==== run started %s ====\n" % time.strftime("%Y-%m-%d %H:%M:%S"))

    print("=" * 66)
    print(" SkinShield overnight run")
    print(" started:", time.strftime("%Y-%m-%d %H:%M:%S"))
    print(" output :", args.out)
    print("=" * 66)

    awake = keep_awake()
    print("[run] keeping the machine awake:", "yes" if awake else "could not set (set sleep to Never)")
    time.sleep(1)

    if not ensure_scripts():
        allow_sleep()
        return 2
    if not preflight(sys.executable, args.out, args.manifest, args.split,
                     args.image_root, need_images=not args.skip_extract):
        allow_sleep()
        return 1

    here = os.path.dirname(os.path.abspath(__file__))

    if not os.path.exists(args.split):
        print("\n[phase 0] sealed split missing, building it")
        rc = stream([sys.executable, os.path.join(here, "e0_sealed_split.py"),
                     "--manifest", args.manifest, "--out", os.path.dirname(args.split)], log)
        if rc != 0:
            allow_sleep()
            return 1

    if not args.skip_extract:
        print("\n[phase 1] feature extraction - this is the long one, 3-6 h")
        rc = stream([sys.executable, os.path.join(here, "e1_extract.py"),
                     "--manifest", args.manifest, "--split", args.split,
                     "--image-root", args.image_root, "--out", args.out,
                     "--batch", str(args.batch)], log)
        if rc != 0:
            print("\n[phase 1] failed. Partial features are kept; rerun to resume.")
            allow_sleep()
            return 1

    if args.skip_extract:
        need = ["index.csv"] + [k + ".npy" for k in
                                ("cls12_proj", "cls6", "cls9", "pmean", "pstd", "txt")]
        missing = [f for f in need if not os.path.exists(os.path.join(args.out, f))]
        if missing:
            print("\n[phase 1] --skip-extract was given but these are missing:", ", ".join(missing))
            allow_sleep()
            return 1
        print("\n[phase 1] skipped by request; all six feature files present")
    else:
        prog = os.path.join(args.out, "progress.json")
        if not os.path.exists(prog):
            print("\n[phase 1] no progress.json - extraction did not run")
            allow_sleep()
            return 1
        d = json.load(open(prog))
        if d.get("done", 0) < d.get("n", 0):
            print("\n[phase 1] extraction incomplete (%d/%d) - rerun to resume" %
                  (d.get("done", 0), d.get("n", 0)))
            allow_sleep()
            return 1
        print("\n[phase 1] extraction complete: %d/%d images" % (d.get("done", 0), d.get("n", 0)))

    print("\n[phase 2] training and comparing probes")
    rc = stream([sys.executable, os.path.join(here, "e1_train.py"),
                 "--feat", args.out, "--split", args.split,
                 "--manifest", args.manifest], log)
    if rc != 0:
        print("\n[phase 2] failed - features are safe, send the log tail")
        allow_sleep()
        return 1

    report(args.out, log)
    log.write("==== run finished %s ====\n" % time.strftime("%Y-%m-%d %H:%M:%S"))
    log.close()
    allow_sleep()
    print("\n[run] finished at", time.strftime("%H:%M:%S"))
    print("[run] in the morning, the file to read is", os.path.join(args.out, "REPORT_E1.txt"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
