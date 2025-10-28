"""Shared configuration helpers."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class AppConfig:
    git_sha: str = os.getenv("APP_GIT_SHA", "dev")


CONFIG = AppConfig()
