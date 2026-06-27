# Git Checkpoints — Phases 1 & 2

> Aligns with `docs/03_git_workflow.md`. Run from repo root.

---

## Start Phase 1

```powershell
git checkout main
git pull origin main
git checkout -b phase-1-discovery
```

---

## During Phase 1 (incremental commits)

| After | Commit message example |
|---|---|
| API sample works | `feat(phase1): profile EIA-930 API sample for CISO` |
| Full year downloaded | `feat(phase1): download CISO 2023-2024 EIA and CA CEMS` |
| Profiling done | `feat(phase1): add profile_phase1 reports` |
| Scope + docs | `docs(data-sources): Phase 1 gotchas from real pulls` |
| Manifest fix | `fix(phase1): unwrap EPA CAMPD manifest items key` |

**Never commit:** `.env`, `data/raw/**`, `data/processed/**`

Verify:

```powershell
git status
git check-ignore -v data/raw/eia930/CISO_2023.csv
```

---

## Close Phase 1

```powershell
jupyter nbconvert --clear-output --inplace student/phase1_discovery_and_acquisition.ipynb
git add student/phase1_discovery_and_acquisition.ipynb docs/02_data_sources.md
git commit -m "feat(phase1): complete discovery, scope revision, data dictionary"
git push -u origin phase-1-discovery
```

Open PR → review diff → squash merge → `git checkout main && git pull`

---

## Start Phase 2

```powershell
git checkout main
git pull origin main
git checkout -b phase-2-integration
```

---

## During Phase 2

| After | Commit message example |
|---|---|
| Parquet lake builds | `feat(phase2): build eia930 and cems parquet for CISO/CA` |
| Join script | `feat(phase2): add build_joined_hourly script` |
| Sanity check | `feat(phase2): timezone sanity check artifact` |
| Teaching docs | `docs(session-june-27): Phase 1-2 teaching materials` |
| Integration log | `docs(phase2): integration log for CISO CA 2023-24` |

---

## Close Phase 2

```powershell
jupyter nbconvert --clear-output --inplace student/phase2_integration_and_sql.ipynb
git add student/phase2_integration_and_sql.ipynb docs/Session\ June\ 27/ scripts/build_joined_hourly.py scripts/profile_phase1.py scripts/timezone_sanity_check.py
git commit -m "feat(phase2): complete integration, joined hourly, teaching pack"
git push -u origin phase-2-integration
```

PR → merge → pull main.

---

## Start Phase 3

```powershell
git checkout -b phase-3-eda
```

Student notebook loads `data/processed/joined_hourly.parquet` — confirm file exists locally (not in git).
