# Data sources
- World Bank: https://datacatalog.worldbank.org/search/dataset/0038236/hanoi-vietnam-general-transit-feed-specification-gtfs (CC BY 4.0; files updated 2020-06-12).
- toidi-data: https://github.com/mittohoa/toidi-data/releases/tag/data-20260927-2251 (Hanoi snapshot dated 2026-09-27; release attributes Transerco and OpenStreetMap contributors, ODbL for OSM; verify redistribution terms separately).
- Timbus: http://www.timbus.vn/fleets.aspx (save page locally as PDF; currentness and redistribution rights not verified).

Raw inputs: hanoi_gtfs_am.zip, hanoi_gtfs_md.zip, hanoi_gtfs_pm.zip, hanoi-transit.json.gz, manifest.json, timbus.pdf. Keep all raw files out of Git.

GTFS is historical; audit before merging. Prefix mismatch is a diagnostic specific to the World Bank feed, not a generic GTFS violation. Preserve provenance, date and route direction. Do not infer a zero fare when unknown. Proposed thresholds 50 m grouping, 300 m bus-metro walking, 500 m endpoint walking require validation. Straight-line distance is not proof of walking access.
