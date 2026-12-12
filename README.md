# nysenate_openleg

A Python client for the New York State Senate
[Open Legislation API](https://legislation.nysenate.gov/static/docs/html/index.html).
It returns tidy pandas DataFrames instead of nested JSON.

- Documentation: <https://nysenate-openleg.readthedocs.io>
- Source code: <https://github.com/dinglea3333-cmyk/nysenate_openleg>
- Package: <https://test.pypi.org/project/nysenate_openleg/>

The API has bills and resolutions, their sponsors and action histories,
members of the Senate and the Assembly, Senate committees, Senate floor
calendars (from 2009 on), and the text of New York State laws.
Using it directly means writing request, pagination, and flattening code
every time. This package does that for you:

- reads your API key from an environment variable (never from code),
- slows itself down to stay under the API's rate limit and retries on
  temporary errors (HTTP 429 and 5xx),
- walks through all pages of a result for you,
- turns nested JSON into one-row-per-record DataFrames with proper types
  (dates, integers), and
- checks your input (session years, bill numbers) and gives clear errors.

## Installation

Requires Python 3.13 or later. From TestPyPI (pandas and requests come
from PyPI):

```bash
$ pip install -i https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ nysenate_openleg
```

## Getting an API key

1. Go to <https://legislation.nysenate.gov>, find **Sign up for an API Key**,
   fill in the form, and click **Get API Key**. The key arrives by email.
2. Store it in the environment variable `NYSENATE_API_KEY`, for example in
   your shell:

   ```bash
   $ export NYSENATE_API_KEY="your-key-here"
   ```

   or in a `.envrc` file with [direnv](https://direnv.net/).
   Do not put the key in your code, and add `.envrc` to `.gitignore`.

## Usage

```python
from nysenate_openleg import OpenLegClient, get_members, search_bills, get_bill_actions

client = OpenLegClient()  # reads NYSENATE_API_KEY

senators = get_members(client, 2025, chamber="senate")
senators[["member_id", "full_name", "district"]].head(3)
```

```
   member_id              full_name  district
0        384  Joseph P. Addabbo Jr.        15
1       1522             Jake Ashby        43
2       1102          Jamaal Bailey        36
```

```python
bills = search_bills(client, "climate", session=2025, max_results=3)
bills[["print_no", "sponsor_name", "status"]]
```

```
  print_no          sponsor_name                 status
0    A1080  Stacey Pheffer Amato  In Assembly Committee
1    A1090               Ron Kim  In Assembly Committee
2   A11276             Paula Kay  In Assembly Committee
```

```python
actions = get_bill_actions(client, "S11", 2025)
actions[["step", "date", "action"]].head(3)
```

```
   step       date              action
0     1 2025-01-08  REFERRED TO HEALTH
1     2 2025-02-04  1ST REPORT CAL.269
2     3 2025-02-05     2ND REPORT CAL.
```

See the vignette in the documentation for all functions.

### Functions

| Function | One row per | Joins on |
|---|---|---|
| `get_members(client, session, chamber=None)` | member | `member_id` |
| `get_committees(client, session)` | Senate committee | `committee` |
| `get_committee_members(client, session)` | member of a committee | `member_id`, `committee` |
| `get_bills(client, session, max_results=None)` | bill | `print_no` + `session`; `sponsor_id` = `member_id` |
| `search_bills(client, term, session=None, max_results=100)` | bill | same as `get_bills` |
| `get_bill_actions(client, print_no, session)` | action of a bill | `print_no` + `session` |
| `get_bill_sponsors(client, print_no, session)` | sponsor or co-sponsor of a bill | `print_no` + `session`; `member_id` |
| `get_bill_votes(client, print_no, session)` | senator's vote in one committee or floor vote | `print_no` + `session`; `member_id` |
| `get_updates(client, start, end)` | changed bill | `print_no` + `session` |
| `get_calendars(client, year)` | Senate floor calendar | `calendar_no` |
| `get_calendar_entries(client, year, calendar_no)` | bill on a floor calendar | `print_no` + `session`; `calendar_no` |
| `get_laws(client)` | New York State law | `law_id` |
| `get_law_tree(client, law_id)` | title, article, or section of a law | `location_id`; `parent` |

`get_law_text(client, law_id, location_id)` returns the text of one section
as a string.

The list functions (`get_members`, `get_committees`, `get_bills`,
`search_bills`, `get_updates`, `get_calendars`, `get_laws`) take `raw=True`
to return the original JSON items instead of a DataFrame.

### Errors

All errors raised by the package are subclasses of `OpenLegError`:

| Exception | When |
|---|---|
| `AuthenticationError` | the key is missing or not valid (401, 403) |
| `NotFoundError` | the bill or resource does not exist (404) |
| `BadRequestError` | the API rejected the parameters (400) |
| `RateLimitError` | still rate limited after all retries (429) |
| `ServerError` | the server still fails after all retries (5xx) |

Error messages never include the request URL, because the URL contains
your API key. If the server's message contains the key anyway (as it is or
URL-encoded), it is replaced with `***`. The same happens in debug logs:
`requests` logs every URL at DEBUG level, and the package removes the key
from those lines.

Bad input is caught before any request is sent, with a `ValueError`, for
example an even session year (`2024`: sessions start in odd years) or a
bill number that is not like `S1234` or `A567B`.

### Rate limits

The API allows 10 requests per second per key. The client waits at least
`min_interval` seconds (default 0.1) between requests and retries up to
`max_retries` times (default 3), waiting 1, 2, 4, ... seconds, or longer if
the server's `Retry-After` header asks for it. Both can be changed:
`OpenLegClient(min_interval=0.5, max_retries=5)`.

The gap is kept within one client. Several clients (or programs) that use
the same key do not know about each other, so give them a larger
`min_interval`.

## Limitations

- Committee data is available for the Senate only.
- `get_bills` for a whole session sends about 26 requests (over 25,000
  bills). Use `max_results` to try it out first.
- Committee agendas and transcripts are not covered yet.

## Development

```bash
$ uv sync                       # create .venv and install the package with its dev and docs groups
$ uv run pytest                 # run the tests (no network and no API key needed)
$ uv run make html -C docs      # build the documentation
$ uv build                      # build the sdist and wheel into dist/
```

The tests use saved API responses in `tests/fixtures/` and the
[`responses`](https://github.com/getsentry/responses) library in place of
the server.

## Contributing

Interested in contributing? Check out the contributing guidelines. Please note that this project is released with a Code of Conduct. By contributing to this project, you agree to abide by its terms.

## License

`nysenate_openleg` was created by Yulei Ding. It is licensed under the terms of the MIT license.
The data comes from the New York State Senate Open Legislation API.

## Credits

`nysenate_openleg` was created with [`cookiecutter`](https://cookiecutter.readthedocs.io/en/latest/) and the `qmss-pkgs-cookiecutter` [template](https://github.com/QMSS-G5072-2026/qmss-pkgs-cookiecutter), a uv-based fork of [`py-pkgs-cookiecutter`](https://github.com/py-pkgs/py-pkgs-cookiecutter).
