"""Reproducible data download for the Grid Decarbonization Capstone.

Pulls a small, configurable sample from each data source into data/raw/.
The Phase 2 build script promotes raw files to Parquet under data/processed/.

Usage:
    python scripts/download_data.py --year 2023 --ba CISO --state CA
    python scripts/download_data.py --year 2023 --year 2024 --ba CISO --state CA

Environment:
    EIA_API_KEY        Required for EIA endpoints (free from
                       https://www.eia.gov/opendata/register.php).
    EPA_CAMD_API_KEY   Required for EPA CAMPD bulk file endpoints (free from
                       https://www.epa.gov/airmarkets/cam-api-portal).

Both keys go in a `.env` file at the repo root (which is gitignored). See
`.env.example` for the template.

The script is intentionally verbose. Reading the source is part of the lesson.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from urllib.parse import urlencode

import requests
from tenacity import retry, stop_after_attempt, wait_exponential

# --- Load .env if present (optional but expected) ---
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)


# =====================================================================
# EIA-930 Hourly Grid Monitor
# =====================================================================

EIA_API_BASE = "https://api.eia.gov/v2"


def _eia_api_key() -> str:
    key = os.getenv("EIA_API_KEY")
    if not key:
        sys.exit(
            "EIA_API_KEY not set. Sign up at https://www.eia.gov/opendata/register.php "
            "and put the key in a .env file (see .env.example)."
        )
    return key


@retry(stop=stop_after_attempt(5), wait=wait_exponential(multiplier=1, min=2, max=30))
def _eia_get(path: str, params: dict) -> dict:
    """One paginated request against the EIA Open Data API."""
    params = dict(params)
    params["api_key"] = _eia_api_key()
    url = f"{EIA_API_BASE}/{path.lstrip('/')}"
    r = requests.get(url, params=params, timeout=60)
    r.raise_for_status()
    return r.json()


def download_eia930_ba_year(ba_code: str, year: int) -> Path:
    """Pull hourly demand and generation-by-fuel for one BA-year.

    The endpoint paginates 5000 rows per request; this function walks the offset.
    """
    out = RAW / "eia930" / f"{ba_code}_{year}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        print(f"[eia930] {out.name} exists — skipping")
        return out

    print(f"[eia930] pulling {ba_code} for {year}…")
    rows: list[dict] = []
    offset = 0
    page_size = 5000
    start = f"{year}-01-01T00"
    end = f"{year + 1}-01-01T00"
    while True:
        data = _eia_get(
            "electricity/rto/fuel-type-data/data/",
            {
                "frequency": "hourly",
                "data[0]": "value",
                "facets[respondent][]": ba_code,
                "start": start,
                "end": end,
                "offset": offset,
                "length": page_size,
            },
        )
        chunk = data.get("response", {}).get("data", [])
        if not chunk:
            break
        rows.extend(chunk)
        if len(chunk) < page_size:
            break
        offset += page_size
        print(f"  ... {len(rows):>7,} rows so far")

    if not rows:
        raise RuntimeError(f"No data returned for {ba_code} {year}")

    import csv
    keys = list(rows[0].keys())
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    print(f"[eia930] wrote {out} ({len(rows):,} rows)")
    return out


# =====================================================================
# EPA CAMPD — Continuous Emissions Monitoring System (CEMS)
#
# IMPORTANT — the CAMPD bulk file API uses a manifest pattern:
#   1. GET https://api.epa.gov/easey/camd-services/bulk-files?api_key=...
#      returns a JSON list of every available file with its s3 path,
#      file size, last-updated time, and metadata (dataType, dataSubType,
#      stateCode, year, quarter).
#   2. Filter that list to find the file you want.
#   3. Download it from https://api.epa.gov/easey/bulk-files/{s3Path}
#
# Hourly emissions are published as **quarterly** files per state, not annual.
# This function pulls all four quarterly files for a state-year and concatenates.
#
# Reference implementation:
#   https://github.com/USEPA/cam-api-examples/blob/main/Python/bulk_data_api_demo.py
# =====================================================================

CAMD_SERVICES_BASE = "https://api.epa.gov/easey/camd-services"
CAMD_BULK_BASE = "https://api.epa.gov/easey/bulk-files"


def _epa_api_key() -> str:
    key = os.getenv("EPA_CAMD_API_KEY")
    if not key:
        sys.exit(
            "EPA_CAMD_API_KEY not set. Sign up at https://www.epa.gov/airmarkets/cam-api-portal "
            "and put the key in a .env file (see .env.example)."
        )
    return key


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=30))
def _campd_manifest() -> list[dict]:
    """Return the full CAMPD bulk-file manifest. Cached on disk to be polite."""
    cache = RAW / "cems" / "_bulk_manifest.json"
    cache.parent.mkdir(parents=True, exist_ok=True)
    if cache.exists():
        import json
        return json.loads(cache.read_text(encoding="utf-8"))
    print("[cems] fetching bulk file manifest…")
    r = requests.get(
        f"{CAMD_SERVICES_BASE}/bulk-files",
        params={"api_key": _epa_api_key()},
        timeout=60,
    )
    r.raise_for_status()
    import json
    items = r.json()
    cache.write_text(json.dumps(items), encoding="utf-8")
    print(f"[cems] manifest has {len(items):,} files")
    return items


def _campd_filter(
    manifest: list[dict],
    data_type: str = "Emissions",
    data_sub_type: str = "Hourly",
    state_code: str | None = None,
    year: int | None = None,
    quarter: int | None = None,
) -> list[dict]:
    out = []
    for f in manifest:
        meta = f.get("metadata", {})
        if meta.get("dataType") != data_type:
            continue
        if meta.get("dataSubType") != data_sub_type:
            continue
        if state_code is not None and meta.get("stateCode") != state_code:
            continue
        if year is not None and str(meta.get("year")) != str(year):
            continue
        if quarter is not None and str(meta.get("quarter")) != str(quarter):
            continue
        out.append(f)
    return out


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=30))
def _campd_download_one(file_obj: dict) -> Path:
    url = f"{CAMD_BULK_BASE}/{file_obj['s3Path']}"
    fname = file_obj.get("filename") or Path(file_obj["s3Path"]).name
    out = RAW / "cems" / fname
    if out.exists():
        return out
    r = requests.get(url, params={"api_key": _epa_api_key()}, timeout=300, stream=True)
    r.raise_for_status()
    with out.open("wb") as f:
        for chunk in r.iter_content(chunk_size=1024 * 1024):
            f.write(chunk)
    return out


def download_cems_hourly_state_year(state: str, year: int) -> list[Path]:
    """Download all four quarterly CEMS hourly files for one state-year.

    Returns the list of downloaded file paths. The build_parquet_lake.py script
    concatenates them at the integration step.
    """
    manifest = _campd_manifest()
    files = _campd_filter(manifest, state_code=state.upper(), year=year)
    if not files:
        raise RuntimeError(
            f"No CEMS hourly files found in manifest for {state.upper()} {year}. "
            "The manifest may be stale; delete data/raw/cems/_bulk_manifest.json and rerun."
        )
    out = []
    for f in sorted(files, key=lambda x: x.get("metadata", {}).get("quarter", "")):
        size_mb = float(f.get("megaBytes", 0))
        print(f"[cems] downloading {f.get('filename', '?')} ({size_mb:.1f} MB)…")
        out.append(_campd_download_one(f))
    print(f"[cems] {state.upper()} {year}: {len(out)} files in data/raw/cems/")
    return out


def download_cems_facilities(year: int) -> Path:
    """Annual facility-level inventory (lat/lon, fuel, capacity)."""
    manifest = _campd_manifest()
    files = _campd_filter(manifest, data_type="Facility", data_sub_type=None, year=year)
    # The facility files have dataSubType=None or "Annual" depending on epoch
    if not files:
        files = [f for f in manifest if f.get("metadata", {}).get("dataType") == "Facility"
                 and str(f.get("metadata", {}).get("year")) == str(year)]
    if not files:
        raise RuntimeError(f"No CEMS facility file found in manifest for year {year}")
    return _campd_download_one(files[0])


# =====================================================================
# NOAA NCEI — local climatological data (LCD) for one station-year
# =====================================================================

def download_noaa_lcd_station(station_id: str, year: int) -> Path:
    """Hourly LCD data for one ASOS station for one year.

    Station IDs are 11-digit codes (e.g., 72295023174 for LAX).
    Lookup at https://www.ncei.noaa.gov/access/services/data/v1?dataset=local-climatological-data&stations=...
    """
    out = RAW / "noaa" / f"{station_id}_{year}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        print(f"[noaa] {out.name} exists — skipping")
        return out

    print(f"[noaa] pulling station {station_id} for {year}…")
    params = {
        "dataset": "local-climatological-data",
        "stations": station_id,
        "startDate": f"{year}-01-01",
        "endDate": f"{year}-12-31",
        "format": "csv",
        "units": "metric",
    }
    url = "https://www.ncei.noaa.gov/access/services/data/v1?" + urlencode(params)
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    if not r.text.strip() or "error" in r.text.lower()[:200]:
        raise RuntimeError(f"NOAA returned no data for {station_id} {year}: {r.text[:200]}")
    out.write_text(r.text, encoding="utf-8")
    print(f"[noaa] wrote {out} ({out.stat().st_size / 1e6:.1f} MB)")
    return out


# =====================================================================
# Driver
# =====================================================================

def main():
    p = argparse.ArgumentParser(description="Download a sample of capstone data.")
    p.add_argument("--year", type=int, action="append", required=True,
                   help="Year to fetch (can be passed multiple times)")
    p.add_argument("--ba", default="CISO",
                   help="Balancing Authority code for EIA-930 (e.g., CISO, PJM, MISO, ERCO)")
    p.add_argument("--state", default="CA",
                   help="Two-letter state abbreviation for CEMS")
    p.add_argument("--noaa-station", default=None,
                   help="ASOS station ID for NOAA weather (default: skip)")
    p.add_argument("--skip", action="append", default=[],
                   help="Source to skip: eia930, cems, cems-facilities, noaa")
    args = p.parse_args()

    for year in args.year:
        if "eia930" not in args.skip:
            try:
                download_eia930_ba_year(args.ba, year)
            except Exception as e:
                print(f"[eia930] FAILED: {e}")
        if "cems" not in args.skip:
            try:
                download_cems_hourly_state_year(args.state, year)
            except Exception as e:
                print(f"[cems] FAILED: {e}")
        if "cems-facilities" not in args.skip:
            try:
                download_cems_facilities(year)
            except Exception as e:
                print(f"[cems-facilities] FAILED: {e}")
        if args.noaa_station and "noaa" not in args.skip:
            try:
                download_noaa_lcd_station(args.noaa_station, year)
            except Exception as e:
                print(f"[noaa] FAILED: {e}")


if __name__ == "__main__":
    main()
