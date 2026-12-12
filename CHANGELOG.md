# Changelog

<!--next-version-placeholder-->

## v0.2.4 (12/12/2026)

- The API key is hidden in URL-encoded form too, and in `requests`/urllib3
  debug logs.
- All request errors (not only connection errors and timeouts) are reported
  without the URL.
- Error pages that are not JSON keep their error type (for example a 403
  HTML page raises `AuthenticationError`).
- Fix: dates with and without fractional seconds in one table (for example
  `search_bills` across sessions) no longer fail to parse.
- Documentation builds without warnings.

## v0.2.3 (12/12/2026)

- Error messages never show the API key, even if the server echoes the URL.
- `get_bill_votes` keeps `version` and `sequence_no`, so two votes of the
  same kind on the same day stay apart.

## v0.2.2 (12/12/2026)

- Add `get_bill_sponsors` (sponsor and co-sponsors) and `get_bill_votes`
  (committee and floor roll calls, one row per senator per vote).

## v0.2.1 (12/12/2026)

- Fix: functions no longer crash when the API returns no items (for example
  a search with no hits); they return an empty table with the usual columns.
- Fix: `max_results=0` returns nothing instead of one item.
- Retries after a 429 wait as long as the server's `Retry-After` header asks.
- A missing API key raises `AuthenticationError`, as the README says.
- Document the `OpenLegClient` parameters; the User-Agent shows the real version.

## v0.2.0 (12/12/2026)

- Add Senate floor calendars: `get_calendars`, `get_calendar_entries`.
- Add New York State laws: `get_laws`, `get_law_tree`, `get_law_text`.
- `sponsor_id` in bill tables is now a nullable integer (`Int64`).
- Add links to the documentation and source code.
- Vignette covers all functions.

## v0.1.0 (12/12/2026)

- First release of `nysenate_openleg`!