import runpy
from pathlib import Path

import pytest

from marketintel import config

SCHEDULE = Path(__file__).parent.parent / "dags" / "marketintel_daily.py"


def test_the_schedule_runs_the_four_steps_in_order(monkeypatch, tmp_path):
    monkeypatch.setenv("AIRFLOW_HOME", str(tmp_path))
    pytest.importorskip("airflow.sdk", reason="needs: uv sync --all-extras")
    dag = runpy.run_path(str(SCHEDULE))["marketintel_daily"]()
    order = [task.task_id for task in dag.topological_sort()]
    assert order == ["fetch", "load", "build", "draw"]
    assert dag.get_task("load").upstream_task_ids == {"fetch"}
    assert dag.get_task("fetch").op_kwargs_expand_input.value == {"symbol": config.SYMBOLS}
