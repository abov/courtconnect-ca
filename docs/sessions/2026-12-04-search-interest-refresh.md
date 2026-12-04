# Search interest refresh 2026-12-04: done (local run)
- The cloud run hit HTTP 429 earlier today; a local Chrome run read all 4 pages (CA + NV, sets A and B), period 2025-12-04 to 2026-12-04. 150 seed rows, 96 index values changed; Medford OR and Salt Lake City UT dropped as before.
- `read_network_requests` did not capture the `comparedgeo` calls; the values were read by re-fetching the page's own `comparedgeo` URLs (from `performance` resource entries) inside the page, keyed by each request's term, so the order check is direct.
- Top gaps (busiest sports): Palm Springs table tennis 3.1, Sacramento badminton 2.5, SF Bay padel 2.4, Las Vegas padel 2.3, LA padel 2.2. A place to look first, not proof of a gap.
