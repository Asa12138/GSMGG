"""Render the directly servable GreenBiome data resource portal from the built catalog snapshot.

Focuses strictly on reusable Greenland soil microbiome data catalogs and biobank assets
(field samples, MAGs, viruses, fungi, putative plant DNA signals, functional genes, BGCs,
CRISPR-Cas, ARGs, and cultured isolates/RNA-seq libraries) while preserving the original
GSMGG visual identity.
"""

import json
from html import escape as esc
from openpyxl import load_workbook

NAMES = {
    "samples": "Samples & Sites",
    "mags": "MAGs",
    "viral": "Viruses",
    "fungi": "Fungi",
    "plants": "Plants",
    "genes": "Functional Genes",
    "bgcs": "BGCs",
    "crisprs": "CRISPR-Cas",
    "args": "ARGs",
    "isolates": "Cultured Isolates",
    "download": "Download",
    "contact": "Contact",
}

PAGE_TITLES = {
    "samples": "Samples, Sites & Metadata",
    "mags": "Metagenome-Assembled Genomes (MAGs)",
    "viral": "Viral Genomes (MAVs)",
    "fungi": "Fungal Taxonomic Catalog",
    "plants": "Putative Plant DNA Signals",
    "genes": "Functional Genes & Element Cycling",
    "bgcs": "Biosynthetic Gene Clusters (BGCs)",
    "crisprs": "CRISPR-Cas Defense Systems",
    "args": "Antibiotic Resistance Genes (ARGs)",
    "isolates": "Cultured Isolate Biobank",
    "download": "Data & Code Availability",
    "contact": "Contact & Research Team",
}

TABLES = {
    "samples": "samples sites sequencing_qc primers standards",
    "mags": "mags",
    "viral": "viral",
    "fungi": "fungi fungi_families",
    "plants": "plants plants_s5",
    "genes": "genes_cycle cazy_sites cold_categories functional_pathways",
    "bgcs": "bgcs",
    "crisprs": "crisprs cas_systems",
    "args": "args",
    "isolates": "isolates_genomes isolates_asvs isolates_bgcs libraries",
}

LABELS = {
    "mags": "MAGs (GTDB R220)",
    "viral": "Viral genomes (MAVs)",
    "args": "ARGs (CARD)",
    "plants": "Curated signals (32)",
    "plants_s5": "Full Table S5 (122)",
    "genes_cycle": "Element cycles (139)",
    "fungi": "NCBI taxonomic records (366)",
    "fungi_families": "Fungal families (119)",
    "crisprs": "Cas proteins (3,561)",
    "cas_systems": "Cas systems (1,407)",
    "bgcs": "MAG BGC composition (3,600)",
    "sequencing_qc": "Sequencing QC (260)",
    "cazy_sites": "CAZyme site profiles (63)",
    "cold_categories": "Cold-adaptation categories (8)",
    "functional_pathways": "Functional pathways (260)",
    "isolates_genomes": "Isolate genomes (63)",
    "isolates_asvs": "Isolate 16S ASVs (482)",
    "isolates_bgcs": "Isolate BGCs (727)",
    "libraries": "RNA-seq libraries (36)",
    "primers": "16S / qPCR primers (4)",
    "standards": "Spike-in standards (8)",
    "samples": "Soil samples (283)",
    "sites": "Field sites (64)",
}

FACETS = {
    "mags": "Group|phylum|source_site",
    "viral": "checkv_quality|PhaTYP|CRISPR|topology",
    "args": "Broad Drug Class|Resistance Mechanism",
    "plants": "Class|Order",
    "plants_s5": "Arctic_Genus|Greenland_Genus|Final_level",
    "bgcs": "has_antismash_preview",
    "crisprs": "strand",
    "cas_systems": "type|subtype",
    "fungi": "Official_rank|Phylum",
    "fungi_families": "family",
    "samples": "region|window|sequenced",
    "sites": "region|window|Perzone",
    "genes_cycle": "Type|Sub_type",
    "isolates_genomes": "Quality_tier|Origin_display|Genus_clean|Phylum_clean",
    "isolates_asvs": "Phylum",
    "isolates_bgcs": "BiG_SCAPE_class",
    "cazy_sites": "vegetation",
}

COLS = {
    "mags": "ID|Group|phylum|genus|Completeness (%)|Contamination (%)|Genome_size|source_site|ani",
    "viral": "virus_id|length|checkv_quality|PhaTYP|topology|CRISPR|Host_Phylum",
    "bgcs": "ID|total|has_antismash_preview|NRPS|Terpene|RiPPs|PKSI",
    "args": "ARO Accession|ARO Name|Broad Drug Class|CARD Drug Class|Resistance Mechanism",
    "samples": "SampleID|site|region|window|age_ka|ph|oc|sequenced",
    "sites": "site|region|Perzone|window|samples|metagenomes|ph|oc",
    "isolates_genomes": "New_Isolate_ID|StrainID|Genus_clean|Quality_tier|Completeness|Genome_Size_Mb|BGC_count|source_site|Is_Rep95_HQ",
    "isolates_bgcs": "BGC_ID|StrainID|BiG_SCAPE_class|Products|GCF|Is_Rep95_HQ",
    "isolates_asvs": "qseqid|Phylum|Genus|Species|pident|staxids",
    "fungi": "Scientific_name|Official_rank|NCBI_2025_TaxID|Phylum|Family",
    "genes_cycle": "KO|Gene|Type|Sub_type|Pathway",
}

TITLE = "GreenBiome: A multi-domain genomic, isolate, and functional resource for Greenlandic soils"

TEAM_MEMBERS = [
    "Chen Peng", "Shangjin Tan", "Alexandra Rouillard", "Long Zhou", "Qiye Li",
    "Xin Wei", "Xueyan Xiang", "Qiong Chen", "Chentao Yang", "Liuyiqi Jiang",
    "Chengran Zhou", "Hailin Pan", "Wei Jiang", "Wei Dai", "Huan He",
    "Yiyang Fu", "Anders Anker Bjørk", "Kristian Kjellerup Kjeldsen",
    "Nicolaj Krog Larsen", "Inger Greve Alsos", "Tanya Uhnger Wünsche",
    "Anders Schomacker", "Per Lennart Ambus", "Yarrow Axford",
    "Basile de Fleurian", "Jens Fog Jensen", "Laura Larocca", "Romain Millan",
    "Jérémie Mouginot", "Peter Gravlund", "Astrid Strunk",
    "Jeppe Aagaard Kristensen", "Huanming Yang", "Jian Wang",
    "Anders Priemé", "Kurt H. Kjær", "Guojie Zhang", "Chao Jiang",
]

PROFILE_LINKS = {
    "pengchen2001@zju.edu.cn": ("Personal Page", "https://asa12138.github.io/"),
    "alexandra.rouillard@umu.se": ("Staff Profile", "https://www.umu.se/en/staff/alexandra-rouillard/"),
    "aprieme@bio.ku.dk": ("Staff Profile", "https://researchprofiles.ku.dk/en/persons/anders-priem%C3%A9/"),
    "kurtk@sund.ku.dk": ("Staff Profile", "https://researchprofiles.ku.dk/en/persons/kurt-h-kj%C3%A6r/"),
    "guojiezhang@zju.edu.cn": ("Lab Page", "http://www.zhanggjlab.org/"),
    "jiang_chao@zju.edu.cn": ("Lab Page", "http://lsi.zju.edu.cn/jianglab_exposome/list.htm"),
}

ICONS = {
    "map": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 21s-6.5-5.8-6.5-11a6.5 6.5 0 1 1 13 0c0 5.2-6.5 11-6.5 11Z"/><circle cx="12" cy="10" r="2.5"/></svg>',
    "virus": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="5"/><path d="M12 2v5M12 17v5M2 12h5M17 12h5M4.9 4.9l3.5 3.5M15.6 15.6l3.5 3.5M19.1 4.9l-3.5 3.5M8.4 15.6l-3.5 3.5"/></svg>',
    "leaf": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.5 19 2c1 2 2 4.2 2 8 0 5.5-4.8 10-10 10Z"/><path d="M2 21c0-3 1.8-5.4 5.1-6C9.5 14.5 12 13 13 12"/></svg>',
    "fungi": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 13a8 8 0 0 1 16 0Z"/><path d="M9.5 13v5a2.5 2.5 0 0 0 5 0v-5"/><circle cx="9.5" cy="9.5" r="0.8" fill="currentColor"/><circle cx="14.5" cy="10" r="0.8" fill="currentColor"/></svg>',
    "flask": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 3h6M10 3v5.4L4.7 17.8A2 2 0 0 0 6.4 21h11.2a2 2 0 0 0 1.7-3.2L14 8.4V3"/><path d="M7.5 15h9"/></svg>',
    "scissors": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4 8.1 15.9M14.5 14.5 20 20M8.1 8.1 12 12"/></svg>',
    "shield": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/><path d="M9 12l2 2 4-4"/></svg>',
    "petri": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><circle cx="9" cy="10" r="1.4"/><circle cx="14.5" cy="9.5" r="1.8"/><circle cx="12" cy="15" r="1.5"/></svg>',
    "database": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/></svg>',
    "puzzle": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19.4 12.9a2 2 0 1 1 0-3.8V6a1 1 0 0 0-1-1h-3.1a2 2 0 1 0-3.8 0H8a1 1 0 0 0-1 1v3.1a2 2 0 1 1 0 3.8V16a1 1 0 0 0 1 1h3.1a2 2 0 1 0 3.8 0H18a1 1 0 0 0 1-1Z"/></svg>',
    "braces": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 3H7a2 2 0 0 0-2 2v5a2 2 0 0 1-2 2 2 2 0 0 1 2 2v5c0 1.1.9 2 2 2h1"/><path d="M16 21h1a2 2 0 0 0 2-2v-5c0-1.1.9-2 2-2a2 2 0 0 1-2-2V5a2 2 0 0 0-2-2h-1"/></svg>',
    "search": '<svg width="15" height="15" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="8.5" cy="8.5" r="5.5"/><path d="m12.5 12.5 5 5"/></svg>',
}


def build(root):
    out = root / "data/catalogs"
    get = lambda n: json.loads((out / (n + ".json")).read_text())
    summary = get("site_summary")
    c, f = summary["counts"], summary["facts"]
    v, b, iso = f["viral"], f["bgcs"], f["isolates"]
    metric = lambda n: format(n, ",") if isinstance(n, int) else str(n)

    def kpi_strip(pairs):
        return (
            '<div class="kpi-strip">'
            + "".join(f'<div class="kpi-card"><strong>{metric(n)}</strong><span>{esc(s)}</span></div>' for n, s in pairs)
            + "</div>"
        )

    stats = {
        "samples": [
            (c["sites"], "Field sites"),
            (c["samples"], "Active-layer soils"),
            (f["transects"], "Geographic transects"),
            (c["sequencing_qc"], "Deep metagenomes"),
        ],
        "mags": [(c["mags"], "Total MAGs"), *[(n, k) for k, n in f["mag_quality"].items()]],
        "viral": [(c["viral"], "Viral genomes (MAVs)"), *[(n, k) for k, n in v["checkv_quality"].items()]],
        "fungi": [
            (c["fungi"], "Fungal records"),
            (f["fungal_species_rank"], "Species-rank records"),
            (c["fungi_families"], "Family-level bins"),
            ("8.5%", "Mean microbial share"),
        ],
        "plants": [
            (c["plants"], "Curated plant signals"),
            (c["plants_s5"], "Table S5 records"),
        ],
        "genes": [
            (str(f["genes_million_lower_bound"]) + "M+", "Non-redundant genes"),
            (c["genes_cycle"], "Element-cycle KOs"),
            (c["cazy_sites"], "CAZyme site profiles"),
            (c["cold_categories"], "Cold-adaptation classes"),
        ],
        "bgcs": [
            (b["total"], "BGCs (>10 kb)"),
            (c["bgcs"], "Source MAGs (67.8%)"),
            (b["gcfs"], "Gene cluster families"),
            (b["previews"], "Interactive antiSMASH reports"),
        ],
        "crisprs": [
            (f["array_MAGs"], "MAGs with CRISPR arrays"),
            (len({r["genome"] for r in get("cas_systems")}), "MAGs with Cas (12.4%)"),
            (c["cas_systems"], "Cas systems"),
            (c["crisprs"], "Cas protein records"),
        ],
        "args": [
            (c["args"], "ARG records"),
            (f["drug_classes"], "Named broad drug classes"),
        ],
        "isolates": [
            (c["isolates_asvs"], "Cultured 16S ASVs"),
            (iso["hq_genomes"], "Strict HQ genomes (of 63)"),
            (iso["species_reps"], "Dereplicated species (95% ANI)"),
            (c["isolates_bgcs"], "Isolate BGC regions"),
        ],
    }

    blurbs = {
        "index": "A comprehensive pan-Greenland multi-domain soil microbiome genome, gene, and living-isolate resource.",
        "samples": f"Field metadata, soil geochemistry, sequencing quality across {c['sites']} sites and {f['transects']} transects, {f['profiles_16S']} 16S profiles, and 8 synthetic spike-in DNA standards.",
        "mags": "5,307 prokaryotic metagenome-assembled genomes (MAGs) updated to GTDB R220 with assembly quality metrics, source sites, and reference ANI.",
        "viral": "3,130 metagenome-assembled viral genomes (MAVs) annotated with CheckV quality tiers, PhaTYP lifestyle predictions, host phyla, CRISPR arrays, and anti-CRISPR proteins.",
        "fungi": "366 fungal taxonomic records updated to NCBI Taxonomy (2025-09-07) paired with 119 family-level abundance and site-detection profiles.",
        "plants": "Putative plant DNA signals detected from metagenomic reads, uniting 32 curated taxonomic groups with all 122 Table S5 records and Arctic/Greenland verification flags.",
        "genes": "Over 468 million non-redundant genes with browsable catalogs of 139 element-cycling KOs, 63-site CAZyme profiles, cold-adaptation classes, and pathway matrices.",
        "bgcs": f"14,592 biosynthetic gene clusters (>10 kb) across 3,600 MAGs ({b['gcfs']:,} gene cluster families and {b['singletons']:,} singletons), including 6 interactive antiSMASH reports.",
        "crisprs": "1,407 CRISPR-Cas systems and 3,561 Cas protein records across Greenlandic MAGs with on-demand coding DNA FASTA retrieval.",
        "args": "1,705 antibiotic resistance genes annotated against CARD across 28 named broad drug classes, dominated by multi-drug efflux systems.",
        "isolates": f"Living Greenland soil isolate collection comprising {c['isolates_asvs']} cultured 16S ASVs, {c['isolates_genomes']} sequenced isolate genomes ({iso['hq_genomes']} strict HQ, {iso['species_reps']} species), {c['isolates_bgcs']} isolate BGCs, and {c['libraries']} RNA-seq libraries.",
        "download": "Access raw sequencing archives (ENA, CNGBdb, Zenodo), curated JSON/TSV catalogs, programmatic REST API endpoints, and open-source analysis packages.",
        "contact": "Meet the Greenland Soil Microbiome Project research team or contact us regarding data access and collaborations.",
        "404": "The requested page could not be found in the GreenBiome portal.",
    }

    map_card_html = (
        '<div class="map-card">'
        '<div class="map-toolbar">'
        '<label>Colour by <select id="layer">'
        + "".join(
            f'<option value="{k}">{v}</option>'
            for k, v in [
                ("Perzone", "Permafrost zone"),
                ("window", "Age window"),
                ("ph", "Soil pH"),
                ("oc", "Organic carbon"),
            ]
        )
        + '</select></label>'
        '<label>Site <select id="site-choice"><option value="">Choose a site</option></select></label>'
        '</div>'
        '<div id="map" aria-label="Greenland field sites, polar stereographic projection"></div>'
        '<div class="map-footer">'
        '<div id="legend"></div>'
        '<div id="site-detail" aria-live="polite">Click any sampling site on the map (or select one above) to inspect linked soil samples, MAGs, and cultured isolates.</div>'
        '</div></div>'
    )

    contacts_wb = load_workbook(
        root.parent / "summary/article/Greenland_author_affiliation.xlsx", read_only=True, data_only=True
    )
    core_emails = {
        "pengchen2001@zju.edu.cn",
        "tanshangjin@genomics.cn",
        "alexandra.rouillard@umu.se",
        "aprieme@bio.ku.dk",
        "kurtk@sund.ku.dk",
        "guojiezhang@zju.edu.cn",
        "jiang_chao@zju.edu.cn",
    }

    for pg in ["index", *NAMES, "404"]:
        prefix = "" if pg in ["index", "404"] else "../"
        short_title = NAMES.get(pg, "Greenland Soil Microbiome Resource" if pg == "index" else "Page Not Found")
        page_h1 = PAGE_TITLES.get(pg, short_title)
        links = lambda items: "".join(f'<a href="{prefix}subpages/{k}.html">{NAMES[k]}</a>' for k in items)

        nav_inner = (
            f'<div class="container nav-inner">'
            f'<a href="{prefix}index.html" class="brand">'
            f'<img src="{prefix}assets/img/logo-96.png" width="40" height="40" alt="">GreenBiome</a>'
            f'<button id="nav-toggle" type="button" aria-expanded="false" aria-controls="navlinks">Menu</button>'
            f'<nav id="navlinks">'
            f'<a href="{prefix}index.html">Home</a>'
            + links(["samples"])
            + '<details><summary>Data</summary><div class="dropdown-panel">'
            + links(list(NAMES)[1:9])
            + "</div></details>"
            + links(["isolates", "download", "contact"])
            + "</nav>"
            f'<button class="nav-search-btn" type="button" data-search aria-label="Search GreenBiome">'
            f'{ICONS["search"]}<span>Search</span><kbd>⌘K</kbd></button>'
            f"</div>"
        )

        main_html = ""

        if pg == "index":
            # 10 pure data-resource cards in a clean symmetrical 5x2 grid
            stat_cards = [
                ("samples", "tint-slate", ICONS["map"], f'{c["samples"]} / {c["sites"]}', "Samples & Sites", f'{f["transects"]} transects · 8 spike-in standards'),
                ("mags", "tint-blue", '<img src="assets/icons/bacteria.svg" alt="">', f'{c["mags"]:,}', "Prokaryotic MAGs", "GTDB R220 · 1,479 near-complete"),
                ("viral", "tint-coral", ICONS["virus"], f'{c["viral"]:,}', "Viral Genomes", f'{v["topology"]["DTR"]} DTR · {v["anti_crispr_mavs"]} anti-CRISPR'),
                ("fungi", "tint-moss", ICONS["fungi"], f'{c["fungi"]:,}', "Fungal Taxa", f'{f["fungal_species_rank"]} species · {c["fungi_families"]} families'),
                ("plants", "tint-moss", ICONS["leaf"], f'{c["plants"]} / {c["plants_s5"]}', "Plant DNA Signals", "32 curated · 122 Table S5 records"),
                ("genes", "tint-teal", '<img src="assets/icons/DNA.svg" alt="">', f'{f["genes_million_lower_bound"]}M+', "Non-redundant Genes", f'{c["genes_cycle"]} element KOs · {c["cazy_sites"]}-site CAZymes'),
                ("bgcs", "tint-purple", ICONS["flask"], f'{b["total"]:,}', "BGCs (>10 kb)", f'{b["gcfs"]:,} GCFs · {b["previews"]} antiSMASH previews'),
                ("crisprs", "tint-amber", ICONS["scissors"], f'{c["cas_systems"]:,}', "CRISPR-Cas Systems", f'{c["crisprs"]:,} Cas proteins · FASTA'),
                ("args", "tint-coral", ICONS["shield"], f'{c["args"]:,}', "Resistance Genes", f'{f["drug_classes"]} broad drug classes (CARD)'),
                ("isolates", "tint-teal", ICONS["petri"], f'{iso["hq_genomes"]} HQ / {c["isolates_asvs"]}', "Cultured Isolates", f'{iso["species_reps"]} species · {c["isolates_bgcs"]} BGCs · {c["libraries"]} RNA libs'),
            ]
            cards_html = "".join(
                f'<a href="subpages/{slug}.html" class="stat-card">'
                f'<div class="stat-card-icon {tint}">{icon}</div>'
                f'<h3>{num}</h3>'
                f'<p class="stat-card-label">{label}</p>'
                f'<p class="stat-card-sub">{sublabel}</p>'
                f'</a>'
                for slug, tint, icon, num, label, sublabel in stat_cards
            )

            main_html = (
                '<section id="home" class="hero">'
                '<div class="container hero-inner">'
                '<span class="hero-eyebrow">Greenland Soil Microbiome Resource</span>'
                '<h1>GreenBiome: Greenland Soil Microbiome Genome and Gene Catalog</h1>'
                f'<p class="hero-metrics">{c["sites"]} sampling sites · {c["samples"]} active-layer soil samples · {f["metagenome_Tbp"]} Tbp metagenomic data · {iso["hq_genomes"]} HQ cultured isolates</p>'
                '<div class="hero-actions">'
                f'<button type="button" class="hero-search-trigger" data-search>{ICONS["search"]}<span>Search MAGs, viruses, isolates, sites, BGCs, ARGs…</span><kbd>⌘K</kbd></button>'
                '<a href="#stats" class="btn btn-glass">Explore Resources</a>'
                '<a href="subpages/download.html" class="btn btn-glass">Download Data</a>'
                '</div></div></section>'

                '<section id="about" class="section">'
                '<div class="container">'
                '<h2 class="section-title">Project Overview</h2>'
                '<p class="section-subtitle">A pan-Greenland active-layer soil microbiome genome, gene, and living-isolate catalog spanning diverse geographic and environmental gradients.</p>'
                '<div class="grid-overview">'
                '<div class="overview-text">'
                '<img src="assets/img/logo-256.png" alt="Phylogenetic tree of Greenlandic MAGs" class="img-float">'
                '<p class="lead"><strong>This resource provides a comprehensive multi-domain microbiome and isolate catalog for Greenland soil ecosystems.</strong></p>'
                f'<p>We generated 16S rRNA gene amplicon profiles ({f["profiles_16S"]} samples, {f["reads_16S_million"]}M reads) and ultra-deep shotgun metagenomic sequencing ({f["metagenome_Tbp"]} Tbp across {c["sequencing_qc"]} metagenomes) from <strong>{c["samples"]} active-layer soil samples</strong> across <strong>{c["sites"]} Greenland sites</strong>. From these datasets, we constructed <strong>GreenBiome</strong>, comprising <strong>{c["mags"]:,} prokaryotic MAGs</strong> (updated to GTDB R220) and over <strong>{f["genes_million_lower_bound"]} million non-redundant genes</strong>, alongside <strong>{c["viral"]:,} viral genomes</strong>, <strong>{c["fungi"]} fungal taxa</strong>, and <strong>{c["plants"]} curated putative plant DNA signals</strong>.</p>'
                f'<p>The portal further catalogs <strong>{b["total"]:,} biosynthetic gene clusters (BGCs)</strong>, <strong>{c["cas_systems"]:,} CRISPR-Cas systems</strong> ({c["crisprs"]:,} Cas proteins with on-demand FASTA), <strong>{c["args"]:,} antibiotic resistance genes (ARGs)</strong>, and a living isolate biobank of <strong>{c["isolates_asvs"]} cultured 16S ASVs</strong>, <strong>{iso["hq_genomes"]} strict high-quality isolate genomes</strong> ({iso["species_reps"]} dereplicated species; {c["isolates_bgcs"]} isolate BGCs), and <strong>{c["libraries"]} isolate RNA-seq libraries</strong>.</p>'
                '<div style="margin-top:18px;display:flex;flex-wrap:wrap;gap:10px">'
                '<a href="subpages/samples.html" class="btn btn-primary">Browse Samples &amp; Sites</a>'
                '<a href="subpages/mags.html" class="btn btn-outline-primary">Browse 5,307 MAGs</a>'
                '<a href="subpages/isolates.html" class="btn btn-outline">Cultured Isolate Biobank</a>'
                '</div></div>'
                f'<div>{map_card_html}</div>'
                '</div></div></section>'

                '<section id="stats" class="section section-light">'
                '<div class="container">'
                '<h2 class="section-title">Key Data Resources</h2>'
                '<p class="section-subtitle">Explore all 10 curated Greenland soil microbiome and living-isolate catalogs.</p>'
                f'<div class="grid-5">{cards_html}</div>'
                '</div></section>'
            )
        else:
            header_html = (
                '<section class="page-header">'
                '<div class="container">'
                f'<p class="crumb"><a href="{prefix}index.html">Home</a> / {esc(short_title)}</p>'
                f'<h1>{esc(page_h1)}</h1>'
                f'<p class="intro">{esc(blurbs[pg])}</p>'
                + (kpi_strip(stats[pg]) if pg in stats else "")
                + '</div></section>'
            )

            body_sections = ""

            if pg == "samples":
                body_sections += (
                    '<div class="grid-overview" style="margin-bottom:28px">'
                    '<div>'
                    '<h2>Field Sampling, Metadata &amp; Standards</h2>'
                    '<div class="stats-highlight accent-teal">'
                    f'<p>GreenBiome encompasses <span class="highlight-number">{c["samples"]} active-layer soil samples</span> from <span class="highlight-number">{c["sites"]} field sites</span> across <span class="highlight-number">{f["transects"]} transects</span>, covering continuous, discontinuous, sporadic, and isolated permafrost zones.</p>'
                    '</div>'
                    f'<p>Browse sample physicochemical metadata (pH, organic carbon, total nitrogen, C/N, moisture, PSA, elevation, vegetation), sequencing QC across {c["sequencing_qc"]} metagenomes ({f["metagenome_Tbp"]} Tbp), 16S/qPCR primers, and the <strong>8 synthetic spike-in DNA standards</strong> used for internal calibration.</p>'
                    '<a href="download.html" class="btn btn-primary btn-sm">Download Sample Metadata &amp; Standards</a>'
                    '</div>'
                    f'<div>{map_card_html}</div>'
                    '</div>'
                )
            elif pg == "mags":
                body_sections += (
                    '<div class="grid-overview" style="margin-bottom:28px">'
                    '<div>'
                    '<h2>MAGs Catalog Overview (GTDB R220)</h2>'
                    '<div class="stats-highlight">'
                    f'<p>The catalog comprises <span class="highlight-number">{c["mags"]:,} prokaryotic MAGs</span> stratified into <span class="highlight-number">1,479 near-complete</span>, <span class="highlight-number">2,852 medium-quality</span>, and <span class="highlight-number">976 partial</span> genomes, representing <span class="highlight-number">17.6 ± 8.6%</span> of Greenlandic soil community reads.</p>'
                    f'<p style="margin-bottom:0">All genomes have been updated to <span class="highlight-number">GTDB R220</span> (reclassifying {f["dormibacterota_reclassified"]} former Dormibacterota MAGs into Chloroflexota while preserving rich Eremiobacterota representation), alongside source site, assembly contiguity, rRNA/tRNA counts, and reference ANI.</p>'
                    '</div>'
                    '<p>Click any phylum or quality bar below to filter the genome browser, or export filtered records as CSV/JSON.</p>'
                    '<div style="margin-top:14px"><a href="download.html" class="btn btn-success">Download MAGs Catalog</a></div>'
                    '</div>'
                    '<figure class="figure-card">'
                    '<img src="../assets/img/mag-tree.jpg" loading="lazy" alt="Phylogenetic tree of 5,307 Greenlandic MAGs">'
                    '<figcaption>Phylogenetic diversity of the 5,307 reconstructed Greenlandic prokaryotic MAGs.</figcaption>'
                    '</figure></div>'
                )
            elif pg == "viral":
                body_sections += (
                    '<div class="grid-overview" style="margin-bottom:28px">'
                    '<div>'
                    '<h2>Soil Virome Catalog Overview</h2>'
                    '<div class="stats-highlight accent-coral">'
                    f'<p>GreenBiome catalogs <span class="highlight-number">{c["viral"]:,} metagenome-assembled viral genomes (MAVs)</span> across CheckV quality tiers (<span class="highlight-number">{v["checkv_quality"]["Complete"]} Complete</span>, <span class="highlight-number">{v["checkv_quality"]["High-quality"]} High-quality</span>, <span class="highlight-number">{v["checkv_quality"]["Medium-quality"]:,} Medium-quality</span>), including <span class="highlight-number">{v["topology"]["DTR"]} DTR</span> and <span class="highlight-number">{v["topology"]["ITR"]} ITR</span> genomes.</p>'
                    f'<p style="margin-bottom:0">PhaTYP assigns <span class="highlight-number">{v["PhaTYP"]["virulent"]:,} virulent (68.4%)</span> and <span class="highlight-number">{v["PhaTYP"]["temperate"]} temperate (31.6%)</span> lifestyles. Annotations include CHERRY host phylum predictions ({v["host_named"]:,}/{c["viral"]:,}), exact MAG CRISPR spacer matches ({v["full_spacer_mavs"]} MAVs), {v["CRISPR"]["Yes"]} array-bearing MAVs, and {v["anti_crispr_mavs"]} MAVs carrying {v["anti_crispr_proteins"]} candidate anti-CRISPR proteins.</p>'
                    '</div>'
                    '<div style="margin-top:14px"><a href="download.html" class="btn btn-coral">Download Viral Catalog (Zenodo)</a></div>'
                    '</div>'
                    '<figure class="figure-card">'
                    '<img src="../data/2.ex_virus.png" loading="lazy" alt="Representative Greenlandic soil viral genome">'
                    '<figcaption>Representative complete Greenlandic soil viral genome architecture.</figcaption>'
                    '</figure></div>'
                )
            elif pg == "fungi":
                records = {r["family"]: r for r in get("fungi_families")}
                fam_cards = "".join(
                    f'<div class="card"><div class="card-body">'
                    f'<h3 style="color:var(--gb-moss)">{name}</h3>'
                    f'<p style="margin:0"><strong class="highlight-number">{float(records[name]["site_mean_percent"]):.1f}%</strong> mean site relative abundance · detected across <strong>{records[name]["sites_detected"]}</strong> sites</p>'
                    f'</div></div>'
                    for name in ["Scortechiniaceae", "Hyaloscyphaceae"]
                )
                body_sections += (
                    '<div class="stats-highlight accent-moss">'
                    f'<p>Fungi account for an average of <span class="highlight-number">8.5%</span> (2.7%–55.5%) of Greenlandic soil microbial communities. All <span class="highlight-number">{c["fungi"]} fungal taxonomic records</span> ({f["fungal_species_rank"]} resolved to species rank) have been updated to <strong>NCBI Taxonomy (2025-09-07)</strong>, paired with <span class="highlight-number">{c["fungi_families"]} family-level abundance profiles</span>.</p>'
                    '</div>'
                    f'<div class="grid-2" style="margin-bottom:24px">{fam_cards}</div>'
                )
            elif pg == "plants":
                body_sections += (
                    '<div class="stats-highlight accent-moss">'
                    f'<p>Metagenomic profiling detected <span class="highlight-number">{c["plants"]} curated putative plant DNA signals</span> (Family to Class level) alongside all <span class="highlight-number">{c["plants_s5"]} Table S5 records</span> annotated with Arctic and Greenland floristic flags.</p>'
                    '<p style="margin-bottom:0">Switch between the <strong>Curated signals (32)</strong> and <strong>Full Table S5 (122)</strong> tabs below; click any NCBI TaxID badge to open its NCBI Taxonomy record.</p>'
                    '</div>'
                )
            elif pg == "genes":
                body_sections += (
                    '<div class="stats-highlight accent-teal">'
                    f'<p>The Greenland Soil Microbiome Gene Catalog comprises <span class="highlight-number">over {f["genes_million_lower_bound"]} million non-redundant genes</span> annotated across KEGG Orthology (KO), COG, eggNOG, CAZy, biogeochemical element cycles, and cold-adaptation categories.</p>'
                    f'<p style="margin-bottom:0">Browse <span class="highlight-number">{c["genes_cycle"]} C/N/S/P/Fe element-cycle KOs</span>, <span class="highlight-number">{c["cazy_sites"]}-site CAZyme profiles</span>, <span class="highlight-number">{c["cold_categories"]} cold-adaptation functional categories</span>, and <span class="highlight-number">{c["functional_pathways"]}-sample functional pathway tables</span> below.</p>'
                    '</div>'
                )
            elif pg == "bgcs":
                body_sections += (
                    '<div class="grid-overview" style="margin-bottom:28px">'
                    '<div>'
                    '<h2>BGCs Catalog &amp; antiSMASH Previews</h2>'
                    '<div class="stats-highlight accent-teal">'
                    f'<p>antiSMASH identified <span class="highlight-number">{b["total"]:,} BGCs (&gt;10 kb)</span> across <span class="highlight-number">{c["bgcs"]:,} MAGs (67.8%)</span>, led by NRPS (3,701) and Terpenes (3,101). BiG-SCAPE grouped <span class="highlight-number">{b["clustered"]:,} clusters</span> into <span class="highlight-number">{b["gcfs"]:,} gene cluster families</span> plus <span class="highlight-number">{b["singletons"]:,} singletons</span>.</p>'
                    f'<p style="margin-bottom:0">Filter by <strong>has antismash preview = true</strong> to open the <span class="highlight-number">{b["previews"]} representative MAGs</span> with embedded interactive antiSMASH reports; clicking any other MAG displays its BGC class breakdown and download links.</p>'
                    '</div>'
                    '<div style="margin-top:16px;display:flex;flex-wrap:wrap;gap:10px">'
                    f'<a href="isolates.html?dataset=isolates_bgcs" class="btn btn-teal">Explore {c["isolates_bgcs"]} Isolate BGCs →</a>'
                    '<a href="download.html" class="btn btn-outline">Download BGC Data</a>'
                    '</div></div>'
                    '<figure class="figure-card">'
                    '<img src="../data/6.bgc.jpg" loading="lazy" alt="BGC class distribution across Greenlandic MAGs">'
                    '<figcaption>Distribution of biosynthetic gene cluster classes across Greenlandic MAGs.</figcaption>'
                    '</figure></div>'
                )
            elif pg == "crisprs":
                body_sections += (
                    '<div class="grid-overview" style="margin-bottom:28px">'
                    '<div>'
                    '<h2>CRISPR-Cas Catalog Overview</h2>'
                    '<div class="stats-highlight accent-warm">'
                    f'<p>We detected CRISPR arrays in <span class="highlight-number">{f["array_MAGs"]:,} MAGs</span> and recorded <span class="highlight-number">{c["cas_systems"]:,} Cas systems</span> across <span class="highlight-number">{len({r["genome"] for r in get("cas_systems")})} MAGs (12.4%)</span>, spanning <span class="highlight-number">{c["crisprs"]:,} Cas protein records</span>.</p>'
                    '<p style="margin-bottom:0">Coding DNA sequences are served on demand to keep browsing fast: click the <strong>FASTA</strong> button on any Cas protein row to inspect, copy, or download its sequence.</p>'
                    '</div></div>'
                    '<figure class="figure-card">'
                    '<img src="../assets/img/crispr-example.jpg" loading="lazy" alt="Representative CRISPR-Cas locus in Greenlandic MAGs">'
                    '<figcaption>Representative CRISPR-Cas locus architecture identified in Greenlandic MAGs.</figcaption>'
                    '</figure></div>'
                )
            elif pg == "args":
                body_sections += (
                    '<div class="stats-highlight accent-coral">'
                    f'<p>CARD annotation cataloged <span class="highlight-number">{c["args"]:,} antibiotic resistance genes (ARGs)</span> spanning <span class="highlight-number">{f["drug_classes"]} named broad drug classes</span> (plus 3 unassigned records), dominated by multi-drug efflux pump families (ABC, MFS, RND) and glycopeptide/peptide resistance genes.</p>'
                    '<p style="margin-bottom:0">Click any ARO, Protein, or DNA Accession link in the table to open its CARD ontology or NCBI sequence entry directly.</p>'
                    '</div>'
                )
            elif pg == "isolates":
                body_sections += (
                    '<div class="stats-highlight accent-teal">'
                    f'<p>The Greenland cultured isolate biobank comprises <span class="highlight-number">{c["isolates_asvs"]} culture-derived 16S ASVs</span> and <span class="highlight-number">{c["isolates_genomes"]} sequenced isolate genomes</span>, including <span class="highlight-number">{iso["hq_genomes"]} strict high-quality genomes</span> ({iso["axenic_hq"]} axenic + {iso["rescued_hq"]} rescued) dereplicated into <span class="highlight-number">{iso["species_reps"]} species clusters (95% ANI)</span>, of which <span class="highlight-number">{iso["novel_species"]}/{iso["species_reps"]} ({iso["novel_species_pct"]}%)</span> are novel at species level in GTDB R220.</p>'
                    f'<p style="margin-bottom:0">Use the tabs below to browse the 63 isolate genomes, 482 cultured 16S ASVs, <span class="highlight-number">{c["isolates_bgcs"]} isolate BGCs</span> ({iso["rep_bgcs"]} BGCs / {iso["rep_gcfs"]} GCFs across the 49 species representatives), and <span class="highlight-number">{c["libraries"]} isolate RNA-seq sequencing libraries</span> (10°C and 20°C cultures).</p>'
                    '</div>'
                )

            if pg in TABLES:
                body_sections += '<div id="charts"></div>'
                ids = TABLES[pg].split()
                tab_buttons = ""
                if len(ids) > 1:
                    tab_buttons = (
                        '<div class="dataset-tabs" role="group" aria-label="Choose dataset">'
                        + "".join(
                            f'<button type="button" class="dataset-tab" data-dataset="{k}">{esc(LABELS.get(k, k.replace("_", " ").capitalize()))}</button>'
                            for k in ids
                        )
                        + "</div>"
                    )
                select_html = (
                    '<label class="dataset-select-wrap">Dataset <select id="dataset">'
                    + "".join(
                        f'<option value="{k}">{esc(LABELS.get(k, k.replace("_", " ").capitalize()))}</option>'
                        for k in ids
                    )
                    + "</select></label>"
                )
                tables_html = "".join(
                    f'<div class="datatable" hidden data-table="{k}" data-facets="{FACETS.get(k, "")}"'
                    + (f' data-columns="{COLS[k]}"' if k in COLS else "")
                    + "></div>"
                    for k in ids
                )
                body_sections += (
                    '<section id="browser" class="browser-section">'
                    '<div class="card">'
                    '<div class="card-header">'
                    f'<div><h2>Browse Records</h2>{tab_buttons}</div>'
                    f'{select_html}'
                    '</div>'
                    f'{tables_html}'
                    '</div></section>'
                )

            elif pg == "download":
                dl_cards = [
                    ("Metagenomic Sequencing Data", f'~{f["metagenome_Tbp"]} Tbp', "tint-blue", ICONS["database"],
                     f'Raw shotgun metagenomic sequencing data from {c["samples"]} active-layer soil samples across {c["sites"]} Greenland sites.',
                     [("ENA", "https://www.ebi.ac.uk/ena/browser/view/PRJEB88872", "btn-primary"),
                      ("CNGBdb", "https://db.cngb.org/search/project/CNP0007079/", "btn-outline-primary")]),
                    ("Assembly Data", "~125 GB", "tint-moss", ICONS["puzzle"],
                     "Metagenomic contigs and scaffolds assembled from 260 deeply sequenced soil metagenomes.",
                     [("ENA", "https://www.ebi.ac.uk/ena/browser/view/PRJEB88872", "btn-success"),
                      ("CNGBdb", "https://db.cngb.org/search/project/CNP0007079/", "btn-outline")]),
                    ("16S rRNA Amplicon Data", f'{f["reads_16S_million"]}M reads', "tint-teal", ICONS["braces"],
                     f'{f["profiles_16S"]} 16S rRNA gene amplicon profiles characterizing pan-Greenland prokaryotic community composition.',
                     [("ENA", "https://www.ebi.ac.uk/ena/browser/view/PRJEB88872", "btn-teal"),
                      ("CNGBdb", "https://db.cngb.org/search/project/CNP0007079/", "btn-outline")]),
                    ("Prokaryotic MAGs (GTDB R220)", f'{c["mags"]:,} MAGs', "tint-amber", '<img src="../assets/icons/bacteria.svg" alt="">',
                     "1,479 near-complete, 2,852 medium-quality, and 976 partial MAGs with GTDB R220 taxonomy and reference ANI.",
                     [("Browse MAGs", "mags.html", "btn-warm"),
                      ("TSV", "../data/catalogs/mags.tsv", "btn-outline"),
                      ("CNGBdb", "https://db.cngb.org/search/project/CNP0007079/", "btn-outline")]),
                    ("Viral Genomes (MAVs)", f'{c["viral"]:,} genomes', "tint-coral", ICONS["virus"],
                     "Soil viral genomes with CheckV tiers, PhaTYP lifestyle predictions, host phyla, and anti-CRISPR annotations.",
                     [("Browse Viruses", "viral.html", "btn-coral"),
                      ("Zenodo", "https://doi.org/10.5281/zenodo.18449917", "btn-outline")]),
                    ("Non-redundant Gene Catalog", f'{f["genes_million_lower_bound"]}M+ genes', "tint-slate", '<img src="../assets/icons/DNA.svg" alt="">',
                     "Comprehensive gene repertoire annotated for KEGG, COG, eggNOG, CAZy, element cycles, and cold adaptation.",
                     [("Browse Functions", "genes.html", "btn-dark"),
                      ("CNGBdb", "https://db.cngb.org/search/project/CNP0007079/", "btn-outline")]),
                    ("Cultured Isolates & RNA-seq", f'{iso["hq_genomes"]} HQ · {c["isolates_asvs"]} ASVs', "tint-teal", ICONS["petri"],
                     f'{c["isolates_genomes"]} sequenced isolate genomes ({iso["species_reps"]} species), {c["isolates_bgcs"]} isolate BGCs, and {c["libraries"]} RNA-seq libraries.',
                     [("Browse Isolates", "isolates.html", "btn-teal"),
                      ("Genomes TSV", "../data/catalogs/isolates_genomes.tsv", "btn-outline")]),
                    ("Field Samples & Spike-in Standards", f'{c["samples"]} soils · {c["sites"]} sites', "tint-blue", ICONS["map"],
                     "Complete environmental metadata, sequencing QC, 16S/qPCR primers, and 8 synthetic spike-in DNA standards.",
                     [("Browse Samples", "samples.html", "btn-primary"),
                      ("Samples TSV", "../data/catalogs/samples.tsv", "btn-outline")]),
                ]

                dl_cards_html = "".join(
                    '<div class="download-card">'
                    '<div class="download-card-head">'
                    f'<div class="download-card-icon {tint}">{icon}</div>'
                    f'<div><h3>{title_c}</h3><span class="data-size">{size}</span></div>'
                    '</div>'
                    f'<p>{desc}</p>'
                    '<div class="download-card-actions">'
                    + "".join(
                        f'<a href="{href}" class="btn btn-sm {cls}"'
                        + (' target="_blank" rel="noopener"' if href.startswith("http") else (' download' if href.endswith(".tsv") else ""))
                        + f'>{lbl}</a>'
                        for lbl, href, cls in actions
                    )
                    + '</div></div>'
                    for title_c, size, tint, icon, desc, actions in dl_cards
                )

                extras = [
                    "provenance", "site_summary", "viral_summary", "bgcs_summary",
                    "plants", "genes_functional", "protocols_standards", "search_index",
                ]
                tools_items = [
                    ("pctax", "Microbial taxonomy analysis & visualization"),
                    ("MetaNet", "Multi-omics network construction & topology"),
                    ("ReporterScore", "Pathway & functional enrichment analysis"),
                    ("iCRISPR", "CRISPR-Cas system characterization"),
                    ("BGCkit", "Biosynthetic gene cluster curation & plotting"),
                ]

                body_sections += (
                    '<div class="alert alert-info">'
                    '<h4>Data Access Information</h4>'
                    '<p>Metagenome, 16S rRNA amplicon, assembly, and MAG datasets are deposited at '
                    '<a href="https://www.ebi.ac.uk/ena/browser/view/PRJEB88872" target="_blank" rel="noopener"><strong>ENA (PRJEB88872)</strong></a> '
                    'and <a href="https://db.cngb.org/search/project/CNP0007079/" target="_blank" rel="noopener"><strong>CNGBdb (CNP0007079)</strong></a>; '
                    'viral genomes at <a href="https://doi.org/10.5281/zenodo.18449917" target="_blank" rel="noopener"><strong>Zenodo (10.5281/zenodo.18449917)</strong></a>; '
                    'and original analysis code at <a href="https://doi.org/10.5281/zenodo.15354842" target="_blank" rel="noopener"><strong>Zenodo (10.5281/zenodo.15354842)</strong></a>. '
                    'Raw isolate genome and RNA-seq deposits have pending accession identifiers; all curated catalog tables are directly downloadable below.</p>'
                    '</div>'

                    f'<div class="grid-4" style="margin-bottom:32px">{dl_cards_html}</div>'

                    '<div class="card" style="margin-bottom:28px">'
                    '<div class="card-header"><h2>Analysis Tools &amp; Source Code</h2></div>'
                    '<div class="card-body"><div class="grid-2">'
                    '<div><h3>Analysis Code &amp; Reproducibility</h3>'
                    '<p class="text-muted">Complete scripts and analysis pipelines supporting the GreenBiome resource.</p>'
                    '<div style="display:flex;flex-wrap:wrap;gap:10px">'
                    '<a href="https://doi.org/10.5281/zenodo.15354842" target="_blank" rel="noopener" class="btn btn-primary">Zenodo Code Archive</a>'
                    '<a href="https://github.com/Asa12138" target="_blank" rel="noopener" class="btn btn-dark">GitHub Repositories</a>'
                    '</div></div>'
                    '<div><h3>Developed R Packages</h3><ul class="tool-list">'
                    + "".join(
                        f'<li><a href="https://github.com/Asa12138/{pkg}" target="_blank" rel="noopener"><strong>{pkg}</strong></a> — {desc}</li>'
                        for pkg, desc in tools_items
                    )
                    + '</ul></div></div></div></div>'

                    f'<div class="card" style="margin-bottom:28px">'
                    f'<div class="card-header"><h2>Curated Web Catalogs ({len(summary["datasets"])} JSON &amp; TSV Tables)</h2></div>'
                    '<div class="card-body"><div class="scroll"><table><thead><tr><th>Dataset</th><th>Records</th><th>Download</th></tr></thead><tbody>'
                    + "".join(
                        f'<tr><td>{esc(LABELS.get(k, k.replace("_", " ").capitalize()))}</td><td>{c[k]:,}</td>'
                        f'<td><a download href="../data/catalogs/{v}.json">JSON</a> · <a download href="../data/catalogs/{v}.tsv">TSV</a></td></tr>'
                        for k, v in summary["datasets"].items()
                    )
                    + '</tbody></table></div>'
                    '<details class="details-card"><summary>Summary JSON manifests &amp; Cas sequence chunks (44 files)</summary><div class="filelinks">'
                    + "".join(
                        f'<a download href="../data/catalogs/{k}.json">{k}.json</a>'
                        for k in extras
                        + [str(p.relative_to(out).with_suffix("")) for p in sorted((out / "cas_seqs").glob("*.json"))]
                    )
                    + '</div></details></div></div>'

                    '<div class="card" style="margin-bottom:28px">'
                    '<div class="card-header"><h2>Programmatic REST API Access</h2></div>'
                    '<div class="card-body">'
                    '<p class="text-muted">Query any catalog, search across domains, fetch linked site summaries, or retrieve individual Cas FASTA sequences programmatically:</p>'
                    '<pre>curl "https://greenbiome.netlify.app/api/catalog?dataset=mags&amp;pageSize=5"\n'
                    'curl "https://greenbiome.netlify.app/api/site?id=AAB-S01"\n'
                    'curl "https://greenbiome.netlify.app/api/sequence?cas_id=GBcas1&amp;format=fasta"\n\n'
                    '# R\n'
                    'jsonlite::fromJSON("https://greenbiome.netlify.app/api/catalog?dataset=sites")$rows\n\n'
                    '# Python\n'
                    'import requests\n'
                    'requests.get("https://greenbiome.netlify.app/api/catalog", params={"dataset": "sites"}).json()["rows"]</pre>'
                    '</div></div>'

                    '<div class="alert alert-warning">'
                    '<h5>Additional Information</h5>'
                    '<p>Any additional information required to reanalyze the data reported in this paper is available from the <a href="contact.html">lead contact</a> upon request.</p>'
                    '</div>'
                )

            elif pg == "contact":
                lead_cards = []
                for name, aff, email, *_ in contacts_wb.worksheets[0].values:
                    em = str(email).lower().strip()
                    if em in core_emails:
                        ext = PROFILE_LINKS.get(em)
                        ext_html = (
                            f'<a href="{ext[1]}" target="_blank" rel="noopener">{ext[0]} →</a>'
                            if ext else ""
                        )
                        lead_cards.append(
                            '<div class="contact-card">'
                            f'<h3>{esc(name)}</h3>'
                            f'<p class="affiliation">{esc(aff.split(";")[0])}</p>'
                            f'<div class="contact-links"><a href="mailto:{esc(email)}">{esc(email)}</a>{ext_html}</div>'
                            '</div>'
                        )

                team_items = "".join(f"<li>{esc(member)}</li>" for member in TEAM_MEMBERS)

                body_sections += (
                    '<h2 style="margin-bottom:6px">Research Team</h2>'
                    '<p class="text-muted" style="margin-bottom:20px">Core leads and corresponding investigators of the Greenland Soil Microbiome Project.</p>'
                    f'<div class="grid-2" style="margin-bottom:36px">{"".join(lead_cards)}</div>'

                    '<div class="card" style="margin-bottom:36px">'
                    '<div class="card-header"><h2>Full Project Team</h2></div>'
                    f'<div class="card-body"><ul class="team-list">{team_items}</ul></div>'
                    '</div>'

                    '<div class="card">'
                    '<div class="card-header"><h2>Contact Form</h2></div>'
                    '<div class="card-body">'
                    '<p class="text-muted">For inquiries about GreenBiome datasets, isolate access, or collaborations, send a message below or <a href="mailto:pengchen2001@zju.edu.cn">email the project directly</a>.</p>'
                    '<form class="contact-form" name="contact" method="post" data-netlify="true" netlify-honeypot="website">'
                    '<input type="hidden" name="form-name" value="contact">'
                    '<div hidden><label>Website <input name="website" tabindex="-1" autocomplete="off"></label></div>'
                    '<div class="form-row">'
                    '<div class="form-field"><label for="c-name">Name</label><input id="c-name" name="name" maxlength="120" required placeholder="Your name"></div>'
                    '<div class="form-field"><label for="c-email">Email</label><input id="c-email" type="email" name="email" maxlength="254" required placeholder="you@institution.edu"></div>'
                    '</div>'
                    '<div class="form-field"><label for="c-msg">Message</label><textarea id="c-msg" name="message" maxlength="5000" required placeholder="How can we help?"></textarea></div>'
                    '<div style="display:flex;flex-wrap:wrap;align-items:center;gap:14px">'
                    '<button type="submit" class="btn btn-primary">Send Message</button>'
                    '<output class="form-status" aria-live="polite"></output>'
                    '</div></form></div></div>'
                )

            elif pg == "404":
                body_sections += (
                    '<div class="card"><div class="card-body" style="text-align:center;padding:48px 24px">'
                    '<h2>404 — Page Not Found</h2>'
                    '<p class="text-muted">The link may be outdated or the catalog path has moved.</p>'
                    '<a href="/index.html" class="btn btn-primary">Return to GreenBiome Home</a>'
                    '</div></div>'
                )

            main_html = header_html + f'<section class="section-sm"><div class="container">{body_sections}</div></section>'

        meta = (
            f'<meta name="description" content="{esc(blurbs[pg], quote=True)}">'
            f'<meta property="og:title" content="{esc(short_title)} · GreenBiome">'
            f'<meta property="og:description" content="{esc(blurbs[pg], quote=True)}">'
        )
        if pg == "index":
            meta += (
                '<script type="application/ld+json">'
                + json.dumps(
                    {
                        "@context": "https://schema.org",
                        "@type": "DataCatalog",
                        "name": "GreenBiome",
                        "url": "https://greenbiome.netlify.app/",
                        "dataset": [
                            {
                                "@type": "Dataset",
                                "name": PAGE_TITLES[k],
                                "url": "https://greenbiome.netlify.app/subpages/" + k + ".html",
                            }
                            for k in TABLES
                        ],
                    }
                )
                + "</script>"
            )

        deps = ""
        if pg in TABLES:
            deps += f'<script defer src="{prefix}assets/vendor/echarts.min.js"></script>'
        if pg in ["samples", "index"]:
            deps += f'<link rel="stylesheet" href="{prefix}assets/vendor/leaflet/leaflet.css">' + "".join(
                f'<script defer src="{prefix}assets/vendor/{k}.js"></script>'
                for k in ["leaflet/leaflet", "proj4", "proj4leaflet"]
            )

        footer = (
            '<footer class="site-footer"><div class="container">'
            '<strong>GreenBiome · Greenland Soil Microbiome Resource</strong>'
            f'<p>Citation: Chen Peng, Shangjin Tan, Alexandra Rouillard et al. (2026). {TITLE}.</p>'
            '<small>© 2026 Greenland Soil Microbiome Project. All rights reserved.</small>'
            '</div></footer>'
        )

        if pg == "index":
            (root / "includes/footer.html").write_text(footer + "\n")
            (root / "includes/navbar.html").write_text(
                '<header class="site-header">'
                + nav_inner.replace('href="index.html"', 'href="/index.html"')
                .replace('href="subpages/', 'href="/subpages/')
                .replace('src="assets/', 'src="/assets/')
                + "</header>\n"
            )

        html = (
            '<!doctype html>\n'
            f'<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{esc(short_title)} · GreenBiome</title>{meta}'
            f'<link rel="icon" href="{prefix}favicon/favicon.svg">'
            f'<link rel="manifest" href="{prefix}favicon/site.webmanifest">'
            f'<link rel="stylesheet" href="{prefix}assets/css/main.css">{deps}'
            f'<script type="module" src="{prefix}assets/js/layout.js"></script></head>\n'
            f'<body data-page="{pg}"><a class="skip" href="#main">Skip to content</a>'
            f'<header class="site-header">{nav_inner}</header>'
            f'<main id="main">{main_html}</main>{footer}'
            '<dialog id="search"><button type="button">Close</button><h2>Search GreenBiome</h2>'
            '<input type="search" placeholder="Search genome ID, taxon, site, BGC, ARG, or gene…" aria-label="Search all catalogs">'
            '<ul></ul></dialog></body></html>\n'
        )

        if pg == "404":
            html = html.replace("<head>", '<head><base href="/">')

        target_path = root / (pg + ".html" if pg in ["index", "404"] else "subpages/" + pg + ".html")
        target_path.write_text(html)
