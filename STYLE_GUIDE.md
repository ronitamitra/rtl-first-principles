# Style Guide

The depth targets senior-to-staff work and interviews, but the writing must also be clear to an
engineer with foundation knowledge: digital logic, flops, clocks and basic Verilog. What they need is the **causal chain** from a physical fact to a design rule,
the cost of that rule spelled out, and a worked example that makes it click. Few words, full clarity.

## Rule 1: consequence before definition

Bad:
> Setup time is the minimum time data must be stable before the clock edge.

Good:
> A flop samples during a small window around the clock edge. If data moves
> inside that window, the output can hang between 0 and 1 for an unbounded
> time. STA's only job for a synchronous path is to keep data out of that
> window. For an asynchronous path it **cannot**, because there is no fixed
> phase relationship. That one fact is why CDC exists as a discipline.

Introduce the term only after the reader has seen why it matters.

## Rule 1b: engineering voice, plain words

- **Explain every term on first use** in one plain sentence, then use it freely.
  Example: "MTBF (mean time between failures): how long, on average, before a synchronizer lets a
  bad value through."
- **Spell out every acronym** on first use in each chapter, even common ones (STA, CTS, DVFS).
- **One new term per sentence.** "The ICG's latch samples EN during the low phase to avoid glitches
  on GCLK under OCV" stacks four; split it.
- **Prefer the plain verb** when it is just as exact: "the flop can't settle", not "resolution
  fails to complete".
- **Keep the exact ASIC verbs** where they carry meaning (STA *closes* a path, CTS *balances* a
  tree). Precision is not jargon; unexplained shorthand is.
- **Test:** an engineer with foundation knowledge can follow each section without searching
  for a term.

## Rule 1c: write like an engineer, not like a generator

Text should read like a design review written by someone who has debugged the silicon.

- **Complete sentences.** "Two blocks a cycle apart: handshake deadlock" is a slide fragment.
  Write what happens: "The two blocks see the request one cycle apart, and the handshake deadlocks."
- **Specific over generic.** Name the block, the clock and the number: "a 32.768 kHz always-on
  clock", not "various low-power domains".
- **No stock phrases:** delve, crucial, robust, seamless, leverage, landscape, unlock, game-changer,
  "plays a key role", "it's worth noting", "in today's world", "in conclusion", "bottom line".
- **No formula contrasts** such as "It's not just X, it's Y" or "X isn't a bug, it's a feature".
- **Don't force lists of three.** Use as many items as the facts give you.
- **Few em dashes.** Prefer a period or a comma.
- **Bold only labels**, not words in the middle of a sentence for emphasis.
- **No emojis** in chapter text.
- **No closing line that repeats the section.** The key takeaways do that once, at the end.
- **Label judgment as judgment.** When a statement is practice or opinion rather than physics,
  say so: "In practice, most teams use three flops above 1 GHz." Facts stay unqualified.
- **Vary sentence length**, and read the paragraph aloud. If it sounds like a brochure, rewrite it.

## Rule 2: every design choice gets a T/P/A line

Each choice (2 flops vs 3, gray code vs handshake, FIFO depth, ...) ends with:

```
> **Timing:** ...  **Power:** ...  **Area:** ...
```

If one of the three doesn't apply, write "n/a" and say why. Don't drop it.

## Rule 3: show the failure

Every mechanism should come with the failure it prevents. Best is a testbench
in `cdc/tb/` that breaks without it. Failing that, a timing diagram in the
chapter (an SVG figure, Rule 4b).

## Rule 3a: name the common mistake

Every structure ends with the mistake engineers most often make with it, in one line:

> **Common mistake:** synchronizing a binary counter bit by bit. Two bits can land on different
> destination cycles, so the reader sees a value the counter never held.

This is what interviewers probe and what CDC reviews catch.

## Rule 3b: worked numbers

Every quantitative rule gets one worked example with real frequencies and delays. Show each
arithmetic step. Where a script or testbench can compute the result, the number comes from it.

Example: 200 and 300 MHz from one PLL have periods of 5.0 and 3.33 ns. Both patterns repeat every
10 ns, and the tightest launch-to-capture gap inside that window is 5.0 − 3.33 = 1.67 ns.

## Rule 3c: length and density

- **Target:** 1,200–2,000 prose words per chapter (about 6–10 min). Code blocks and tables don't
  count. Split a chapter that passes about 2,200 words.
- **Paragraphs:** 4 lines at most.
- **Comparing 3 or more items:** use a table or a bullet list, not a paragraph.

## Rule 4: no citations in the chapter body

- Keep the body free of citation brackets. Source keys (for example `[Ginosar11]`) live in
  `references/<topic>.md` and are attached to the article versions later.
- Mark anything you haven't checked against a primary source with `(unverified)` until you have.

## Rule 4b: figures

- Waveforms and schematics: colour SVGs generated by a script in `tools/` and saved in
  the chapter's `figures/` folder (`cdc/NN-topic/figures/`). They always have a white background, an arrowhead on every rising clock edge,
  solid coloured guide lines at the edges that matter, and the setup/hold window shaded.
- Block diagrams: also SVGs from the same script, with one colour per clock domain and red dashed links with ✕ for
  crossings. Don't use Mermaid: many Markdown viewers show it as raw code.

## Rule 5: chapter shape and voice

Use the industry engineering-documentation voice: direct, no meta sentences ("This chapter
builds…", "Here we will see…"), and exact ASIC verbs (STA *closes*, CTS *balances*, flops
*sample*, domains *cross*). Examples come from real SoCs, not toy gadgets.

Copy `templates/chapter_template.md`:

1. **Opening paragraph:** the industry fact and the rule.
2. **Sections:** each one states the rule → shows the figure → gives the consequence.
3. **Project hook (structure chapters only):** what an engineer does with the concept (RTL
   structure, constraint or check). Include it only when the chapter introduces something the
   reader applies on a project. A concept chapter that explains a fact (for example chapter 2,
   metastability) ends at the key takeaways; don't add a checklist just to fill the slot.
4. **Key takeaways:** 5–6 bullets, nothing else after them.

Interview Q&A goes in a separate sub-article, `cdc/NN-topic/interview.md`, with this shape:

- **Mental anchor:** 3–5 bullets that open the file. Each starts with the question as an
  interviewer would ask it, in bold, followed by a one-line answer.
- **Q&A:** each answer 2–3 sentences.
- **Staff-level follow-ups:** at least 2, each on signoff, constraints, silicon debug or a
  timing/power/area trade-off.
- **No new facts:** every answer is supported by the chapter.

Code goes in `cdc/rtl/`, `cdc/tb/` or `tools/`, linked from the chapter.

## Definition of done (one-stop goal)

A chapter is done only when all of these hold. The test: an engineer preparing for an interview, or
applying the concept on a project, needs no other paper or video.

| # | Check | How to verify |
|---|---|---|
| 1 | **Self-contained**: every concept is explained in this chapter or a linked earlier chapter | Read only this chapter and its prerequisites; no external source is needed |
| 2 | **Rule → figure → consequence** in every section | Every figure is preceded by the rule it shows |
| 3 | **Holds under deeper questioning**: no claim breaks when probed one level deeper | Each "why" has its one-sentence reason in the text, not just an assertion |
| 4 | **Project hook** (structure chapters only): a decision procedure, RTL structure, constraint or check the reader can apply | Present as a table, code block or checklist; a concept chapter has none and passes |
| 5 | **Runnable artifact** where the topic has one (RTL + a testbench that fails without the fix, or a script) | `make` or `python3` runs it from a clean clone |
| 6 | **Figures render everywhere**: SVG from `tools/`, no Mermaid | Check in VS Code preview and on GitHub |
| 7 | **Key takeaways**: 5–6 bullets that match the text | Every bullet maps to a section |
| 8 | **Interview sub-article**: follows the shape in Rule 5 | `cdc/NN-topic/interview.md` exists with anchor, Q&A and 2+ staff-level follow-ups (a parked draft may sit in the repo but doesn't count as done) |
| 9 | **Length and density** (Rule 3c) | 1,200–2,000 prose words, no paragraph over 4 lines |
| 10 | **Worked numbers** (Rule 3b) | Every quantitative rule has a step-by-step example |
| 11 | **Plain words** (Rule 1b) | Every term and acronym is explained on first use; no sentence introduces more than one new term |
| 12 | **Reads as human-written** (Rule 1c) | No stock phrases or fragments; read aloud, it sounds like a design review |
| 13 | **Nothing unverified** | `grep -c "(unverified)"` on the chapter returns 0 |
