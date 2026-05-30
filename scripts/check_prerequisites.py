"""One-stop prerequisite check for the Grid Decarbonization Capstone.

Run from the repo root:
    python scripts/check_prerequisites.py

Reports the status of every dependency, tool, key, and configuration the
project relies on. Exits with code 0 if everything is green, code 1 if
anything is missing.

The script is intentionally chatty — students should read every line.
"""
from __future__ import annotations

import importlib
import importlib.metadata
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PASS = "[OK]"
FAIL = "[FAIL]"
WARN = "[WARN]"

failures: list[str] = []
warnings: list[str] = []


def report(status: str, msg: str) -> None:
    print(f"  {status} {msg}")
    if status == FAIL:
        failures.append(msg)
    elif status == WARN:
        warnings.append(msg)


def header(s: str) -> None:
    print(f"\n=== {s} ===")


# ---------------------------------------------------------------------
# 1. Python version
# ---------------------------------------------------------------------
header("1. Python")
py = sys.version_info
report(PASS if py >= (3, 11) else FAIL,
       f"Python {py.major}.{py.minor}.{py.micro} "
       f"(need >= 3.11)")

# ---------------------------------------------------------------------
# 2. Required libraries
# ---------------------------------------------------------------------
header("2. Required Python libraries")
required = [
    ("pandas",        "2.2"),
    ("numpy",         "1.26"),
    ("matplotlib",    "3.10"),
    ("seaborn",       "0.13"),
    ("plotly",        "6"),
    ("duckdb",        "1.0"),
    ("pyarrow",       "15"),
    ("geopandas",     "1.0"),
    ("folium",        "0.17"),
    ("scipy",         "1.13"),
    ("statsmodels",   "0.14"),
    ("sklearn",       "1.5"),         # package: scikit-learn
    ("requests",      "2.32"),
    ("dotenv",        "1.0"),         # package: python-dotenv
    ("tenacity",      "8.5"),
    ("jupyterlab",    "4.2"),
    ("ipykernel",     "6.29"),
    ("marimo",        "0.10"),
    ("great_tables",  "0.13"),
]
for mod, min_ver in required:
    try:
        m = importlib.import_module(mod)
        # Try to read version from the module or its metadata
        ver = getattr(m, "__version__", None)
        if ver is None:
            try:
                ver = importlib.metadata.version(mod.replace("_", "-"))
            except Exception:
                ver = "?"
        report(PASS, f"{mod:15s} {ver}")
    except ImportError as e:
        report(FAIL, f"{mod:15s} MISSING ({e})")

# ---------------------------------------------------------------------
# 3. Matplotlib style file
# ---------------------------------------------------------------------
header("3. Matplotlib style")
style_path = ROOT / "styles" / "capstone.mplstyle"
if style_path.exists():
    try:
        import matplotlib.pyplot as plt
        plt.style.use(style_path)
        report(PASS, f"loaded {style_path.name}")
    except Exception as e:
        report(FAIL, f"could not load {style_path.name}: {e}")
else:
    report(FAIL, f"{style_path} not found")

# ---------------------------------------------------------------------
# 4. Quarto (system binary)
# ---------------------------------------------------------------------
header("4. Quarto")
if shutil.which("quarto") is None:
    report(FAIL, "quarto not on PATH (install from https://quarto.org/docs/get-started/)")
else:
    try:
        out = subprocess.run(["quarto", "--version"], capture_output=True, text=True, check=True)
        report(PASS, f"quarto {out.stdout.strip()}")
    except Exception as e:
        report(FAIL, f"quarto found but errored: {e}")

# ---------------------------------------------------------------------
# 5. Git config
# ---------------------------------------------------------------------
header("5. Git")
if shutil.which("git") is None:
    report(FAIL, "git not on PATH")
else:
    out = subprocess.run(["git", "--version"], capture_output=True, text=True)
    report(PASS, out.stdout.strip())
    for k in ("user.name", "user.email"):
        v = subprocess.run(["git", "config", k], capture_output=True, text=True).stdout.strip()
        if v:
            report(PASS, f"git config {k} = {v}")
        else:
            report(WARN, f"git config {k} is not set "
                         f"(run `git config --global {k} \"...\"`)")

# ---------------------------------------------------------------------
# 6. API keys
# ---------------------------------------------------------------------
header("6. API keys (.env)")
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

env_file = ROOT / ".env"
if not env_file.exists():
    report(FAIL, ".env file not found at repo root "
                 "(copy .env.example to .env and fill in your keys)")

for key in ("EIA_API_KEY", "EPA_CAMD_API_KEY"):
    val = os.getenv(key) or ""
    if not val:
        report(FAIL, f"{key} not set")
    elif "PUT-YOUR" in val or "your-key" in val.lower():
        report(FAIL, f"{key} still has the placeholder value")
    elif len(val) < 8:
        report(WARN, f"{key} looks too short ({len(val)} chars) — is it the right key?")
    else:
        report(PASS, f"{key} present ({len(val)} chars)")

# ---------------------------------------------------------------------
# 7. Optional: smoke-test the EIA API key with one request
# ---------------------------------------------------------------------
header("7. EIA API key round-trip (optional)")
eia_key = os.getenv("EIA_API_KEY")
if eia_key and "PUT-YOUR" not in eia_key:
    try:
        import requests
        r = requests.get(
            "https://api.eia.gov/v2/electricity/rto/fuel-type-data/data/",
            params={
                "api_key": eia_key,
                "frequency": "hourly",
                "data[0]": "value",
                "facets[respondent][]": "CISO",
                "start": "2023-06-01T00",
                "end": "2023-06-01T03",
                "length": 5,
            },
            timeout=20,
        )
        if r.status_code == 200 and r.json().get("response", {}).get("data"):
            report(PASS, "EIA API returned data (3-hour sample)")
        else:
            report(FAIL, f"EIA API returned {r.status_code}: {r.text[:200]}")
    except Exception as e:
        report(WARN, f"could not reach EIA API: {e}")
else:
    report(WARN, "skipped (EIA_API_KEY not set)")

# ---------------------------------------------------------------------
# Final tally
# ---------------------------------------------------------------------
print("\n" + "=" * 60)
if failures:
    print(f"FAIL: {len(failures)} blocker(s):")
    for f in failures:
        print(f"  - {f}")
    if warnings:
        print(f"\nAlso {len(warnings)} warning(s).")
    sys.exit(1)

if warnings:
    print(f"OK with {len(warnings)} warning(s):")
    for w in warnings:
        print(f"  - {w}")
else:
    print("OK — all prerequisites green. You can start Phase 0.")
sys.exit(0)
