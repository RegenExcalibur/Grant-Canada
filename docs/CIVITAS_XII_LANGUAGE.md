# CIVITAS XII | Choose a language or written variant
REX-CIVITAS-Ω-001 · RegenExcalibur · Justice Gray Maciocha (1JGM)

## Prototype behaviour
The picker uses language names in their own scripts. It offers Canadian English and French, Latin American Spanish, Simplified Chinese, Traditional Chinese, Punjabi (Gurmukhi), and Modern Standard Arabic. The five additions are AI-assisted, unreviewed preview packs, not official translations or claims of dialect precision. Arabic sets right-to-left direction on web and right-aligns search input. Native reading order, font scaling and OS screen readers still require device review. Language choice is explicit and session-only; no ancestry, ethnicity, device locale, account or identity is inferred. New locales require complete interface and source-label coverage before admission; unofficial preview wording never changes numerical criteria, source URLs or source language.

Search uses the chosen labels plus the original source labels and publisher. It preserves writing-system marks for non-Latin text and keeps search private. Official sites remain the authority. If an official linked source is in English, non-English views label it accordingly; French uses the pinned French link where available.

## Google Translate bridge
The picker links separately to [Google Translate](https://translate.google.com/). Opening it is a deliberate action and sends no search terms, funding data, locale parameters, source URL or personal data from this app. Visitors may choose to enter an official URL themselves. [Google's website translation guidance](https://support.google.com/translate/answer/2534559?co=GENIE.Platform%3DDesktop&hl=en) notes feature availability varies; no embedded widget, proxy or automatic whole-site translation is installed. The in-app interface itself changes immediately without internet.

The optional maintainer tool uses the documented [Cloud Translation v3 endpoint](https://docs.cloud.google.com/translate/docs/reference/rest/v3/projects/translateText). Run this zero-network preflight on the repository root:

```sh
node scripts/google-translation-draft.cjs plan es-419 grant-civitas-lab
```

It calculates input size from the project's static English copy and link labels. It never accepts user text or official source page content and has no credentials in the client. Operators must verify project billing and the chosen model, authorize one request with a character ceiling, and use ADC from an approved Google Cloud project. An approved operator can execute `CIVITAS_GOOGLE_TRANSLATION_APPROVED=yes node scripts/google-translation-draft.cjs request LOCALE PROJECT OUTPUT MAX_INPUT_CHARACTERS`. Output is a private **REVIEW_REQUIRED** file outside the shipped packs. There is no automatic publishing or retry. Character ceilings bound input, not the whole Google Cloud bill. The reviewed provider model explicitly supports the regional `es-419` code on [Translation LLM](https://docs.cloud.google.com/translate/docs/languages); it has separate [pricing](https://cloud.google.com/products/translate/pricing) from NMT. The Cloud path was not invoked, no credentials were supplied, and nothing was billed.

## Validation and next acceptance
Run `npm test` and `npm run export:web` from mobile/, followed by `CHROMIUM=/path/to/chromium node browser-smoke.cjs`. The provider tests use an injected mock, and browser smoke intercepts the Google navigation without calling the live service. Require fluent and community review before releasing any new pack, with an explicit fallback and transcript for corrections. Work with the relevant language communities before adding First Nations, Inuit or Métis language content; do not substitute an automated guess for local direction. If Google output is later published, apply [Google attribution requirements](https://docs.cloud.google.com/translate/attribution) and retain the original meaning and source access. Store, agency and source-review holds continue.
