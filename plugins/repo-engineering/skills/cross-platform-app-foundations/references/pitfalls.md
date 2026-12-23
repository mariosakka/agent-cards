# Cross-platform pitfalls

Symptom, cause, rule. Read the section that matches the work in hand; framework labels mark the ones that are not general.

## Data and state

| Symptom | Cause | Rule |
|---|---|---|
| Item shows the new status but sits in the old group | two stored fields for one idea | store one, derive the other; repair old rows on load |
| Unreadable or stale cache after a model change | cached shape differs from the API shape, or version not bumped | give the cache its own decoder, version the key, let decode errors reach the stale fallback |
| Entry reads as fresh but holds old data | payload and timestamp written concurrently or half-written | write payload then timestamp, awaited, with rollback and a failure test |
| Cache corrupt only in release builds (Hive) | key over 255 bytes, guarded only by a debug assert | hash long keys; test release builds with long input |
| Slow old request overwrites newer results | no generation check | compare a request token before writing state; test a stale response |
| Missing items refetched on every launch | "not found" never remembered | cache a not-found marker with a TTL, never for transient errors; count requests across two cold starts |
| "Saved" shown, only part persisted | several unawaited writes | one atomic write; report success after the await |
| Restore wipes real data | an empty state was snapshotted | never snapshot or restore empty over non-empty |
| Import reports false success, or one bad row rejects the file | no format check, or all-or-nothing parsing | require a version and at least one valid item, skip and report bad rows, test wrong files |

## UI and platform behavior

| Symptom | Cause | Rule |
|---|---|---|
| Biometric prompt silently fails (Flutter, Android) | host activity is not `FlutterFragmentActivity` | check each native plugin's host requirements first |
| System back or swipe-back exits from a nested screen | the OS was told the app cannot handle back | step through pages, then section home, then exit; test with the real system gesture on nested stacks |
| Keyboard reopens on returning from a detail screen | covered screen kept text focus | drop focus when pushing a route |
| Overflow or clipped text | fixed heights, unshrinkable text, unscrollable sheets | test every screen and sheet at 320 dp width with 2x text, inside safe areas |
| Fonts or icons missing offline | downloaded at run time | bundle required assets |
| Same thing looks or behaves differently on two screens | copied widgets | one component per concept (card, search, filter, detail header) |
| A toast or snackbar covers a control | default placement | check it against bottom bars and buttons in every theme |

## Testing and devices

| Symptom | Cause | Rule |
|---|---|---|
| UI tests pass, device fails | test harness simplified navigation and focus | use the real navigation topology; run device tests after navigation changes |
| Device tests depend on order, one failure cascades | leaked handles, orientation or seeded data | reset in teardown, add an isolation canary, run in reverse order too, read the first exception |
| Run "passes" or hangs for unrelated reasons | screen off, two actors on one device, a pipe hiding the exit code | keep the device awake, one actor per device, capture the real exit status |
| CI green, nothing ran | all-skipped or empty selection counts as success | assert a non-zero executed count and report skips |
| Integration suite too slow to run | a rebuild per test file | build once and run many files against it; time each group; run long groups only when their area changes |
| The change is "done" but the device shows old behavior | hot reload or a stale install | rebuild, reinstall and confirm the running version |

## Performance

| Symptom | Cause | Rule |
|---|---|---|
| Jank on emulator or device only | emulator is not representative | take budgets from physical devices in release or profile mode |
| Scroll benchmark reports missed frames | helper jumps a screen per frame | scroll small steps per frame; suspect the harness first |
| "Cold" result is warm | an earlier step filled the cache | use an untouched item and record the cache state |
| Fake data hides jank | tiny, image-free fixtures | match real page sizes and images; confirm once on the real backend |
| Low-power or 60 Hz run matches normal (Android, vendor-specific) | the setting command was ignored | verify the effect, and restore settings in a trap |
| Old trace "proves" a new build | no provenance | stamp the commit on each result and reject mismatches |

## Release and repository

| Symptom | Cause | Rule |
|---|---|---|
| New build will not install over the old one | debug keys differ per machine, or signer changed | create the release key before the first hand-out and back it up off the machine |
| Shared build is debug-signed although the build succeeded | silent fallback when signing config is absent | verify the artifact with `scripts/check_release_artifact.py` |
| Script exits 126 in CI, works on Windows | committed without the executable bit | run `scripts/check_app_repo.py` |
| Red default branch nobody noticed | local hook differs from CI, result never read | wait for every run of the pushed commit |
| Documented background job or notification does nothing | only an interface and a fake exist | claim a capability once a real adapter exists; "platform supports it" and "permission granted" are separate states |
| Personal data or exports committed | broad `git add` after a tool wrote output | keep a gitignored temp folder; if published, rewrite history and assume old objects stay cached |
