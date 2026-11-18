# Style Guide

The reader is a senior ASIC RTL engineer. They already know what a flop is.
What they need is the **causal chain** from a physical fact to a design rule,
with the cost of that rule spelled out.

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

## Rule 2: every design choice gets a T/P/A line

Each choice (2 flops vs 3, gray code vs handshake, FIFO depth, ...) ends with:

```
> **Timing:** ...  **Power:** ...  **Area:** ...
```

If one of the three doesn't apply, write "n/a" and say why. Don't drop it.

## Rule 3: show the failure

Every mechanism should come with the failure it prevents. Best is a waveform
or testbench in `cdc/tb/` that breaks without it. Failing that, a timing
diagram (WaveDrom JSON or ASCII) in the chapter.

## Rule 4: cite sources by key

- Facts, formulas, and named techniques get a key: `[Ginosar11]`.
- Keys are defined once in `references/<topic>.md`.
- Mark anything you haven't checked against the primary source with
  `(unverified)` until you have.

## Rule 5: chapter shape

Copy `templates/chapter_template.md`. Fixed sections, so revision is fast:

1. **Why you care**: the failure, in 3–5 lines
2. **Mechanism**: the physics and logic, built up step by step
3. **Design consequence**: the rule it forces on RTL
4. **T/P/A trade-offs**
5. **How tools see it**: STA / CDC-checker / lint view
6. **Code**: links into `rtl/` and `tb/`
7. **Interview angles**: questions plus the one-line answer an expert gives
8. **References**

## Rule 6: blog-ready

Each chapter should read on its own with only its listed prerequisites.
Keep repo-relative links in section 6, so a blog conversion only needs to
rewrite that section.
