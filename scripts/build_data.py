"""Build GreenBiome data catalogs from sibling project tables. Requires openpyxl and Pillow."""

import csv
import hashlib
from io import StringIO
import json
import sys

sys.dont_write_bytecode = True
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from openpyxl import load_workbook
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
REV = PROJECT / "analysis/13.revise_2026"
DATA = PROJECT / "data"
TBL = DATA / "Greenland_sample_tbls"
ARTICLE = PROJECT / "summary/article/Greenland_CHM2026"
OUT = ROOT / "data/catalogs"
OUT.mkdir(exist_ok=True)
(OUT / "cas_seqs").mkdir(exist_ok=True)
book = load_workbook(ARTICLE / "原始稿件/Greenland_supp_tables_pc_0831.xlsx", read_only=True, data_only=True)
pending = {}
sources = {}
counts = {}
manifest = {}
search = []
facts = {}


def read(path):
    sources[str(path.relative_to(PROJECT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="," if path.suffix == ".csv" else "\t"))


def rev(name):
    return read(REV / (name + ".csv"))


def sheet(i):
    rows = iter(book[f"Table S{i}"].values)
    next(rows)
    keys = next(rows)
    return [{k: v for k, v in zip(keys, r) if k} for r in rows if r[0] is not None]


def index(rows, key):
    result = {r[key]: r for r in rows}
    assert len(result) == len(rows), key
    return result


def pick(row, fields):
    return {k: row[k] for k in fields.split()}


def write(name, obj):
    pending[name + ".json"] = (
        json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False, default=str) + "\n"
    )


def catalog(name, rows, expected=None, page=None, identity=None, terms=(), filename=None):
    if expected is not None:
        assert len(rows) == expected, (name, len(rows), expected)
    counts[name] = len(rows)
    manifest[name] = filename or name
    write(manifest[name], rows)
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with StringIO(newline="") as f:
        writer = csv.DictWriter(f, fieldnames=keys, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        pending[manifest[name] + ".tsv"] = f.getvalue()
    if page:
        search.extend(
            [name, page, str(r[identity]), " ".join(str(r.get(k, "")) for k in terms)] for r in rows
        )
    return rows


def split_counts(rows, k):
    return dict(Counter(r[k] for r in rows))


def archive(name):
    return read(ROOT / "data" / name)


# 1. Field samples, sites, sequencing QC, primers & spike-in standards
age = index(rev("age/sample_input"), "SampleID")
profiles = index(read(TBL / "1.r16S_diversity.csv"), "")
assert profiles.keys() <= age.keys()
meta = index(read(TBL / "0.Sample_metadata.csv"), "Id")
qc = index(sheet(3), "SampleID")
samples = []
for r in sheet(2):
    sid = r["SampleID"]
    samples.append(
        {
            **r,
            "profiled_16S": sid in profiles,
            **{k: v for k, v in meta.get(sid, {}).items() if k and k not in r},
            **age[sid],
            **qc.get(sid, {}),
        }
    )
catalog("samples", samples, 283, "samples", "SampleID", ["site", "region"])

sites = index(rev("reference/field_sites"), "site")
for r in rev("age/site_means"):
    site = sites[r["site"]]
    site.update(r)
    group = [s for s in samples if s["site"] == r["site"]]
    site["Perzone"] = Counter(s["Perzone"] for s in group).most_common(1)[0][0]
catalog("sites", list(sites.values()), 64, "samples", "site", ["region", "transect"])
catalog("sequencing_qc", list(qc.values()), 260)
catalog("primers", sheet(12))
standards = sheet(13)
for r in standards:
    r["Standard ID"] = r["Standard ID"].replace("STANDER", "STANDARD")
assert all(len(list(r.values())[1]) == r["Length (bp)"] for r in standards)
catalog("standards", standards, 8)
write("protocols_standards", dict(primers=sheet(12), standards=standards))

# 2. Prokaryotic MAGs (GTDB R220)
tax = index(read(REV / "taxonomy_update/gtdb_r220_results/MAG_taxonomy_R220.tsv"), "user_genome")
ani = index(rev("reference/greenland_mag_quality_ani"), "id")
mags = archive("1.genome_info.txt")
for r in mags:
    key = r["ID"]
    old = r.pop("GTDB_classification").split(";")[1].replace("Eremibacterota", "Eremiobacterota")
    r.update(
        phylum_R214=old,
        **pick(tax[key], "classification phylum family genus species"),
        **pick(ani[key], "ani source_site"),
    )
    r["phylum_changed"] = old != r["phylum"]
    r["Group"] = {"Near complete": "Near-complete", "Medium quality": "Medium-quality", "Partial": "Partial"}[
        r["Group"]
    ]
catalog("mags", mags, 5307, "mags", "ID", ["phylum", "genus", "source_site"])
facts["mag_quality"] = split_counts(mags, "Group")
facts["dormibacterota_reclassified"] = sum(
    r["phylum_R214"] == "Dormibacterota" and r["phylum"] == "Chloroflexota" for r in mags
)

# 3. Viral genomes (MAVs)
viral = archive("2.viral_info.txt")
for r in viral:
    r.pop("anti_CRISPR_id", None)
catalog("viral", viral, 3130, "viral", "virus_id", ["checkv_quality", "taxonomy"])
acr = [
    r.split("\t")[0]
    for r in (DATA / "9.Virome/all_virus_antiCRISPR.out").read_text().splitlines()
    if r.strip()
]
facts["viral"] = {k: split_counts(viral, k) for k in ["checkv_quality", "PhaTYP", "topology", "CRISPR"]}
facts["viral"].update(
    anti_crispr_proteins=len(set(acr)),
    anti_crispr_mavs=len({s.rsplit("_", 1)[0] for s in acr}),
    host_named=int(index(rev("reference/archived_host_field_states"), "label")["Named phylum"]["n"]),
)
viral_ids = {r["virus_id"] for r in viral}
exact = set()
for line in (PROJECT / "analysis/9.Virome/spacer_virus.out").read_text().splitlines():
    q, target, identity, length, *_ = line.split("\t")
    if (
        target in viral_ids
        and target != q.split("@")[1]
        and float(identity) == 100
        and int(length) == int(q.rsplit("_", 2)[1])
    ):
        exact.add(target)
facts["viral"]["full_spacer_mavs"] = len(exact)
write("viral_summary", facts["viral"])

# 4. Fungi & putative plant DNA signals
fungi = [
    pick(
        r, "feature_id Scientific_name Official_rank NCBI_2025_TaxID Phylum Class Order Family Genus Species"
    )
    for r in read(REV / "taxonomy_update/ncbi_taxonomy_20250907/taxonomy_ncbi_2025-09-07.tsv")
    if r["Kingdom"] == "Fungi"
]
catalog("fungi", fungi, 366, "fungi", "feature_id", ["Scientific_name", "Family"], filename="fungi_species")
catalog("fungi_families", rev("community/fungal_family_ranks_coverage"), 119)

plants = catalog(
    "plants", archive("4.plant_list.txt"), 32, "plants", "Taxa", ["Family"], filename="plants_curated"
)
full = catalog("plants_s5", sheet(5), 122, "plants", "name", ["Family", "Genus"])
write("plants", dict(summary_32=plants, table_s5_122=full))

# 5. Biosynthetic gene clusters (BGCs)
bgcs = archive("6.bgc_info.txt")
for r in bgcs:
    r["total"] = sum(int(v) for k, v in r.items() if k != "ID")
    r["has_antismash_preview"] = (ROOT / "subpages/bgcs" / r["ID"] / "index.html").is_file()
catalog("bgcs", bgcs, 3600)
facts["bgcs"] = dict(
    total=sum(r["total"] for r in bgcs),
    previews=sum(r["has_antismash_preview"] for r in bgcs),
    clustered=6165,
    gcfs=1761,
    singletons=8427,
)
write("bgcs_summary", facts["bgcs"])

# 6. CRISPR-Cas systems & chunked Cas protein sequences
cas = archive("7.cas_info.txt")
systems = {}
proteins = []
chunks = defaultdict(dict)
for i, r in enumerate(cas):
    key = "GBcas" + str(i + 1)
    system = (r["genome"], r["Cas_id"])
    if system not in systems:
        systems[system] = dict(system=len(systems) + 1, **pick(r, "genome Cas_id type subtype"))
    proteins.append(
        dict(
            id=key,
            system=systems[system]["system"],
            protein=r["protein"],
            start=int(r["start"]),
            end=int(r["end"]),
            strand=r["strand"][0],
        )
    )
    chunks[i // 100][key] = r["sequence"]
for n, chunk in chunks.items():
    write(f"cas_seqs/chunk_{n:02}", chunk)
catalog("cas_systems", list(systems.values()), 1407)
catalog("crisprs", proteins, 3561, "crisprs", "id", ["protein"], filename="crisprs_meta")

# 7. Antibiotic resistance genes (ARGs)
args = archive("8.arg_info.txt")
for r in args:
    r["Broad Drug Class"] = r.pop("Drug_Class")
    r["CARD Drug Class"] = r.pop("Drug Class")
catalog("args", args, 1705, "args", "ARO Accession", ["ARO Name", "Broad Drug Class"])
facts["drug_classes"] = len({r["Broad Drug Class"] for r in args} - {"NA", ""})

# 8. Functional genes: element cycles, CAZymes, cold-adaptation classes & pathways
genes = read(TBL / "3.Element_cycle_info.csv")
abund = read(TBL / "3.Element_cycle_abundance.csv")
for r in genes:
    r.pop("")
    for window in ["Young", "Old"]:
        vals = [
            float(x[r["KO"]])
            for x in abund
            if age[x[""]]["window"] == window and x.get(r["KO"]) not in (None, "NA", "")
        ]
        r[window + "_median"] = median(vals) if vals else None
catalog("genes_cycle", genes, 139, "genes", "KO", ["Gene", "Type", "Pathway"])
cold = Counter(r["Cold_adaptation_category"] for r in read(DATA / "6.function/cold_gene_list.txt"))
functional = dict(
    genes_cycle=genes,
    cazy_sites=catalog("cazy_sites", rev("community/cazy_site_medians"), 63),
    cold=catalog("cold_categories", [dict(category=k, ortholog_records=v) for k, v in cold.items()]),
)
write("genes_functional", functional)
pathways = read(TBL / "5.some_functional_abundance2.csv")
for r in pathways:
    r["SampleID"] = r.pop("")
catalog("functional_pathways", pathways)

# 9. Cultured isolate biobank: 63 genomes (61 strict HQ / 49 species), 482 ASVs, 727 BGCs, 36 RNA-seq libraries
isolates = rev("isolates/isolate_genome_ledger_63")
for r in isolates:
    r["source_site"] = age.get(r["SampleID"], {}).get("site")
catalog(
    "isolates_genomes", isolates, 63, "isolates", "New_Isolate_ID", ["StrainID", "Genus_clean", "source_site"]
)
catalog("isolates_asvs", sheet(9), 482, "isolates", "qseqid", ["Genus", "Species"])
catalog("isolates_bgcs", rev("isolates/isolate_BGC_summary_63"), 727)

libs = rev("isolates/library_ledger")
for r in libs:
    for private in ["archived_bam_path", "file"]:
        r.pop(private, None)
catalog("libraries", libs, 36)

iso_subsets = rev("isolates/isolate_catalogue_expansion_summary")
hq_row, rep_row = iso_subsets[2], iso_subsets[3]

facts.update(
    transects=len(split_counts(samples, "transect")),
    metagenome_Tbp=round(sum(int(r["Raw_bases"]) for r in qc.values()) / 1e12, 1),
    profiles_16S=len(profiles),
    reads_16S_million=83.8,
    genes_million_lower_bound=468,
    array_MAGs=4313,
    site_windows=split_counts(list(sites.values()), "window"),
    cycle_rows_with_abundance=sum(r["Young_median"] is not None for r in genes),
    fungal_species_rank=sum(r["Official_rank"] == "species" for r in fungi),
    isolates=dict(
        hq_genomes=int(hq_row["Genomes"]),
        axenic_hq=int(iso_subsets[1]["Genomes"]),
        rescued_hq=int(hq_row["Genomes"]) - int(iso_subsets[1]["Genomes"]),
        species_reps=int(rep_row["Genomes"]),
        novel_species=int(rep_row["Novel_GTDB_Species_Genomes"]),
        novel_species_pct=float(rep_row["Novel_GTDB_Species_Pct"]),
        rep_bgcs=int(rep_row["Total_BGCs"]),
        rep_gcfs=int(rep_row["Unique_GCFs"]),
    ),
)

assert list(facts["mag_quality"].get(k) for k in ["Near-complete", "Medium-quality", "Partial"]) == [
    1479,
    2852,
    976,
]
assert facts["bgcs"]["total"] == 14592 and facts["bgcs"]["previews"] == 6
assert counts["libraries"] == 36
assert facts["viral"]["checkv_quality"] == {"Complete": 661, "High-quality": 571, "Medium-quality": 1898}
assert facts["viral"]["anti_crispr_mavs"] == 119 and facts["viral"]["anti_crispr_proteins"] == 121
assert facts["drug_classes"] == 28 and facts["dormibacterota_reclassified"] == 271
assert set(sites) == {r["site"] for r in samples}
assert all(r["source_site"] in sites for r in mags + isolates)

write("search_index", search)
for path in [
    ARTICLE / "原始稿件/Greenland_supp_tables_pc_0831.xlsx",
    DATA / "9.Virome/all_virus_antiCRISPR.out",
    PROJECT / "analysis/9.Virome/spacer_virus.out",
]:
    sources[str(path.relative_to(PROJECT))] = hashlib.sha256(path.read_bytes()).hexdigest()
write(
    "provenance",
    dict(
        input_sha256=sources,
        gene_medians="Median of the archived element-cycle matrix within each soil age window. Null means the KO column was absent.",
    ),
)
write("site_summary", dict(version="2026-11-30", counts=counts, datasets=manifest, facts=facts))

# Remove stale generated catalog files that are no longer part of the resource build
expected_paths = {OUT / fn for fn in pending}
for existing in list(OUT.glob("*")) + list((OUT / "cas_seqs").glob("*")):
    if existing.is_file() and existing not in expected_paths:
        existing.unlink()

# Publish each validated file by atomic rename
for filename, content in pending.items():
    path = OUT / filename
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(content)
    temp.replace(path)

# Optimize display images
img = ROOT / "assets/img"
for size in [96, 256]:
    im = Image.open(ROOT / "icon.png").convert("RGBA")
    im.thumbnail((size, size))
    im.quantize(128).save(img / f"logo-{size}.png", optimize=True)
tree = Image.open(ROOT / "data/1.tree.jpg")
tree.thumbnail((2100, 2100))
tree.save(img / "mag-tree.jpg", quality=74, optimize=True)
crispr_img = Image.open(ROOT / "data/7.ex_cripsr.jpg").convert("RGB")
crispr_img.thumbnail((1600, 1600))
crispr_img.save(img / "crispr-example.jpg", quality=80, optimize=True)

from pages import build

build(ROOT)
print(json.dumps(dict(counts=counts, facts=facts), indent=2))
