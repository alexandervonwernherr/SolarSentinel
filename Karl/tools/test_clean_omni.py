"""Self-check for clean_omni.py: plant 1 duplicate, 3 missing minutes, 1 impossible density.

Run from the repo root:  uv run python Karl/tools/test_clean_omni.py   (needs _data/2022/)
"""
import shutil
import tempfile
from pathlib import Path

import clean_omni as c

tmp = Path(tempfile.mkdtemp())
(tmp / "2022").mkdir()
shutil.copy("_data/2022/omni2_2022.dat", tmp / "2022")
lines = Path("_data/2022/omni_min2022.asc").read_text().splitlines()[:100]
lines.insert(5, lines[5])                                   # duplicate
del lines[50:53]                                            # 3 missing minutes
p = lines[10].split(); p[25] = "500.00"; lines[10] = " ".join(p)  # density 500 /cm³
(tmp / "2022" / "omni_min2022.asc").write_text("\n".join(lines) + "\n")

c.DATA, c.OUT = tmp, tmp / "out"
r = c.clean_year(2022)
assert "| duplicate timestamps removed | 1 |" in r
assert "| missing minutes added as NaN rows | 3 |" in r
assert "| **clean rows** | **100** |" in r
assert [l for l in r.splitlines() if l.startswith("| `density`")][0].split("|")[3].strip() == "1"
shutil.rmtree(tmp)
print("OK")
