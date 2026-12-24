from ninja.errors import HttpError


class ApiProblem(HttpError):
    """
    An error with a fixed code, so that a program can react to it or say it in its own words. The answer is
    `{"detail": ..., "code": ...}` plus the extra values, for example the forbidden word that was found.
    """

    def __init__(self, status_code, code, message, **extra):
        super().__init__(status_code, message)
        self.code = code
        self.extra = extra


def answer_api_problem(request, problem):
    from judge.views.api.v3.api import api

    data = {"detail": str(problem), "code": problem.code, **problem.extra}
    return api.create_response(request, data, status=problem.status_code)
