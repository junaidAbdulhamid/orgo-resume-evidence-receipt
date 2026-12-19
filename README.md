# Session Resume Evidence Receipt

An independent, offline prototype inspired by [Orgo](https://www.ycombinator.com/companies/orgo). Orgo already offers persistent cloud desktops and documents [disk persistence across restarts](https://www.orgo.ai/faq). This receipt is a suggested application-level acceptance check, not an Orgo integration, claim about a gap, or test of any product. No desktop, browser, or notes application is run. Everything in the sample is fictional.

## Quickstart

Requires Python 3.10+ with no dependencies.

```sh
python main.py demo.json
python -m unittest -v
```

Exit codes: 0 all sessions ready; 1 at least one held (expected for the demo); 2 invalid input or usage. The demo reports one ready and four held. A desktop boot can be successful while the wrong note opened, unsaved text was lost, or evidence was never collected.

## Schema and interpretation

Provide one UTF-8 JSON object with an `expected` object (nonblank `desktop_id`, nonblank `file_id`, and any string `unsaved_text`) and a nonempty `sessions` array. Each session has a unique nonblank `id`, a Boolean `booted`, and an `observed` object with some or all of the same three evidence fields. Missing or null fields mean not observed; an observed empty text string is not missing. A failed boot must use an empty observed object. Files and text are compared exactly, without whitespace normalization.

Evidence verdicts are MATCH, DIFFERENT, MISSING, NOT_CHECKED (no boot), and UNBOUND (a supplied child observation cannot count because its parent identity did not match). Text is checked only for the expected desktop and note. The receipt does not validate that recorded input is true or provide evidence of data durability. It intentionally does not echo draft contents.
