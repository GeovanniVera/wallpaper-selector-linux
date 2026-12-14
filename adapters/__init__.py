"""Adapters layer — concrete implementations of the application ports.

Note: this package intentionally does NOT re-export the Qt engine adapter,
so importing any adapter (e.g. for tests) never requires PyQt6. Import
concrete adapters from their own submodules.
"""
