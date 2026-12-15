# Reproduce the connected warehouse cases

From the repository root, with Python 3.12:

```sh
python3 real_data/build_shared.py --download --raw .warehouse-source --out .warehouse-build/waves.json
python3 -m unittest discover -s real_data -v
python3 real_data/analyze.py .warehouse-build/waves.json --examples real_data/demo_waves.json --examples-only --output .warehouse-build/workforce.html
```

The optional download retrieves four files from the pinned CC BY 4.0 mirror in [SOURCE.md](SOURCE.md). Put originals in `.warehouse-source` and omit `--download` for offline use. The importer refuses modified or wrong-version bytes. Do not commit the working directories or raw data. Open the generated HTML directly. Remove `--examples-only` for a larger local explorer; the public version deliberately focuses on seven waves, while summary KPIs use all waves.

For the [Lean repository](https://github.com/rangane90/lean-six-sigma-pick-to-pack), pass the exact same `waves.json` and shortlist to its renderer:

```sh
python3 real_data/analyze.py /path/to/waves.json /path/to/lean.html --ids /path/to/demo_waves.json
```

Compare the resulting HTML to the committed `real_data/index.html`. The two project demos use the same seven wave IDs and link to each other on the selected wave.
