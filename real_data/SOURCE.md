# Shared warehouse evidence
Both companion studies use the same release and shared wave model. They remain separate from the original fictional shift and pick-to-pack demos.

**Source:** Rodrigo Furlan de Assis (2024), [Order Picking Dataset from a Warehouse of a Footwear Manufacturing Company, v1](https://data.mendeley.com/datasets/pf2w725pw3/1), DOI 10.17632/pf2w725pw3.1, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Data paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC12269467/). The authors generated picking waves from real order inputs and describe anonymization and randomization. Reproducers may use the four files from the original release or the [credited public redistribution](https://github.com/irisli0926/warehouse-lab-portfolio/tree/b55d48eab71b46dc41729e4fa942311a06b1d039/data/raw). The import accepts only copies matching the original release's SHA-256 digests.

## Import and constraints

- The reconciliation groups requested units and planned-to-pick units by **wave + product reference** before comparing quantities. It does not conflate planned quantity with completion. The size codes differ across files and are deliberately not harmonized for this comparison. Repeated source rows are kept because there is no unique event identifier with which to call them duplicates. Zero quantities are accepted; negative quantities fail validation.
- Operator allocations come from the picking-wave file, not the customer-order file. The two files' operator sets differ on 102 overlapping waves. Anonymized labels are generated deterministically for the analysis; they are not employment records or a roster. The two directional controls are not employee rankings.
- Routes use only mapped locations, with coverage disclosed. Unmapped locations are kept in planned workload totals. Order creation is not a recorded release or start time; there is no measured pick duration, packing handoff, shift roster, or savings evidence.
- This analysis adds standardized wave records, de-identifies operators in outputs, and compares modeled alternatives. Original raw files and source customer/operator identifiers are not bundled with these repos or demos.

| Reconciled source fact | Value |
|---|---:|
| Customer order rows | 122,370 |
| Planned picking rows | 215,192 |
| Shared waves | 9,707 |
| Orders-only waves | 77 |
| Mapped picking rows | 191,583 / 215,192 (89.0%) |
| Unmatched requested units at wave + product grain | 13,003 |
