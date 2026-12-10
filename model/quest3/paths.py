# -*- coding: utf-8 -*-
"""Where things live.

PROJECT  the folder that contains the ``quest3`` package (on Google Drive in Colab);
         data cache, sources and finished runs are stored there.
WORK     a fast local scratch folder; Dynare runs there (never on Drive, which is
         slow and buffers writes) and results are copied to PROJECT afterwards.
"""
import os
import tempfile
from pathlib import Path

PROJECT = Path(os.environ.get("QUEST_PROJECT", Path(__file__).resolve().parents[1]))
WORK = Path(os.environ.get("QUEST_WORK", "/content/quest_work" if Path("/content").exists()
                           else Path(tempfile.gettempdir()) / "quest_work"))

SOURCES = PROJECT / "sources"
DATA = PROJECT / "data"
RUNS = PROJECT / "runs"


def ensure():
    for p in (WORK, SOURCES, DATA, RUNS):
        p.mkdir(parents=True, exist_ok=True)
