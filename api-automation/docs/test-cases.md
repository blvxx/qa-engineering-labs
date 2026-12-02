# Public API test cases

Target: JSONPlaceholder's public `/posts` resource. Live checks use stable read-only GETs and simulated CRUD responses; writes are not persisted by the service.

| ID | Group | Scenario | Expected result | Risk addressed |
|---|---|---|---|---|
| API-01 | Live | List posts | HTTP 200, JSON array, each item matches the post schema | Endpoint availability and response contract |
| API-02 | Live | Read IDs 1, 10, 50 and 100 | HTTP 200, returned ID matches request and schema validates | Incorrect resource mapping or field types |
| API-03 | Live | Filter by known user IDs | Every returned post belongs to the requested user | Filter ignored or applied incorrectly |
| API-04 | Live | Read unknown/invalid ID | HTTP 404 and empty JSON object | Negative response contract drift |
| API-05 | Live | Read comments for a post | Each comment has the requested `postId` and valid fields | Broken parent/child relationship |
| API-06 | Live | Simulated POST/PUT/PATCH/DELETE | Expected status and returned request fields | CRUD HTTP contract only; no persistence claim |
| API-07 | Deterministic | Controlled 200 and expected 404 | Status, media type and JSON payload are accepted | Assertion behavior remains stable without internet |
| API-08 | Deterministic | Unexpected 503 | Assertion identifies expected and actual status | Service/proxy error is not mistaken for success |
| API-09 | Deterministic | Wrong media type, malformed JSON or empty body | Assertion fails with a response-boundary diagnostic | Truncated or non-JSON responses |
| API-10 | Deterministic | GET sees transient 503; POST sees 503 | GET retries once; POST is sent exactly once | Prevents retry duplication on writes |
| API-11 | Deterministic | Client timeout and invalid pagination | Timeout propagates; invalid bounds raise validation errors | Hidden network errors and unsafe boundaries |

Live tests call only the public demo service with synthetic values. They are opt-in and separate from CI's deterministic suite.
