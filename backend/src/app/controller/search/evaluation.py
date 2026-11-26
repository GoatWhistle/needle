from typing import cast

from fastapi import APIRouter, Request

from app.usecase.evaluation_reports import EvaluationRun, ListEvaluationRuns

router = APIRouter(tags=["evaluation"])


@router.get("/evaluation/runs")
def list_evaluation_runs(request: Request) -> list[EvaluationRun]:
    return cast(ListEvaluationRuns, request.app.state.evaluation_runs).execute()
