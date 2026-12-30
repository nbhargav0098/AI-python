"""Tiny stopwatch helper for measuring how long each stage takes."""
import time
from contextlib import contextmanager


@contextmanager
def timed(label, store):
  """Usage:  with timed("stt", times): ...   ->  times["stt"] = seconds taken"""
  start = time.perf_counter()
  try:
    yield
  finally:
    store[label] = time.perf_counter() - start
