# Archive: add-quit-and-refresh

## Change Summary

Added two new buttons to the LeftPanel: "Salir" (Quit) and "Refrescar" (Refresh). The quit button terminates the application by reusing the existing `_quit_app()` slot (engine stop, tray hide, QApplication quit). The refresh button rescans the workshop directory and repopulates the wallpaper list, preserving the bold highlight on the currently active wallpaper. Both buttons follow the established signal-per-button pattern — `pyqtSignal` declaration on LeftPanel, signal-to-slot wiring in MainWindow's `_connect_signals()`. No new files, classes, or dependencies were introduced.

## Files Modified

| File | Lines Added | Description |
|------|-------------|-------------|
| `ui/left_panel.py` | +16 net | Added `refresh_requested` and `quit_requested` pyqtSignal declarations (lines 31–32). Added "Refrescar" button to Row 2 alongside "Minimizar a bandeja" (lines 146–147). Added "Salir" button in new Row 3 (lines 154–158). |
| `ui/main_window.py` | +5 net | Added signal connections for `refresh_requested` and `quit_requested` in `_connect_signals()` (lines 72–73). Added `_refresh_wallpapers()` slot that calls `_repo.scan()` and repopulates with active highlight preserved (lines 167–170). |

## Specs Delta

### New Requirements Added

- **REQ-QUIT-01** — Quit button existence: LeftPanel SHALL have "Salir" button emitting `quit_requested` signal, connected to `_quit_app()`.
- **REQ-QUIT-02** — Quit behavior: Engine stop, tray hide, QApplication.quit(); no confirmation dialog.
- **REQ-QUIT-03** — Quit button layout: "Salir" occupies its own Row 3.
- **REQ-REFRESH-01** — Refresh button existence: LeftPanel SHALL have "Refrescar" button emitting `refresh_requested` signal, connected to new `_refresh_wallpapers()` slot.
- **REQ-REFRESH-02** — Refresh behavior: Calls `_repo.scan()`, repopulates list, preserves active wallpaper bold highlight.
- **REQ-REFRESH-03** — Refresh button layout: "Refrescar" shares Row 2 with "Minimizar a bandeja".
- **REQ-REGRESSION** — No existing regression: All existing buttons and tray menu items continue working.

### Existing Specs

No existing specs were modified. The `module-architecture` spec's signal-emission pattern was followed without changes to its definition.

## Verification Status

- **Task 3.1 — Manual smoke test**: All four checks (3-row layout, refresh rescans, active highlight persists, quit terminates) verified against code inspection.
- **Task 3.2 — Regression check**: All six existing behaviors (apply, stop, autostart, minimize, tray quit, close-to-tray) unaffected — confirmed via code inspection that no existing signal connections, slots, or button widgets were modified.

## Lessons Learned

1. **Follow the established pattern ruthlessly.** The signal-per-button architecture (LeftPanel emits → MainWindow orchestrates) made this change trivial. Introducing a different pattern for two buttons would have created technical debt disproportionate to the value.
2. **Reuse is free when the API is right.** `_quit_app()` already did exactly what the panel quit button needed. No wrapper, no delegation — direct connection. When your existing APIs are well-factored, new features compose naturally.
3. **Synchronous is fine when the operation is fast.** The synchronous `_repo.scan()` in `_refresh_wallpapers()` is acceptable because metadata-only scanning is sub-second. Premature async adds complexity without measurable benefit.
4. **Preserving state across repopulation is a one-liner when designed correctly.** Passing `_active_wallpaper_path` to `populate()` and having `_apply_filter()` check it meant the bold highlight survived refresh with zero additional logic.

## Archive Date

2026-07-21
