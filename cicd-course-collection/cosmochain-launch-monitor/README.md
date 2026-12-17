# CosmoChain Launch Monitoring CLI

Udacity project for **Java Build Tools, Testing & AI-Assisted Development (cd0384)**.

CosmoChain inherited a launch-monitoring CLI that an intern generated with an AI coding agent: the Maven build was incomplete, the tests were empty stubs and the core logic had subtle bugs. This repository stabilises it: it restores the build, writes tests first, fixes the defects the tests exposed and enforces coverage.

The first commit is the unchanged [Udacity starter](https://github.com/udacity/cd0384-java-build-tools-AI-development-project). The commit history follows the project phases, so the TDD "red → green" step is visible (`03c396b` adds failing tests, `ca6209a` fixes the code).

## Result

| Check | Result |
|---|---|
| `mvn clean test -DskipITs=true` | 24 unit tests, 0 failures, Failsafe not executed |
| `mvn clean verify` | 24 unit + 8 integration tests, 0 failures, `All coverage checks have been met.` |
| JaCoCo line coverage (gate: 65 %) | **83 %** (297 / 357 lines) |
| `mvn verify -Plive-api-smoke` | 2 live smoke tests against Launch Library 2 pass |

## Run it

Requirements: Java 17+ and Maven 3.8+ (tested with OpenJDK 21 and Maven 3.10).

```bash
cd application
mvn clean test -DskipITs=true     # unit tests only (Surefire)
mvn clean verify                  # unit + integration tests (Failsafe) + JaCoCo report and gate
mvn verify -Plive-api-smoke       # additionally hits the real launch API
open target/site/jacoco/index.html
```

Start the CLI:

```bash
mvn -q -DskipTests package
java -cp target/classes:$HOME/.m2/repository/org/json/json/20251224/json-20251224.jar com.cosmochain.App
```

`SPACEX_NEXT_URL` and `NASA_NEXT_URL` override the provider endpoints.

A real session (option 2 twice, then 3):

```
[2026-12-17T09:54:48.235233] [SpaceX] NEW
Mission: Falcon 9 Block 5 | USSF-491
Flight Number: N/A
Date: 2026-12-17
Time: 02:21:00
Time Zone: UTC
...
[2026-12-17T09:54:48.381281] [NASA] NEW
Mission: SLS Block 1 | Artemis III
...
Select option: No changes detected for SpaceX.

No changes detected for NASA.
```

## What was done, phase by phase

### Phase 1: Maven build (`application/pom.xml`)
- Test-scoped dependencies: JUnit Jupiter **6.0.3** (via `junit-bom`), Mockito **5.22.0**, `mockito-junit-jupiter` 5.22.0, JaCoCo agent 0.8.14.
- Surefire **3.5.5** runs `*Test`; Failsafe **3.5.5** runs `*IT` in `integration-test` and fails the build in `verify`.
- JaCoCo **0.8.14**: `prepare-agent` (covers both unit and integration tests), `report` and `check` in `verify`. The check enforces a bundle line ratio of at least 0.65, and the build fails below it (it failed at 0.55 before the tests were written).
- Compiler plugin 3.15.0 with `release 17`. The starter's `pom.xml` and README pin 3.15.0 and ask students not to change it; the classroom text mentions 3.13.0.
- Profile `live-api-smoke` adds `*SmokeIT` tests, which the default build excludes.

### Phase 2: TDD unit tests (written before the fixes)
`CoreLogicAndWorkflowTest` (11 tests) and `LaunchDetailsFormatterTest` (10 tests) use `@Test`, `@DisplayName` and full assertions. On the starter code, 12 of the 21 tests failed.

### Phase 3: Code review and repair

| File | Defect in the generated code | Fix |
|---|---|---|
| `LaunchUpdateService` | `return` inside the provider loop, so only the first provider was ever checked | loop over all providers |
| `LaunchUpdateService` | first-seen launch notified but never stored, so it was reported as NEW on every poll | `repo.setLastSeen` before notifying |
| `LaunchUpdateService` | same id + new date was reported as `NEW` | different id → `NEW`, same id + new date → `DATE_CHANGED` |
| `LaunchUpdateService` | unchanged launch sent a `DATE_CHANGED` notification | no notification and no write, only a log line |
| `LaunchDetailsFormatter` | blank details (`"   "`) and blank flight numbers were printed as-is | `N/A` for null or blank |
| `LaunchDetailsFormatter` | offset `+02:30` was printed as `+02:30` instead of `UTC+02:30` | `UTC` prefix for non-zero offsets, `UTC` for zero |
| `LaunchDetailsFormatter` | lenient fallback put the offset into the time field (`5:06+03:`) | strip the zone before splitting |
| `App` | `NASA_NEXT_URL` was ignored (only SpaceX was configurable) | read both endpoints from the environment |
| `App` | closed stdin crashed the menu with `NoSuchElementException` | exit cleanly |

Vague comments such as `/** Starts things. */` were replaced by JavaDoc that explains what each method does and why.

### Phase 4: Mockito isolation
In the unit tests, the provider clients, `LaunchRepository` and `Notifier` are `@Mock`s (via `MockitoExtension`, strict stubs). Behaviour is verified through interactions: `verify`, `InOrder` (persist before notify, providers in list order), `never()`, `verifyNoInteractions` and `verifyNoMoreInteractions`.

### Phase 5: Integration tests (`ApplicationIntegrationIT`, Failsafe)
These use the real `RealHttpGateway` against an embedded `HttpServer`, the real `ProviderLaunchApiClient`, `InMemoryLaunchRepository` and `LaunchUpdateService`, without mocks:
- parsing of `{results:[...]}` and top-level-array payloads, including the `window_start` / `mission.description` fallbacks and text sanitising
- HTTP 429 becomes `RateLimitException` with `Retry-After`, and the gateway respects its throttle window
- HTTP 500 with an empty body becomes a plain `IOException`
- objects without an id or a date are dropped
- a broken provider is skipped and the healthy one is still stored and notified
- polling over HTTP for several rounds: `NEW`, then silence when unchanged, then `DATE_CHANGED`, then `NEW` for a new id; `fetchNextLaunch` requests `limit=1`
- a throttled HTTP provider does not block the next provider in the same round

### Phase 6: Coverage and final verification
`mvn clean verify` is green, and the JaCoCo report is in `application/target/site/jacoco/index.html`. A GitHub Actions workflow (`.github/workflows/ci.yml`) runs the same build on every push.

## Edge cases covered by tests
Rate limits, generic network errors, empty provider results, broken provider metadata, recovery after a rate limit, missing ids/dates, missing or blank details and flight numbers, negative, zero and missing offsets, date-only values and closed stdin.

## License
Starter code © Udacity, see `LICENSE.txt`.
