"""Adapter: JSON file persistence for the ConfigStorePort."""

import json
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_DEFAULT_LOG: Callable[[str], None] = logger.info


class JsonConfigStore:
    """Reads and writes the JSON config file (ConfigStorePort)."""

    def __init__(self, config_file: Path, log: Callable[[str], None] | None = None) -> None:
        self._config_file = config_file
        self._log = log or _DEFAULT_LOG

    # ------------------------------------------------------------------
    # ConfigStorePort
    # ------------------------------------------------------------------

    def load(self) -> dict[str, Any]:
        """Return the stored config dict, or empty dict on missing/corrupt file."""
        if not self._config_file.exists():
            return {}
        try:
            return json.loads(self._config_file.read_text())
        except (json.JSONDecodeError, OSError) as exc:
            self._log(f"No se pudo cargar config desde {self._config_file}: {exc}")
            return {}

    def save(self, data: dict[str, Any]) -> bool:
        """Persist *data* as JSON, creating parent dirs as needed. Return success."""
        try:
            self._config_file.parent.mkdir(parents=True, exist_ok=True)
            self._config_file.write_text(json.dumps(data))
            return True
        except OSError as exc:
            self._log(f"No se pudo guardar config: {exc}")
            return False
