# Proposal: add-quit-and-refresh

## Intent

The main UI lacks two common controls: a way to quit the app from the panel (currently only available via tray menu) and a way to rescan for new wallpapers without restarting. Both are small, self-contained additions that follow the existing signal pattern.

## Scope

### In Scope
- "Salir" button in LeftPanel that terminates the application
- "Refrescar" button in LeftPanel that rescans the workshop directory
- Signal wiring to existing `_quit_app()` and a new `_refresh_wallpapers()` slot

### Out of Scope
- Confirmation dialogs (tray "Salir" has none; user explicitly declined)
- Asynchronous/background scanning
- Auto-refresh on filesystem changes
- Changes to existing button behavior or layout of current buttons

## Capabilities

### New Capabilities
- `quit-button`: UI button that terminates the application from the left panel, reusing existing quit logic
- `refresh-button`: UI button that rescans the workshop directory and rebuilds the wallpaper list

### Modified Capabilities
None — existing `module-architecture` spec is unaffected (LeftPanel follows the established signal-emission pattern).

## Approach

### Feature 1: Quit Button

- Add `quit_requested = pyqtSignal()` to LeftPanel
- Add "Salir" button in a new third row below the minimize row
- Connect `clicked → quit_requested.emit`
- In `_connect_signals()`: connect `self._left.quit_requested` to existing `self._quit_app()`
- `_quit_app()` already handles engine stop, tray hide, and `QApplication.quit()` — no changes needed

### Feature 2: Refresh Button

- Add `refresh_requested = pyqtSignal()` to LeftPanel
- Add "Refrescar" button in the same row as "Minimizar a bandeja" (second row becomes: `[Refrescar] [Minimizar a bandeja]`)
- Connect `clicked → refresh_requested.emit`
- In `_connect_signals()`: connect `self._left.refresh_requested` to new `self._refresh_wallpapers()`
- New slot `_refresh_wallpapers()`: calls `self._repo.scan()` then `self._left.populate(wallpapers, self._active_wallpaper_path)`
- Passing `active_path` preserves the bold highlight on the currently running wallpaper

### Button Layout

```
Row 1: [Aplicar] [Detener] [Fijar como autostart]
Row 2: [Refrescar] [Minimizar a bandeja]
Row 3: [Salir]
```

## Affected Areas

| Area | Impact | Description |
|------|--------|-------------|
| `ui/left_panel.py` | Modified | +2 signals, +2 buttons, +1 row in layout (~15 lines) |
| `ui/main_window.py` | Modified | +2 signal connections, +1 new slot (~8 lines) |

## Risks

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Accidental quit | Low | User explicitly requested this; tray "Salir" has identical behavior |
| Active highlight lost on refresh | Low | `populate(active_path)` preserves bold state via existing `_active_path` |
| UI freeze on slow mount scan | Low | Metadata-only scan, sub-second in practice; no mitigation needed at this scale |

## Rollback Plan

Revert the two modified files to their previous state:
```
git checkout -- ui/left_panel.py ui/main_window.py
```

## Dependencies

None — both features use existing APIs (`_quit_app()`, `WallpaperRepository.scan()`, `LeftPanel.populate()`).

## Success Criteria

- [ ] Clicking "Salir" terminates the application (engine stopped, tray hidden, process exits)
- [ ] Clicking "Refrescar" rescans the workshop and updates the wallpaper list
- [ ] After refresh, the currently running wallpaper remains highlighted (bold)
- [ ] No existing functionality regresses (apply, stop, autostart, minimize, tray controls)
