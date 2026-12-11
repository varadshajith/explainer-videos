# How to write a part (the script, not the code)

The pictures are already good. Scripts were weak because Part 1 packed 7
ideas into 94 seconds: one line of problem, one line of fix, move on. A
viewer learns the *name* of each idea but not *why* it works or what it costs.

## Rules

1. **One main idea per part.** A part is 3 to 4 minutes (about 40 to 55
   lines). If you need a second idea, it is the next part.
2. **Walk the depth ladder** for that idea (below). Skip no rung.
3. **Every line causes the next.** "So...", "But...", "Which means...".
   If you can swap two lines and nothing breaks, one of them is filler.
4. **Real numbers, worked out on screen.** Not "a lot of traffic" but
   "2,000 users, one message every 4 seconds = 500 requests a second".
   The numbers must add up across the whole part.
5. **Basics fast, hard parts slow.** Anything a beginner already knows gets
   10 to 20 seconds total. The new idea gets the time.
6. **Plain words.** Short sentences. A new term is used only after the
   viewer has seen the thing it names. Max 32 words per line.
7. **Say numbers as words** in the spoken part; put symbols after `||`:
   `It answers two hundred, okay. || It answers "200 OK".`

## The depth ladder (one idea)

| rung | what the viewer gets | typical lines |
|---|---|---|
| 1. Hook | a concrete pain, with numbers | 2-3 |
| 2. Obvious fix | what most people try first | 2-4 |
| 3. Why it fails | show it breaking, with the meters | 3-5 |
| 4. The real fix | the idea, shown not named | 3-5 |
| 5. How it works inside | the mechanism: steps, messages, timers | 8-12 |
| 6. Pause and guess | "Before I show you: what breaks if...?" then 1 s of silence | 1-2 |
| 7. Edge cases | 2-3 "but what if..." each with its answer | 8-12 |
| 8. The cost | what you pay: money, delay, complexity, a new failure | 3-5 |
| 9. When NOT to use it | one honest line | 1-2 |
| 10. Recap + cliffhanger | 3 short points, then the next part's problem | 3-4 |

Rung 5 and 7 are where depth lives. That is where Part 1 had nothing.

### Example: load balancer, rung 5 and 7

- "How does it know server three died? Every two seconds it asks each server:
  are you okay? || GET /health every 2 s"
- "Three missed answers in a row, and it stops sending work there. Six seconds,
  and nobody notices."
- "But what if one request is slow, a big upload that takes ten seconds?"
- "Round robin doesn't care. It keeps handing server two new work, and the line
  behind the upload grows."
- "So the smarter rule: send each request to the server with the fewest open
  connections. That's called least connections."
- "And what if the load balancer itself dies? Now it's the single point of
  failure. So you run two, and they share one address."

## Issue format (one issue = one part)

Title: `ep01 part02: <short title>`

Body (template in .github/ISSUE_TEMPLATE/part.md):
- **Idea**: the one idea, one sentence.
- **Stage**: the boxes on screen at the start of the part, and where they sit.
- **lines.txt**: in a code block, exactly as it must be committed.
- **On screen**: a numbered list, one entry per line: what moves.
- **Numbers**: the values the meters must show, so they stay consistent.

## Self-check before posting the issue

- [ ] One idea. Name it in 5 words.
- [ ] All 10 rungs present. Rung 5 has at least 8 lines.
- [ ] Read only the first words of each line: does it read as a chain?
- [ ] Every number appears on screen and adds up.
- [ ] No term used before the viewer saw what it means.
- [ ] `python -m kit.check` passes on lines.txt (word limits, symbols).
