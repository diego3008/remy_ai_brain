---
project: remy_ai
covers: [src/helpers/phone.py]
commit: 1f5f7d8
taken: 2026-11-30
---

# phone

`normalize_phone(raw, country_code="52") -> str | None` turns a typed phone number into E.164, or returns `None` when it does not look complete.

| Typed | Result |
|---|---|
| `81 1234 5678`, `(81) 1234-5678`, `8112345678` | `+528112345678` |
| `+52 81 1234 5678`, `528112345678` | `+528112345678` |
| 9 digits, 11 digits, 13 digits, `abc`, empty, `None`, letters mixed in, `+1 555 123 4567` | `None` |

It keeps only the digits (after rejecting anything but digits, spaces and `( ) . + -`), accepts exactly 10 digits (the country code is added) or the country code plus 10 digits.

## Why

remy_api does not validate the phone and matches it as an **exact string** (`GET /customers?phone=`, unique per business). One canonical form keeps the same person from becoming two customers. The country code comes from `DEFAULT_COUNTRY_CODE` (`settings.md`, default `52`).

## Gotchas

- Only the default country is accepted: a number for another country is `None` unless the setting is changed.
- Mexican mobile numbers written with the old `521` prefix (13 digits) are rejected.
- Tests: `tests/test_phone.py`.
