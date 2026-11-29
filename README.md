# GreenBiome

Greenland field metadata, multi-domain genomic catalogs, and living cultured isolates for the GreenBiome soil microbiome resource. Open the site through an HTTP server.

## Run locally

Use Node 20+ from the repository root.

```sh
node scripts/dev_server.mjs
```

Open http://127.0.0.1:8000/. Append a port number to choose another port. Add `--static` to exercise the static-only site. A plain HTTP file server can also serve the committed files. The interactive map uses NASA GIBS for its imagery.

## Regenerate the snapshot

The ETL expects the original Greenland2 project alongside this checkout, with its analysis, data and manuscript directories. Python requires openpyxl and Pillow.

```sh
python3 scripts/build_data.py
node scripts/verify_site.mjs
```

The build joins records by source identifiers, checks cardinalities, writes UTF-8 JSON and TSV files, regenerates the public HTML and optimizes the display images. See `scripts/pages.py` for page definitions. The input hashes are in `data/catalogs/provenance.json`. Record counts, catalog filenames and manuscript headline metrics are in `data/catalogs/site_summary.json`. The raw sequencing total uses raw bases. Gene repertoire size, 16S read yield and the array-bearing MAG count are manuscript-level summaries.

The verification command starts and stops its own local servers. To include desktop and mobile browser interactions, set `PLAYWRIGHT_MODULE` to an installed Playwright Chromium module entry and `BROWSER_EXECUTABLE` to an installed Chromium browser executable.

## Query and export

`/api/health` lists dataset keys. `/api/catalog` accepts a dataset, query, exact JSON filters, sort field, direction and one-based page. Request comma-separated facet fields with `facets`. CSV exports include all matching records. JSON pages have a maximum of 500 records. The static client uses the same query implementation.

`/api/site?id=AAB-S01` returns a site and its linked soil, MAG and isolate records. `/api/search?q=Arthrobacter` finds matching catalog entries. Cas protein metadata links to its source system via the system number. `/api/sequence?cas_id=GBcas1&format=fasta` retrieves one coding sequence.

## Deployment

Netlify serves the repository root and bundles the six ESM Functions in `netlify/functions/`. The curated inputs to those functions are already in the repository. On Netlify, enable Forms detection so deploy-time form processing registers the contact form. The contact endpoint validates the request, then the browser submits the validated fields to Netlify Forms. Local and static copies offer direct email.
