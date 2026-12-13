"""Verify the published TALYS tables with Python 3.9+ and no third-party packages."""
import csv, gzip, hashlib, json, math, sys
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path

BASE = Path(__file__).resolve().parent

def need(ok, message):
    if not ok:
        raise ValueError(str(message))

def read(path):
    return json.loads((BASE / path).read_text(encoding="utf8"))

def rows(path):
    with (BASE / path).open(encoding="utf8", newline="") as stream:
        yield from csv.DictReader(stream)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def assess_channels(index):
    channels = defaultdict(list)
    terms = defaultdict(list)
    for row in rows("auxiliary/prefission_chances.csv"):
        rid = row["run_id"]
        item = index[rid]
        z, a = int(row["parent_z"]), int(row["parent_a"])
        sig = float(row["total_fission_xs_mb"])
        xs = float(row["fission_xs_mb"])
        n = item["a0"] - a if z == item["z0"] else None
        expected = "" if n is None else str(n+1)
        need(row["neutron_only_chance"] == expected and
             row["nu_pre_fission"] == ("" if n is None else str(n)), rid)
        need(sig > 0 and xs >= 0 and float(row["fraction"]) == xs / sig, rid)
        channels[rid, expected].append(xs)
        if n is not None:
            terms[rid].append((n, xs))
    fractions = defaultdict(list)
    for row in rows("auxiliary/chance_fractions.csv"):
        rid, tag = row["run_id"], row["neutron_only_chance"]
        sig = float(row["total_fission_xs_mb"])
        xs = math.fsum(channels.pop((rid, tag)))
        need(xs == float(row["fission_xs_mb"]) and float(row["fraction"]) == xs/sig, rid)
        fractions[rid].append(xs/sig)
    need(not channels and fractions.keys() == index.keys(), "missing channels")
    for row in rows("auxiliary/neutron_balance.csv"):
        rid = row["run_id"]
        reported = float(row["reported_fraction_sum"])
        total = math.fsum(fractions.pop(rid))
        mean = math.fsum(n*x for n,x in terms[rid]) / math.fsum(x for n,x in terms[rid])
        need(abs(total-reported)<1e-12 and abs(mean-float(row["conditional_mean_nu_pre_neutron_only"]))<1e-12, rid)
    need(not fractions,"missing neutron summaries")

def main():
    full = "--full" in sys.argv
    for row in rows("audit/SHA256SUMS.csv"):
        path = BASE / row["file"]
        need(path.stat().st_size == int(row["bytes"]) and sha(path.read_bytes()) == row["sha256"], path)
    qc = read("audit/validation.json")
    ts = {r["target"]: r for r in rows("targets.csv")}
    runs = list(rows("run_index.csv"))
    index = {r["run_id"]: r for r in runs}
    expected = {(t,e) for t in ts for e in range(1,41)}
    actual = {(r["reaction"].split("(")[0], int(r["e_inc_mev"])) for r in runs}
    need(len(ts)==31 and len(runs)==len(index)==1240 and expected==actual, "energy grid")
    source = {r["run_id"]: r for r in rows("audit/source_hashes.csv")}
    stats = {r["run_id"]: r for r in rows("audit/run_counts.csv")}
    need(source.keys()==stats.keys()==index.keys() and not list(rows("seeds.csv")), "run IDs")
    for r in runs:
        t = ts[r["reaction"].split("(")[0]]
        r.update(z0=int(t["z_target"]),a0=int(t["a_target"])+1)
        need(r["system"]==t["cn"] and r["training_approved"]=="false",r["run_id"])
        E = float(t["sn_mev"])+float(t["lab_to_cm"])*int(r["e_inc_mev"])+float(t["exc_target_mev"])
        need(abs(E-float(r["e_star_mev"]))<1e-11,r["run_id"])
    assess_channels(index)
    schema = read("schemas/tables.json")["tables"]
    head = (",".join(x["name"] for x in schema["yield_long_v1"]["fields"])+"\n").encode()
    outputs = {"post_ind":"main/talys.csv.gz", **{k:f"auxiliary/{k}/talys.csv.gz" for k in ("pre_ind","mass","charge")}}
    counts = Counter()
    merged = hashlib.sha256(head)
    flags = zeros = 0
    with ExitStack() as stack:
        streams = {k:stack.enter_context(gzip.open(BASE / f,"rb")) for k,f in outputs.items()}
        need(all(st.readline()==head for st in streams.values()),"headers")
        issues = csv.DictReader(stack.enter_context(gzip.open(BASE / "audit/zero_yield_positive_xs.csv.gz","rt",encoding="utf8",newline="")))
        for r in runs:
            rid = r["run_id"]
            md = read(r["record_file"])
            need(md["run_id"]==rid and md["corpus"]=="talys" and md["random_seeds"]["count"]==0, rid)
            need(md["model"]["executable_sha256"]==qc["exe_sha256"] and md["quality"]["training_approved"] is False, rid)
            need(sha((BASE / md["files"]["inputs"]).read_bytes())==source[rid]["input_sha256"],rid)
            sums = defaultdict(list)
            isotopes = {}
            for role,stream in streams.items():
                data = gzip.decompress((BASE / md["files"]["tables"][role]).read_bytes())
                need(data.startswith(head) and data[len(head):]==stream.read(len(data)-len(head)),(rid,role))
                counts[role]+=data.count(b"\n")-1
                if role=="post_ind":
                    need(sha(data)==source[rid]["post_sha256"]==r["yields_sha256"],rid)
                    merged.update(data[len(head):])
                if not full:
                    continue
                seen = set()
                for v in csv.reader(data.decode("utf8").splitlines()[1:]):
                    need(len(v)==15 and v[:5]==["talys",r["system"],r["reaction"],r["e_inc_mev"],r["e_star_mev"]],rid)
                    need(v[10:14]==["","per_fission",rid,"model"],rid)
                    z,a,obs,stage = v[5:9]
                    x = float(v[9])
                    need(0<=x<=2 and stage in ("pre","post") and (z=="")==(obs=="mass") and (a=="")==(obs=="charge"),rid)
                    key = (stage,z,a)
                    need(key not in seen and role==(stage+"_ind" if obs=="ind" else obs),rid)
                    seen.add(key)
                    if obs=="ind":
                        isotopes[key]=x
                    sums[stage,obs].append(x)
            if not full:
                continue
            native = gzip.decompress((BASE / r["record_file"]).with_name("isotope_xs.csv.gz").read_bytes())
            need(sha(native)==source[rid]["isotope_xs_sha256"],rid)
            n_zero = 0
            for line in csv.DictReader(native.decode("utf8").splitlines()):
                for stage in ("post","pre"):
                    value = isotopes.pop((stage,line["z"],line["a"]))
                    sigma = float(line[stage+"_mb"])
                    if value==0 and sigma>0:
                        issue = next(issues)
                        need((issue["run_id"],issue["z"],issue["a"],issue["stage"],float(issue["cross_section_mb"]))==
                             (rid,line["z"],line["a"],stage,sigma),rid)
                        n_zero+=1
            need(not isotopes and n_zero==int(stats[rid]["post_zero_yield_positive_xs"])>0,rid)
            zeros+=n_zero
            for stage in ("pre","post"):
                observed = float(stats[rid]["sum_"+stage])
                for ob in ("ind","mass","charge"):
                    need(abs(math.fsum(sums[stage,ob])-observed)<1e-10,(rid,stage,ob))
            flag = any(abs(float(stats[rid]["sum_"+st])-2)>1e-4 for st in ("pre","post"))
            need(int(flag)==int(stats[rid]["abs_sum_diff_gt_1e_4"]),rid)
            flags+=flag
        need(all(not stream.read(1) for stream in streams.values()), "trailing records")
        if full:
            need(next(issues,None) is None and flags==qc["sum_flag_runs"] and zeros==qc["post_zero_xs_positive_rows"],"quality flags")
    need(dict(counts)==qc["rows"] and merged.hexdigest()==qc["main_uncompressed_sha256"],"aggregate mismatch")
    print("OK",len(index),"runs",dict(counts))
    if full:
        print("Preserved native flags:",flags,"runs outside tolerance and",zeros,"zero-yield rows with positive cross section")

if __name__=="__main__":
    main()
