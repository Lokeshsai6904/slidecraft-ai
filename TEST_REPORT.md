# SlideCraft AI QA report

11 December 2026 · local Flask test client and headless Google Chrome · baseline commit `9906a34`.

The browser suite started its own local Flask server and used temporary storage and downloads. It exercised the working tree without changing the user's saved decks. All six Flask tests and the expanded browser scenario passed on the final run.

| Area | Checks performed and results |
|---|---|
| Dashboard and appearance | Dashboard and static assets loaded. At 1280 and 390 CSS pixels wide the form fit without horizontal page overflow. Chrome toggled dark mode and returned to light mode. The editor also fit the narrow viewport. |
| Input and demo generation | Blank topic triggered native validation. The API rejected whitespace-only topics, boolean or excessive counts and unknown themes. Demo decks contained exactly 1, 5 and 10 slides when requested. |
| AI integration | Flask returned a controlled error for a missing key. Simulated valid provider data passed. Invalid JSON, wrong slide count, invalid slide objects, missing response fields and timeout produced controlled errors. |
| Themes and editing | Switched among all four themes on an existing deck and checked the rendered theme. Edited title, body, bullets and notes. Added and deleted a slide, duplicated one, moved it later and checked both copies in the exported JSON. |
| Presentation | Entered and exited browser fullscreen. Arrow navigation advanced the slide and counter. After the fix the corresponding editor field changed too. |
| Storage and interchange | Saved, reloaded, reopened, renamed and deleted a library item. Downloaded JSON, rejected an invalid import and imported an exported deck. |
| HTML and PDF | Downloaded HTML, opened the file directly, disabled networking, reloaded and advanced slides. Verified the studio print action calls the viewer's print function with a test hook. Separately generated a real Chrome PDF from the exported deck and counted six page objects for six slides. Controls were hidden in print mode. |
| Security | Reviewed HTML rendering and editor insertion points. Checked that markup supplied as slide content was escaped by Flask and displayed literally in the offline player. The provider credential is read server-side and used in the outgoing authorization header. |

## Failures and fixes

Before the fix, navigating inside the preview showed slide 2 while the editor still displayed slide 1. Editing at that point could change the wrong slide. The viewer now emits a slide-change event and the editor updates its selection without reloading the iframe. The original failing browser assertion passes. The dashboard also supplies an inline favicon to avoid the missing favicon request seen on the first run.

## Git and upstream integrity

Reviewed the tracked working-tree diff, staged state and new application, test, configuration and attribution files. The tracked changes prepend studio instructions to the README and extend ignore rules. The entire original README is a byte-for-byte suffix. The MIT license, upstream skill, scripts, assets and plugin files match the checkout baseline. Both pack copies matched and all 34 index entries referenced existing preview and design files. Both original shell scripts passed syntax checks and the original deck component passed JavaScript syntax checking.

The tracked inventory contained no environment file or virtual environment. Ignore checks covered app/.env and .venv/bin/python. The new app/.env.example contains an empty key field. A tracked-content scan for common OpenAI, AWS and private-key signatures found no matches. Filename and pattern checks cannot identify every possible secret. Nothing was staged, committed or pushed during QA.

## Limits and unverified behavior

The process environment had no OpenAI key, so live authentication, model availability and generated content quality remain unverified. Screen checks used desktop Chrome with resized viewports. Physical mobile devices, other browsers, assistive technology, manual visual review of every theme and OS print-dialog interactions remain unverified. PDF checks cover pagination and control visibility, not the appearance of every rendered page. The upstream agent workflow, PowerPoint conversion and Vercel deployment were checked for source preservation only. No external deployment or exhaustive security assessment was performed.

## Reproduce

From the repository root, use the project virtual environment. The optional browser suite uses the already installed Playwright test tool and Google Chrome.

```sh
.venv/bin/python -m unittest discover -s app/tests -v
.venv/bin/python app/tests/browser_smoke.py
```
