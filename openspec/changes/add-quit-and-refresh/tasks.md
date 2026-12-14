# Tasks: add-quit-and-refresh

## Task Group 1: LeftPanel Changes

### Task 1.1: Add quit_requested and refresh_requested signal declarations [x]
- **File**: `ui/left_panel.py`
- **Change**: Add two new `pyqtSignal()` class attributes after `minimize_requested` (line 30) and before `selection_changed` (line 31).
- **Location**: Lines 30–31, between `minimize_requested` and `selection_changed`.
- **Code**:
  ```python
      minimize_requested = pyqtSignal()
      refresh_requested = pyqtSignal()    # NEW
      quit_requested = pyqtSignal()       # NEW
      selection_changed = pyqtSignal(str)
  ```
- **Done when**: `LeftPanel` has both `refresh_requested` and `quit_requested` signal attributes, and the class still imports cleanly.
- **Estimated lines**: +2

### Task 1.2: Add Refrescar button to minimize_row (Row 2) [x]
- **File**: `ui/left_panel.py`
- **Change**: Insert a `QPushButton("Refrescar")` before the existing minimize button in the `minimize_row` block (lines 143–147). Connect its `clicked` signal to `self.refresh_requested.emit`. Add it to `minimize_row` via `addWidget` before the minimize button.
- **Location**: Lines 143–147, the `minimize_row` block.
- **Code** (replaces lines 143–147):
  ```python
          minimize_row = QHBoxLayout()
          refresh_btn = QPushButton("Refrescar")
          refresh_btn.clicked.connect(self.refresh_requested.emit)
          minimize_btn = QPushButton("Minimizar a bandeja")
          minimize_btn.clicked.connect(self.minimize_requested.emit)
          minimize_row.addWidget(refresh_btn)
          minimize_row.addWidget(minimize_btn)
          layout.addLayout(minimize_row)
  ```
- **Done when**: Row 2 contains two buttons: "Refrescar" (left) and "Minimizar a bandeja" (right). Clicking "Refrescar" emits `refresh_requested`. Existing minimize button behavior is unchanged.
- **Estimated lines**: +4 (net, replacing 5 existing lines with 9)

### Task 1.3: Add Salir button in new Row 3 [x]
- **File**: `ui/left_panel.py`
- **Change**: After the `minimize_row` block (after current line 147), add a new `quit_row` QHBoxLayout containing a single `QPushButton("Salir")`. Connect its `clicked` signal to `self.quit_requested.emit`.
- **Location**: Immediately after the `minimize_row` block (after line 147).
- **Code**:
  ```python
          quit_row = QHBoxLayout()
          quit_btn = QPushButton("Salir")
          quit_btn.clicked.connect(self.quit_requested.emit)
          quit_row.addWidget(quit_btn)
          layout.addLayout(quit_row)
  ```
- **Done when**: Row 3 contains a single "Salir" button. Clicking it emits `quit_requested`. Layout is: Row 1 = action buttons, Row 2 = Refrescar + Minimize, Row 3 = Salir.
- **Estimated lines**: +5

## Task Group 2: MainWindow Changes

### Task 2.1: Add refresh_requested and quit_requested signal connections [x]
- **File**: `ui/main_window.py`
- **Change**: Add two new connections in `_connect_signals()` after `minimize_requested` (line 71) and before `selection_changed` (line 72).
- **Location**: Lines 71–72, in `_connect_signals()`.
- **Code** (insert between lines 71 and 72):
  ```python
          self._left.refresh_requested.connect(self._refresh_wallpapers)
          self._left.quit_requested.connect(self._quit_app)
  ```
- **Done when**: `_connect_signals()` wires both new signals. `quit_requested` connects to existing `_quit_app()`. `refresh_requested` connects to the new `_refresh_wallpapers()` method (Task 2.2).
- **Estimated lines**: +2

### Task 2.2: Add _refresh_wallpapers() slot method [x]
- **File**: `ui/main_window.py`
- **Change**: Add a new method `_refresh_wallpapers` after `_show_window` (line 163) and before `_quit_app` (line 165). It calls `self._repo.scan()` and passes the result to `self._left.populate()` with `self._active_wallpaper_path`.
- **Location**: Between `_show_window` (ends line 163) and `_quit_app` (line 165).
- **Code**:
  ```python
      def _refresh_wallpapers(self) -> None:
          """Rescan the workshop directory and rebuild the wallpaper list."""
          wallpapers = self._repo.scan()
          self._left.populate(wallpapers, self._active_wallpaper_path)
  ```
- **Done when**: The method exists, calls `_repo.scan()`, and passes `self._active_wallpaper_path` to `populate()`. If a wallpaper is running, its bold highlight is preserved after refresh. If nothing is running, the list updates without highlighting any item.
- **Estimated lines**: +3

## Task Group 3: Verification

### Task 3.1: Manual smoke test
- **Action**: Run `python main.py`, verify:
  1. Left panel shows 3 rows: [Aplicar] [Detener] [Fijar como autostart] / [Refrescar] [Minimizar a bandeja] / [Salir]
  2. Clicking "Refrescar" rescans and rebuilds the wallpaper list (add/remove a folder in workshop dir and confirm list updates).
  3. If a wallpaper is running, after clicking "Refrescar" the active item stays bold.
  4. Clicking "Salir" stops the engine, hides the tray, and exits the app.
- **Done when**: All four checks pass.

### Task 3.2: Regression check
- **Action**: Verify existing buttons still work:
  1. "Aplicar" applies the selected wallpaper.
  2. "Detener" stops the running wallpaper and clears the bold highlight.
  3. "Fijar como autostart" writes the autostart file.
  4. "Minimizar a bandeja" hides the window.
  5. Tray icon "Salir" still quits the app.
  6. Window close (X) still minimizes to tray with notification.
- **Done when**: All six checks pass — no existing behavior regressed.

## Summary

- **Total tasks**: 7 (5 implementation + 2 verification)
- **Total estimated lines**: +16 net (+14 added, +2 signal connections replacing 0 existing lines)
- **Dependencies**:
  - Tasks 1.1–1.3 are independent of each other (all in `left_panel.py`), but 1.2 and 1.3 depend on 1.1 (signals must exist for button connections to work).
  - Tasks 2.1–2.2 are independent of each other but both depend on Task 1.1 (signals must exist).
  - Task 2.1 depends on Task 2.2 (the `_refresh_wallpapers` method must exist before it can be connected).
  - Task Group 3 depends on Task Groups 1 and 2 being complete.
- **Commit groups**:
  - Commit 1: Task Group 1 (all LeftPanel changes)
  - Commit 2: Task Group 2 (all MainWindow changes)
  - Commit 3: Task Group 3 (verification — no code changes, just confirmation)
