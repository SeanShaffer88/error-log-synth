"""error-log-synth: condense raw crash dumps into structured debugging guides."""

__version__ = "0.1.0"

from .models import CrashEvent, Frame, Guide

__all__ = ["CrashEvent", "Frame", "Guide", "__version__"]
