"""Armor sets. To add one, put a module here with a build() that returns an ArmorSet, and add its name to ORDER."""
from functools import lru_cache
from importlib import import_module

ORDER = ["sleek", "hero"]           # the first one is what the viewer opens with


@lru_cache
def load(key):
    return import_module(f".{key}", __name__).build()


def all_sets():
    return [load(k) for k in ORDER]
