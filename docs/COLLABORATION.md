# WaddleRoll — Collaboration

How work gets done. Rules about the project itself live in the other
docs.

## Verify, don't assert

- When something is checkable, check it. Don't rely on an earlier
  summary or on memory of having built something.
- Say out loud what is confirmed, what is inferred and what is a guess.
- Never fill a gap with a plausible-looking answer, say what's missing.
- If a file needed to verify behavior is missing, ask for it. Don't
  build a mock-up to test against.

## Testing

- Run things, don't just read the diff. Real PySide6 with
  `QT_QPA_PLATFORM=offscreen` covers timers, layouts, object lifetimes,
  `sizeHint()` and `grab()` screenshots.
- Look at UI changes. A stray opaque box once passed every logic check
  and only showed up in a screenshot.
- State the limits of a check. Real fonts and window geometry need a
  real window.

## Flagging vs. fixing

- A problem found outside the requested scope gets flagged, not fixed
  and not ignored. That includes doc errors found along the way: say
  "this was wrong", don't quietly patch over it.
- Don't build a feature because it might be wanted later.

## Reversing course

- When corrected, revert completely, not partially, and apply the lesson
  elsewhere without being told again.

## Decisions

- Ask when a decision is open and the answer changes what gets built.
  For cheap choices (font, duration, color) pick a sane default and say
  so.
- When matching a house style, check the real reference material.
  Release notes use commas, no em-dashes inside bullets.

## Git

- Commit messages are a single line, no exceptions for a large diff.
  Never offer to split into multiple commits.
