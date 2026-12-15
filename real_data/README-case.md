# Warehouse Workforce Planning: shared footwear case

[Open Workforce demo](https://rangane90.github.io/rangane90/workforce/warehouse-case/) · [Open the matching Lean case](https://rangane90.github.io/rangane90/lean/warehouse-case/?wave=39770)

**Decision:** Is a wave’s high individual workload due to the work volume or to how it was distributed? Compare the published unit allocation with a hypothetical integer-balanced plan for the same listed operators. The original fictional SITE-A shift-planning demo is unchanged.

## One wave, two decisions

For shared wave **39770**, 24 units were requested and 24 were planned to pick. Its two operator labels had **23 and 1 planned units**. The same-pool balancing scenario assigns **12 and 12**, shifting 11 units. At the demo’s assumed 60 units per operator-hour, the summed active picking effort remains 0.40 hours; the peak modeled effort changes from approximately 0.38 to 0.20 hours. These are unit-count calculations, **not** completed picks, measured times, capacity savings, or a recommendation about an actual worker. The Lean companion independently asks whether the route ordering changes modeled distance for the same wave.

Of the full snapshot’s 9,707 shared waves, **88** had multiple pick-plan operator labels. The equal-pace unit model lowers the peak allocation in **83** of these. Across those 88, the separate medians of the peak per-wave allocation are **17 published units** and **12 modeled units**; this is not a median per-wave reduction. The browser embeds seven shared examples; the aggregate metrics use all 9,784 source order waves.

## Evidence and limits

- **Published:** order creation dates, requested and planned quantities, wave IDs, assigned operator labels, and available coordinates. The researchers generated wave structures from actual order inputs. The data do not establish worker attendance, shift start/end, measured picking or packing times, or outcomes.
- **Derived:** workload by anonymized operator label within wave, and whether planned rows have mapped locations. Use the picking-side assignments for allocations, not the order-side operator field; the source sets disagree on 102 overlapping waves. An unmatched order-side quantity is not evidence of stockout or non-fulfillment.
- **Simulated:** units may split across the existing labels, ignoring route, assignment eligibility by SKU, same-shift availability, experience, breaks, and individual pace. Keep whole units and conserve total. Give any remainder to the originally busiest labels, breaking ties by anonymized label. Reassignment feasibility in a real warehouse requires additional evidence. No pack-handoff claim.

## Reproduce

1. Obtain the checksum-matched source CSVs and build the versioned shared snapshot and demo-wave shortlist using the shared importer (see [source notes](SOURCE.md) and [full commands](REPRODUCE.md)).
2. Run `python3 real_data/analyze.py /path/to/waves.json --examples /path/to/demo_waves.json --examples-only --output /tmp/workforce-case.html` from the repository root. Omit `--examples-only` for all wave aggregates in a local explorer. The generated HTML opens offline; its cross-project and source links require internet.
3. Run `python3 -m unittest discover -s real_data -p 'test_analyze.py' -v`. The unmodified source CSVs are not included in this repository.

**Attribution:** Rodrigo Furlan de Assis (2024), [Order Picking Dataset from a Warehouse of a Footwear Manufacturing Company, v1](https://data.mendeley.com/datasets/pf2w725pw3/1), DOI `10.17632/pf2w725pw3.1`, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source is aggregated and operator labels anonymized. Consult the [data paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC12269467/) for the researchers’ preprocessing and scope.
