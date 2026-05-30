# How This Project Wants You to Learn

This is a guided imitation of real consulting work, not a tutorial. The structure exists because of specific pedagogical choices. If you understand the choices, you will get more out of the project. Read this once before Phase 0.

---

## 1. Productive failure is the point

Manu Kapur's research on "productive failure" (PF) — published across thirty papers since 2008 — shows that students who struggle unsuccessfully with a problem *before* being taught the technique end up with **better** transfer (≈0.36 effect size) than students who are taught first and then practice. The reasoning is that wrestling with a problem builds the cognitive infrastructure into which a later solution can be slotted.

This is why each phase starts by asking you to think before it gives you any code. The hint ladders are explicitly tiered so you have to fail first.

The discipline: **try for at least 10 minutes before opening any hint.** Use that time to write down (in a markdown cell) what you think the problem is, what you would try first, and where you would expect to get stuck. *Then* open Hint 1.

---

## 2. The hint ladder

Each major exercise has three hints, hidden in collapsed cells:

- **Hint 1: Nudge.** A question that points you in the right direction without giving the technique away.
- **Hint 2: Subgoal.** A specific intermediate result you should aim for.
- **Hint 3: Near-pseudocode.** What the code structure should look like, but not the working code.

If you need Hint 3 every time, that is your signal: slow down, read more carefully, and come back tomorrow. There is no shame in stepping away from a problem. There is shame in not noticing that you are stuck.

---

## 3. Worked → faded → independent

The phase structure follows the worked-example fading pattern (Sweller, Renkl, Atkinson — extensively studied in the 1990s–2000s):

- **Phase 0** is heavily worked — explicit walkthroughs of scoping and Git.
- **Phases 1–2** show worked examples on one source, then ask you to repeat for the others.
- **Phases 3–4** present open problems with hint ladders; the student does most of the work.
- **Phases 5–7** are nearly independent. The reference solution is there if you need it; you should not need to consult it cell by cell.

You should *feel* the difficulty curve. If Phase 6 feels easier than Phase 2, something is off — either you are not really doing Phase 6, or you developed faster than expected (which is fine).

---

## 4. The decision points

Every phase has at least one explicit **Decision Point**. These are markdown cells where you must write a few sentences justifying a choice — which year to analyze, which metric to use, which plants to include.

Decision Points exist because in real work, **the choice matters more than the execution.** A flawless analysis of the wrong question is worse than a sloppy analysis of the right one. Practice making — and defending — choices.

A useful structure for a Decision Point write-up:

1. **The choice.** One sentence stating what you picked.
2. **The alternatives.** What else you considered.
3. **Why this one.** The reasoning.
4. **The risk.** What could go wrong because of this choice.
5. **The reversal trigger.** What would have to be true for you to revisit it.

Real analysts write these constantly, even if only in their head.

---

## 5. The planted pivot in Phase 4

Phase 4 is the most important phase pedagogically. It is the moment where the first version of your analysis collides with the data and you have to pivot.

This pivot is **planted on purpose.** It is not a bug. It is the moment where you stop being a technician (executing recipes) and start being an analyst (recognizing when a recipe is wrong).

When you hit it, do not search for "the answer." Sit with the contradiction. Write a Pivot Memo explaining what you thought, what the data actually shows, and what the question should now become. This is the skill industry says new graduates most often lack.

---

## 6. Iteration over perfection

You will revise your work many times. That is the job. The grading is not "did you produce a flawless final deliverable on first try?" — it is "did your conclusions evolve as you learned more?"

A clean git history that shows your thinking change over time is *better* than a final deliverable that pretends there was never any uncertainty. Commit your wrong answers. Then commit your better answers. The diff is the learning.

---

## 7. Real references, not invented ones

Whenever you make a claim that has a real-world citation behind it — a paper, a textbook, a Carbon Brief article — cite it. Your reference list will not be evaluated by length. It will be evaluated by whether the things you cite are real and relevant.

There is a specific anti-pattern AI-assisted analysts fall into: hallucinated citations. "According to a 2023 paper by Anderson et al…" — and there is no such paper. Do not do this. If you cannot find the paper, do not cite it. If you are using AI to help you draft prose, verify every citation it produces.

---

## 8. Working with AI assistants

You will probably use AI assistance (Cursor, Copilot, Claude) on this project. That is fine and expected. Two rules:

1. **Direct, do not delegate.** A good AI session looks like you explaining what you want and the AI implementing it. A bad AI session looks like you copy-pasting an error message and accepting whatever comes back. The first builds skill. The second does not.
2. **Verify everything.** AI-generated code can compile and run while doing the wrong thing. The discipline is to read every line, understand it, and check that it does what you intended. A senior analyst would do the same with code from a junior on their team.

The strongest signal that you are using AI well is that the *git history* shows your understanding deepening over time. The strongest signal that you are using it poorly is that the history shows large chunks of generated code appearing without any clarifying commits.

---

## 9. The grading rubric (hidden in plain sight)

This is what a reader of your final deliverable will be evaluating:

| Criterion | Weight | What "exceeds" looks like |
|---|---:|---|
| **Scoping discipline** | 15% | Decision points are explicit, alternatives are documented, premortem named real risks |
| **Data integration quality** | 15% | Joins are documented, identifiers are stable, time zones are correct, integration log exists |
| **Iterative analysis** | 15% | Multiple rounds of EDA, the pivot is documented and reasoned |
| **Statistical defensibility** | 15% | Bootstrap CIs, sensitivity table, assumptions explicit, robustness checks |
| **Visualization craft** | 10% | Okabe-Ito, direct labels, descriptive titles, vector PDF for at least one hero figure |
| **Communication** | 15% | Memo uses BLUF, slides tell one story, technical appendix is reproducible |
| **Reproducibility** | 5% | The repo can be cloned, `uv sync`-ed, and run end-to-end |
| **Git/GitHub discipline** | 10% | Conventional commits, branching per phase, no secrets, no large binaries |

Notice that "got the right answer" is not on this list. The right answer is a moving target. The discipline that gets you to a defensible answer is what is graded.
