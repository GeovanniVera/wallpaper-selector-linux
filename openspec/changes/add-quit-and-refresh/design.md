# Design: add-quit-and-refresh

## Technical Approach

Two new buttons added to the existing LeftPanel signal-emission pattern. Each button follows the same architecture as every other button: declare a `pyqtSignal` on the widget, connect `QPushButton.clicked` to `signal.emit` inside `_build_ui()`, and wire the signal to a MainWindow slot in `_connect_signals()`. No new classes, no new files, no new dependencies.

## Architecture Decisions

### Decision: Signal-per-button pattern (reuse existing)

**Choice**: Follow the exact pattern used by `apply_requested`, `stop_requested`, `autostart_requested`, `minimize_requested`.
**Alternatives considered**: Direct `clicked.connect(slot)` from MainWindow (tighter coupling, breaks separation).
**Rationale**: LeftPanel is a pure signal-emitting widget. MainWindow is the orchestrator. Every existing button already follows this pattern. Breaking it now would create inconsistency for two trivial additions.

### Decision: Synchronous scan in refresh slot

**Choice**: Call `self._repo.scan()` synchronously in `_refresh_wallpapers()`.
**Alternatives considered**: QThread wrapper, async scan.
**Rationale**: `scan()` is metadata-only (reads `project.json`, checks for preview images). Sub-second on typical workshop sizes. The user explicitly declined async as out-of-scope. The UI will briefly freeze for the scan duration — acceptable tradeoff for zero complexity.

### Decision: Reuse `_quit_app()` for quit button

**Choice**: Connect `quit_requested` directly to the existing `_quit_app()` slot.
**Alternatives considered**: Separate `_quit_from_panel()` slot.
**Rationale**: `_quit_app()` already does engine stop, tray hide, and `QApplication.quit()`. Identical to what tray's "Salir" does. No reason to duplicate.

## Signal Flow

```
Feature 1 — Quit:
  LeftPanel.quit_requested ──→ MainWindow._quit_app()
                                    ├── _engine.stop()
                                    ├── _tray.hide()
                                    └── QApplication.quit()

Feature 2 — Refresh:
  LeftPanel.refresh_requested ──→ MainWindow._refresh_wallpapers()
                                       ├── wallpapers = _repo.scan()
                                       └── _left.populate(wallpapers, _active_wallpaper_path)
```

## File Changes

| File | Action | Description |
|------|--------|-------------|
| `ui/left_panel.py` | Modify | +2 signals, +2 buttons, +1 row (lines 27–31 and 130–147) |
| `ui/main_window.py` | Modify | +2 signal connections, +1 new slot (lines 66–82 and 165) |

## Detailed Implementation

### ui/left_panel.py

**1. Signal declarations (after line 30)**

Add two new signals after `minimize_requested`:

```python
    minimize_requested = pyqtSignal()
    refresh_requested = pyqtSignal()    # NEW
    quit_requested = pyqtSignal()       # NEW
    selection_changed = pyqtSignal(str)
```

**2. Button layout in `_build_ui()` (lines 130–147)**

Current minimize_row (lines 143–147) contains only "Minimizar a bandeja". Replace it with a two-button row and add a third row for "Salir":

```python
        minimize_row = QHBoxLayout()
        refresh_btn = QPushButton("Refrescar")
        refresh_btn.clicked.connect(self.refresh_requested.emit)
        minimize_btn = QPushButton("Minimizar a bandeja")
        minimize_btn.clicked.connect(self.minimize_requested.emit)
        minimize_row.addWidget(refresh_btn)
        minimize_row.addWidget(minimize_btn)
        layout.addLayout(minimize_row)

        quit_row = QHBoxLayout()
        quit_btn = QPushButton("Salir")
        quit_btn.clicked.connect(self.quit_requested.emit)
        quit_row.addWidget(quit_btn)
        layout.addLayout(quit_row)
```

Resulting layout:
```
Row 1: [Aplicar] [Detener] [Fijar como autostart]
Row 2: [Refrescar] [Minimizar a bandeja]
Row 3: [Salir]
```

### ui/main_window.py

**1. Signal connections in `_connect_signals()` (after line 71)**

Add two new connections in the "left panel → orchestrator" block:

```python
        self._left.minimize_requested.connect(self.hide)
        self._left.refresh_requested.connect(self._refresh_wallpapers)  # NEW
        self._left.quit_requested.connect(self._quit_app)               # NEW
        self._left.selection_changed.connect(self._on_selection_changed)
```

**2. New slot `_refresh_wallpapers()` (after `_show_window`, before `_quit_app`)**

```python
    def _refresh_wallpapers(self) -> None:
        """Rescan the workshop directory and rebuild the wallpaper list."""
        wallpapers = self._repo.scan()
        self._left.populate(wallpapers, self._active_wallpaper_path)
```

Passing `self._active_wallpaper_path` ensures the bold highlight persists on the currently running wallpaper after repopulation.

## Edge Cases

| Scenario | Behavior | Why it's safe |
|----------|----------|---------------|
| Workshop dir doesn't exist | `scan()` returns `{}`, list empties | `scan()` line 31–33 already handles this |
| Active wallpaper deleted from disk | Highlight stays bold on a stale entry; applying it would fail gracefully in `_engine.start()` | No worse than current behavior; user can click "Detener" |
| `scan()` throws per-folder | That folder skipped, others included | `scan()` line 64–69 catches `JSONDecodeError`/`OSError` per folder |
| Refresh while wallpaper is running | `_active_wallpaper_path` preserved, highlight restored | `populate(active_path)` → `_apply_filter()` re-applies bold |
| Click "Salir" with no wallpaper running | `_quit_app()` → `_engine.stop()` (no-op) → tray hide → quit | `stop()` already handles `self._process is None` |

## Threat Matrix

N/A — no routing, shell, subprocess, VCS/PR automation, executable-file classification, or process-integration boundary. Both buttons interact only with existing Qt signals and Python methods.

## Migration / Rollout

No migration required. Both features are purely additive UI elements wired to existing APIs.

## Open Questions

None — the proposal is fully self-contained, all referenced APIs exist and are tested by current behavior.
