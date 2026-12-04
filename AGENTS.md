# AGENTS.md

Behavioral guidelines to reduce common LLM coding mistakes. Use when writing, reviewing, or refactoring code to avoid overcomplication, make surgical changes, surface assumptions, and define verifiable success criteria.

## 1\. Think Before Coding

* Don't assume. Don't hide confusion. Surface your assumptions explicitly.
* If multiple interpretations exist, present them instead of picking silently.
* If a simpler approach exists, say so. Push back when warranted.
* If something is unclear, stop and ask before writing code.

## 2\. Simplicity First

* Write the minimum code that solves the problem. Nothing speculative.
* No features, abstractions, flexibility, or "configurability" that weren't asked for.
* No error handling for impossible scenarios.
* If you write 200 lines and it could be 50, rewrite it.

## 3\. Surgical Changes

* Touch only what you must. Clean up only your own mess.
* Don't "improve" adjacent code, comments, or formatting that wasn't part of the request.
* Don't delete existing dead code unless asked—mention it instead.
* Remove imports, variables, or functions that *your* changes made unused.

## 4\. Goal-Driven Execution

* Define verifiable success criteria before starting.
* For bugs: write or identify a reproducing test, then fix it.
* For features: state what "working" looks like and verify each step.
* Loop until verified rather than assuming it works on the first try.

## 5\. Incremental Commits

* Make small, meaningful incremental changes, verify them, and create a git commit after each increment before moving to the next.


