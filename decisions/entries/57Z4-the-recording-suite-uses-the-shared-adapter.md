# 57Z4 — The recording suite uses the shared adapter, and each fact of it has one source

**Status:** absorbed into [`recording-files/conformance.md#the-test-adapter`](../../recording-files/conformance.md#the-test-adapter),
[`recording-files/conformance.md#the-stage-of-each-test`](../../recording-files/conformance.md#the-stage-of-each-test),
[`implementer-guide.md#the-suites-and-their-adapter-functions`](../../implementer-guide.md#the-suites-and-their-adapter-functions),
2026-12-23 (the commit group that adds this entry).
Accepted 2026-12-23 (user: approval of the changes of the code review of 2026-12). The items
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
5. `conftest.py` reads the stage of each test from the two tables of
   [conformance.md](../../recording-files/conformance.md#the-stage-of-each-test). It holds no copy of them.
6. The checks read the format version from `formats.toml`.
7. The page `INTERFACE.md` of the suite gives the interface of the adapter. It replaces the two notes
   `INTERFACE_NOTES_capture.md` and `INTERFACE_NOTES_folder.md`. Choice: the page does not repeat the points
   that a decision closed, or the test IDs of each name.
8. Choice: the lists of the reason codes and the warning codes stay in `checks_result.py`. SFF-887 gives them in
   sentences, not in a table, and a parser of sentences is not simple.

## Reason

- A program that implements a part of the format could not tell "not made yet" from "wrong". With the
  adapter of skellycam, 482 tests failed only because it does not have a function or an input.
- The stage tables were in two places, the format version in two modules, and the interface in three files.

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
