# Your Git/GitHub Workflow

Every senior analyst writes more git than code. The earlier you make this a habit, the earlier you start looking like one of them.

This document is a practical playbook. It assumes you have:
- A GitHub account
- Git installed locally
- The repository cloned (per the README's "Getting started" section)

If any of that is shaky, walk through GitHub's official tutorial first: <https://docs.github.com/en/get-started/quickstart/hello-world>.

---

## Why bother

A real-world analyst commits *every day*. Sometimes multiple times. Reasons:

1. **Reproducibility.** Six months from now, someone (probably you) will ask "what did I do here, and why?" The git log is the answer.
2. **Collaboration.** Even if you are working alone today, you may not be tomorrow.
3. **Recovery.** You will, eventually, delete the wrong cell. Git is your undo button.
4. **Portfolio.** When you apply for a job, your GitHub history is part of your resume. Recruiters check.
5. **Professional credibility.** A clean, well-documented commit history is one of the most undervalued signals in early-career hiring.

---

## The branching strategy for this project

Simple but disciplined: **one branch per phase**, merged into `main` via pull request.

```
main                                          (always working, always renderable)
 │
 ├── phase-0-kickoff          ─── merged ────►
 ├── phase-1-discovery        ─── merged ────►
 ├── phase-2-integration      ─── merged ────►
 ├── ...
```

This protects you from yourself. If Phase 3 goes sideways, `main` is still in a good state.

---

## The daily workflow

### Once at the start of each phase

```bash
# Make sure main is up to date with anything on GitHub
git checkout main
git pull origin main

# Create your branch for this phase
git checkout -b phase-0-kickoff
```

### As you work

```bash
# Anytime you complete a meaningful chunk:
git status                       # see what changed
git add student/phase0_kickoff_and_scoping.ipynb
git commit -m "feat(phase0): write scoping memo and pre-mortem"
```

### When you have run a notebook end-to-end

```bash
# Strip notebook outputs before committing (keeps the diff sane)
jupyter nbconvert --clear-output --inplace student/phase0_kickoff_and_scoping.ipynb

git add student/phase0_kickoff_and_scoping.ipynb
git commit -m "feat(phase0): complete kickoff notebook"
git push origin phase-0-kickoff
```

### When the phase is fully done

1. Push your branch: `git push origin phase-0-kickoff`
2. On GitHub, open a **Pull Request** from `phase-0-kickoff` into `main`
3. Read your own PR diff carefully. (Yes, your own. This is a habit. You will catch things.)
4. Merge it with a "Squash and merge" or "Merge commit," whichever you prefer
5. Locally: `git checkout main && git pull origin main && git branch -d phase-0-kickoff`

---

## Commit messages: a tiny grammar that pays off

Use the [Conventional Commits](https://www.conventionalcommits.org/) format:

```
<type>(<scope>): <short imperative summary>

[optional body]
```

Common `<type>` values:

| Type | When to use |
|------|-------------|
| `feat` | A new piece of analysis, plot, function, doc |
| `fix` | A correction to something that was wrong |
| `docs` | A documentation change only |
| `refactor` | A reorganization that doesn't change behavior |
| `chore` | Dependency bumps, config tweaks, gitignore changes |
| `wip` | "Work in progress" — fine for in-branch commits, not for merges to main |

Examples of good messages:

- `feat(phase1): add EIA-930 sample download script`
- `fix(phase2): handle CEMS time zone offset for plants in AZ (no DST)`
- `docs(data-sources): add CEMS quirks discovered while integrating`
- `refactor(scripts): split build_parquet_lake into download and transform`

Examples of *bad* messages (don't be this person):

- `update`
- `wip`
- `final version 3`
- `asdf`
- `fixing bug`

The rule of thumb: **if I could read only your commit messages and nothing else, would I have a sense of what you did?** That is the bar.

---

## Things you should *never* commit

1. **Raw data.** Datasets are big and they go stale. `.gitignore` already excludes `data/raw/` and `data/processed/`. Anyone reproducing your work should run your `scripts/download_data.py`.
2. **API keys, passwords, `.env` files.** If you accidentally commit a key, [revoke it on GitHub](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-authentication-to-github) and rotate immediately. There is no "git delete really for sure" — assume the leak is permanent.
3. **Large binary files (large PDFs, big PNGs, video).** Use [Git LFS](https://git-lfs.com/) if you really need them, or store on a cloud bucket and link.
4. **Notebook outputs with embedded data.** Common offender: a notebook output that includes a base64-encoded image weighing several MB. Either strip outputs before commit or use the `nbstripout` pre-commit hook.

---

## Setting up `nbstripout` (recommended)

```bash
pip install nbstripout
nbstripout --install
```

After this, every commit automatically strips outputs from `*.ipynb` files. You can still see outputs locally; they just don't pollute the diff or the repo size.

---

## When things go wrong

Real analysts mess up in git regularly. Some common rescue moves:

### "I committed to main instead of my branch"

```bash
git branch phase-0-kickoff             # create the branch at current HEAD
git reset --hard origin/main           # rewind local main to GitHub's main
git checkout phase-0-kickoff           # switch to your branch
git push origin phase-0-kickoff
```

### "I want to undo my last commit, but keep the changes"

```bash
git reset --soft HEAD~1
```

### "I want to undo my last commit AND throw away the changes"

```bash
git reset --hard HEAD~1
# WARNING: this is destructive. The changes are gone.
```

### "I committed something I shouldn't have"

If it was just code — `git reset` (above) and re-commit.
If it was an API key or password — assume the world has seen it and rotate the credential. Then [follow GitHub's guide for removing sensitive data](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).

### "I want to see what someone (or past me) did"

```bash
git log --oneline --graph --all        # nice compact history
git show <commit-sha>                  # see exactly what one commit did
git diff main..phase-2-integration     # see all differences between branches
```

---

## The GitHub Pages deployment

This repository includes a GitHub Action (`.github/workflows/render.yml`) that automatically renders the Quarto solution site to GitHub Pages whenever you push to `main`.

To enable it:

1. Go to your fork's **Settings** → **Pages**
2. Under "Build and deployment," set **Source** to "GitHub Actions"
3. Push a commit to `main`. The action will run.
4. After ~2-3 minutes, your site is live at `https://YOUR-USERNAME.github.io/grid-decarb-capstone/`

The deployed site is the rendered version of `solution_site/` — your reference solution as a polished web book. As you fill out the solution notebooks, the site updates automatically.

---

## A note on collaboration

Even if this is a solo project, treat your future self and your future code reviewer as collaborators. The discipline of writing clear commit messages and PR descriptions is what gets you taken seriously in a team setting. Practice it on this project.

---

## Further reading

- *Pro Git* (free book): <https://git-scm.com/book>
- GitHub Skills (interactive tutorials): <https://skills.github.com/>
- Conventional Commits: <https://www.conventionalcommits.org/>
- Tim Pope's classic note on commit message style: <https://tbaggery.com/2008/04/19/a-note-about-git-commit-messages.html>
