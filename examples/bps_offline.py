"""Decode synthetic BPS-shaped JSON without credentials or a network."""

from indodatakit.bps import observations

example = {
    "var": [{"val": 20, "label": "Demo"}],
    "turvar": [{"val": 0, "label": "Total"}],
    "vervar": [{"val": 32, "label": "Jawa Barat"}, {"val": 36, "label": "Banten"}],
    "tahun": [{"val": 125, "label": "2025"}],
    "turtahun": [{"val": 0, "label": "Tahunan"}],
    "datacontent": {"322001250": 50, "362001250": 0},
}
decoded = observations(example)
assert [row["value"] for row in decoded] == [50, 0]
for row in decoded:
    print(row["vervar"], row["tahun"], row["value"])
