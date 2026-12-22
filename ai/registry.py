"""Factory + Registry pattern: create players by name (Open/Closed Principle).

To add an AI: write the class, decorate it with @register("name").
Nothing else in the code base changes.
"""
from typing import Callable, Dict, List

from .base import Player

_REGISTRY: Dict[str, Callable[..., Player]] = {}


def register(key: str):
    """Decorator that registers a `Player` factory under `key`."""
    def decorator(factory: Callable[..., Player]):
        if key in _REGISTRY:
            raise ValueError(f"player '{key}' already registered")
        _REGISTRY[key] = factory
        return factory
    return decorator


def create_player(key: str, **options) -> Player:
    """Instantiate a registered player by `key`, forwarding keyword `options`."""
    try:
        return _REGISTRY[key](**options)
    except KeyError:
        raise ValueError(f"unknown player '{key}'. Available: {available_players()}") from None


def available_players() -> List[str]:
    """Return a sorted list of all registered player keys."""
    return sorted(_REGISTRY)
