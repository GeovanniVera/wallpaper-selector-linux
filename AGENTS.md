# Code Review Rules

## Style
- Follow PEP 8 conventions (naming, spacing, line length ~88-100 chars).
- Use `snake_case` for variables and functions, `PascalCase` for classes.
- Prefer f-strings over `.format()` or `%` formatting.

## Type hints
- Add type hints to function signatures (parameters and return type).
- Avoid `Any` unless truly necessary.

## Error handling
- Never use a bare `except:` — always catch specific exceptions.
- Fail loudly: don't silently swallow errors.

## Structure
- Keep functions focused on a single responsibility.
- Avoid deeply nested logic (more than 3 levels) — extract into helper functions.
- No magic numbers/strings — use named constants.

## Imports
- Group imports: standard library, then third-party, then local — separated by a blank line.
- No unused imports.

## Documentation
- Public functions should have a short docstring explaining what they do.
- Comments should explain *why*, not *what* (the code should already say what).

## General
- No commented-out dead code.
- No `print()` left in for debugging — use `logging` if you need runtime output.

## Hexagonal Architecture — Layer Rules

The project follows ports & adapters (hexagonal) architecture. Dependency
direction points INWARD: `ui/` → `adapters/` + `application/` → `domain/`.

```
ui/  (Qt widgets, thin) ──> application/ + adapters/
adapters/ (infra) ──> domain/ (ports)
application/ (service) ──> domain/ (ports)
domain/  (entities + ports) — zero dependencies
```

- **`domain/`** SHALL NOT import any `PyQt6` module. Contains only entities
  (`domain/entities.py`) and port protocols (`domain/ports.py`).
- **`application/`** SHALL NOT import `PyQt6.QtWidgets` NOR `PyQt6.QtCore`.
  `application/service.py` orchestrates use cases through the ports; it must
  remain testable without a `QApplication` instance.
- **`adapters/`** provides concrete implementations of the ports
  (`adapters/qt_engine.py` MAY use `PyQt6.QtCore` — QObject, QProcess, Signal —
  but NOT `PyQt6.QtWidgets`). All other adapters must be Qt-free.
- **`ui/`** is the ONLY layer allowed to import `PyQt6.QtWidgets`. UI widgets
  emit signals; `ui/main_window.py` maps those signals to the application
  service and renders its state. No business logic in widgets.
- **`bootstrap.py`** is the composition root: the only place that instantiates
  adapters and injects them into `WallpaperService`.
- Tests live in `tests/` and must run with `pytest` without a `QApplication`.
