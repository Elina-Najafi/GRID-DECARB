# Setup & Instructor Guide

This is the single starting document for the project.

Read it once, top to bottom, before doing anything else. It should take you about 60 minutes.

If you ever get lost, the rule of thumb is: when in doubt, run

```bash
python scripts/check_prerequisites.py
```

That script tells you exactly what is wrong with your environment.

---

# Part 1 — Get the project running on your machine

This is everything you need to go from "I just cloned the repo" to "I can open Phase 0 and start working." Follow the steps in order. Skipping ahead causes more lost time than slowing down.

## 1. What you need installed system-wide

You will need four things on your machine before you do anything else.

### 1.1 Python 3.11 or newer

Check what you have:

```bash
python --version
```

If it says `3.11.x` or higher, you are fine. If it is older — or if `python` is not recognized — install a current Python:

- [python.org/downloads](https://www.python.org/downloads/) (the safest choice for most people)
- [Miniconda](https://docs.conda.io/projects/miniconda/) (fine, but see the Anaconda warning in §1.5 below)

> **Why 3.11?** Several libraries used in this project (`marimo`, `great-tables`, modern `pyarrow`, modern `pandas`) drop support for Python 3.10. The version is not negotiable.

### 1.2 Git

Check:

```bash
git --version
```

If git is not installed, get it from [git-scm.com/downloads](https://git-scm.com/downloads). On Windows the installer will also give you "Git Bash," which is a much nicer shell than `cmd.exe` if you do not want to use PowerShell.

While you are there, set your name and email once (this stamps every commit):

```bash
git config --global user.name "Your Real Name"
git config --global user.email "your-real-email@example.com"
```

### 1.3 A GitHub account

If you do not have one, sign up at [github.com/signup](https://github.com/signup). Free tier is plenty. Use a professional-sounding username — this account will become part of your resume.

### 1.4 Quarto

Quarto is the publishing system used in Phase 6 and for the rendered solution site. Download the installer from [quarto.org/docs/get-started](https://quarto.org/docs/get-started/). On Windows it is a standard MSI installer; on macOS it is a `.pkg`.

After installing, **close and reopen your terminal**, then verify:

```bash
quarto --version
```

You should see a version string. You can defer Quarto until Phase 6 if you really need to, but the prerequisite-check script will keep failing until you install it, so most people just do it now.

### 1.5 A note for Windows + Anaconda users

If you already have Anaconda installed, your terminal probably opens with a prompt like:

```
(base) PS C:\Users\you>
```

That `(base)` means Anaconda's base environment is auto-activated and is overriding the system Python. **This will fight you during this project.** The project uses its own isolated environment (`.venv/`), but Anaconda will keep trying to provide `python` from its `base` env even when you want the project's.

The fix is to deactivate Anaconda's auto-activation **before** activating the project env:

```powershell
conda deactivate
```

You may need to run it twice to get rid of the `(base)` prefix entirely. If you want to disable Anaconda's auto-activation permanently:

```powershell
conda config --set auto_activate_base false
```

After that, new terminals open with no Anaconda env active, and the project's `.venv` will work normally.

### 1.6 A code editor

You can use any editor, but these two are strongly recommended because they have built-in Jupyter notebook support and Python language support:

- **VS Code** ([code.visualstudio.com](https://code.visualstudio.com/))
- **Cursor** ([cursor.com](https://www.cursor.com/))

Whichever you pick, install the Python and Jupyter extensions.

## 2. Get the code

### 2.1 Fork the repository

Go to the project page on GitHub, click **Fork** in the top right. This creates a copy under your GitHub account. Your fork is where *your* work will live. The original ("upstream") repo never sees your work directly.

### 2.2 Clone your fork

On your fork page, click the green **Code** button and copy the HTTPS URL. Then in a terminal:

```bash
git clone https://github.com/YOUR-USERNAME/grid-decarb-capstone.git
cd grid-decarb-capstone
```

From here on, every command in this guide assumes you are inside `grid-decarb-capstone/`.

## 3. Create the Python environment

We use `uv` because it is much faster than pip and handles `pyproject.toml` natively. If you prefer plain pip, skip to §3.3.

### 3.1 Install uv

```bash
pip install uv
```

If `pip` is not on your PATH, use `python -m pip install uv` instead.

### 3.2 Create the project environment

```bash
uv sync
```

This reads `pyproject.toml`, downloads every dependency, and creates an isolated `.venv/` folder inside the project directory. The first run takes a couple of minutes; subsequent runs are nearly instant.

### 3.3 (Alternative) Plain pip + venv

If `uv` will not work for you:

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1     # Windows PowerShell
# source .venv/bin/activate    # macOS / Linux
pip install --upgrade pip
pip install -e .               # installs from pyproject.toml
```

## 4. Activate the environment

This is the step that most people get wrong on day one. The environment is created in §3, but it does nothing until you activate it.

### Windows PowerShell

```powershell
.venv\Scripts\Activate.ps1
```

Your prompt should change to start with `(.venv)`. If you see `(base)` still, run `conda deactivate` once or twice first (see §1.5).

### macOS / Linux

```bash
source .venv/bin/activate
```

### Verify the right Python is active

```bash
python --version
```

It should say **3.11.x or newer**. Then:

```bash
where python    # Windows
which python    # macOS/Linux
```

The path that comes back must include `.venv` (e.g. `...\grid-decarb-capstone\.venv\Scripts\python.exe`). If it does not, the activation did not take, and you are still using your system Python. Repeat §1.5 and §4.

### If PowerShell refuses to run the activation script

You may see `running scripts is disabled on this system`. One-time fix, then close PowerShell and reopen:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

### The escape hatch: `uv run`

If activation keeps fighting you, `uv` can run any command inside the project env without activation:

```bash
uv run python scripts/check_prerequisites.py
```

This is functionally equivalent to "activate, run, deactivate" in one command. Useful if you are stuck on activation.

## 5. Set up your API keys

Two free API keys are needed for the project. Sign up before you do anything else with the code — registration is instant but the verification emails sometimes take a few minutes.

| Key | Used by | Sign up |
|-----|---------|---------|
| `EIA_API_KEY` | EIA-930 grid data | [eia.gov/opendata/register.php](https://www.eia.gov/opendata/register.php) |
| `EPA_CAMD_API_KEY` | EPA CEMS emissions data | [epa.gov/airmarkets/cam-api-portal](https://www.epa.gov/airmarkets/cam-api-portal) |

Once you have both keys:

```bash
# Copy the template
copy .env.example .env       # Windows
# cp .env.example .env       # macOS / Linux
```

Then open the new `.env` file and paste your keys. On Windows:

```powershell
notepad .env
```

Or use your editor:

```bash
code .env       # VS Code or Cursor
```

The file should look like this (with your actual keys, not the placeholders):

```
EIA_API_KEY=abcdef0123456789your_real_key_here
EPA_CAMD_API_KEY=ABCDEF-0123-4567-8901-your_real_key_here
```

**Never commit this file.** It is already in `.gitignore`, so git will not pick it up. If you somehow do commit a key, revoke it on the issuing site immediately — assume the key is now public.

## 6. Run the prerequisite check

This is the single most important command in this whole guide. It runs through every dependency, every tool, every key, every configuration the project needs, and prints `[OK]` or `[FAIL]` for each.

```bash
python scripts/check_prerequisites.py
```

When everything is green you will see:

```
============================================================
OK — all prerequisites green. You can start Phase 0.
```

If anything is `[FAIL]`, the script tells you exactly what is missing. Fix it and rerun. **Do not start Phase 0 until this is green.**

The common failures and their fixes:

| Failure | Fix |
|---------|-----|
| `Python 3.x.y (need >= 3.11)` | The `.venv` is not activated, or the venv was built against an older Python. See §4. |
| `duckdb / marimo / great_tables MISSING` | The `.venv` is not activated. See §4. |
| `quarto not on PATH` | Install Quarto (§1.4), close and reopen the terminal. |
| `git config user.name is not set` | Run the `git config --global` commands in §1.2. |
| `.env file not found` | You did not do §5. Copy `.env.example` to `.env`. |
| `EIA_API_KEY still has the placeholder value` | Open `.env` and paste your real key (§5). |
| `EIA API returned 403` | Your key is set but wrong — copy it again from the EIA email, watch for trailing spaces. |

## 7. Make your first commit and push

The repository has been cloned but **has not yet been pushed to your fork as a working copy.** Before you do any project work, make an initial commit so your fork has a starting point.

```bash
git status
```

You should see "On branch main / No commits yet" or similar, with everything as untracked.

Stage everything that should be tracked:

```bash
git add .
```

> **Sanity check** that you did not stage your real `.env` file (containing your keys):
>
> ```bash
> git status | findstr .env
> ```
>
> You should see `.env.example` (yes, commit this) but **not** `.env` (must not commit this). If you see plain `.env`, run `git rm --cached .env` immediately.

Then commit:

```bash
git commit -m "chore: initial capstone scaffold"
```

And push to your fork:

```bash
git push -u origin main
```

The `-u` flag sets the upstream so future `git push` and `git pull` commands work without arguments.

If you see `src refspec main does not match any`, it means you did not commit before pushing. Go back to `git commit`.

## 8. Open Phase 0

Everything is set up. Now start the project:

```bash
jupyter lab
```

This opens a browser tab with the project's file tree. Open `student/phase0_kickoff_and_scoping.ipynb` and follow the instructions inside.

From here, the project takes you. Each phase notebook tells you what to read next.

## 9. The daily-work pattern

Once you start Phase 0, fall into this rhythm:

```bash
# At the start of every work session
conda deactivate                   # if Anaconda took over (Windows only)
.venv\Scripts\Activate.ps1         # Windows
# source .venv/bin/activate        # macOS / Linux

# At the start of each new phase
git checkout main
git pull origin main
git checkout -b phase-1-discovery  # or phase-2-, phase-3-, etc.

# As you work, commit often
git add student/phase1_*.ipynb
git commit -m "feat(phase1): pulled EIA-930 sample for CISO"

# When the phase is done
git push origin phase-1-discovery
# then on github.com, open a Pull Request from your branch into main
# review your own diff, merge
git checkout main
git pull origin main
```

`docs/03_git_workflow.md` has the full git playbook including recovery moves for common mistakes.

## 10. Troubleshooting cheat sheet

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| `(base)` in prompt and `python --version` says 3.9 or 3.10 | Anaconda is shadowing | §1.5 |
| `python: command not found` after activating `.venv` | Activation did not take | §4, verify with `where python` |
| `ModuleNotFoundError: No module named 'duckdb'` (or marimo, great_tables) | Running outside the `.venv` | §4 |
| `running scripts is disabled on this system` | Windows PowerShell policy | §4 (Set-ExecutionPolicy) |
| `src refspec main does not match any` | No commits yet | §7 |
| `EIA API returned 403` | API key wrong or not yet activated | Check the email, retry; new keys take ~5 minutes |
| `OSError: ../styles/capstone.mplstyle not found` | Notebook launched from wrong dir | Always launch `jupyter lab` from the repo root |
| Quarto says `command not found` | PATH not refreshed after install | Close and reopen the terminal |
| Anything else | Run `python scripts/check_prerequisites.py` | The script will tell you |

---
