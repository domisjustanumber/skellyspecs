# 57Z4 — The recording suite uses the shared adapter

**Status:** accepted, 2026-12-23 (user: approval of the changes of the code review of 2026-12). The items
marked "choice" are details that the implementing session chose.

## Decision

1. The suite of `recording-files/` uses `Adapter` of `tools/conformance_suite.py`. This entry replaces the
   last sentence of item 6 of [ADR-GWF3](GWF3-one-conformance-process-for-each-implementer.md). It replaces
   the rule of [ADR-K4Y1](../../recording-files/decisions/entries/K4Y1-test-adapter-seam-choices.md) that a
   missing name of the adapter fails a test. The two environment variables of K4Y1 stay.
2. A test is skipped when the adapter does not have a function, or when the function raises
   `NotImplementedError`. The runner then needs a row with `skip`.
3. Choice: this also applies to a method of `TakeWriter`. The class has the method, and the method raises
   `NotImplementedError`. A test does not examine which methods the class has.
4. Choice: a test with no configured adapter still fails with one line. A skip there would make a run
   with no adapter look good. This applies to the JavaScript adapter too.

## Reason

- A program that implements a part of the format could not tell "not made yet" from "wrong". With the
  adapter of skellycam, 482 tests failed only because it does not have a function or an input.

## Consequences

- A repository changes `fail` to `skip` in its rows for such tests, in the commit that moves its pin.

## Evidence

The suite ran before and after the change, on Windows with Python 3.13. The adapter was that of skellycam
at commit `90a623e26` (`TakeWriter` only). 805 tests ran each time.

| Run | pass | fail | skip |
|---|---|---|---|
| Before | 161 | 587 | 57 |
| After | 161 | 105 | 539 |

No test changed in another direction. 96 of the 105 failures are tests of the JavaScript adapter, which was not
configured.
