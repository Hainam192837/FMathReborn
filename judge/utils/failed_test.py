"""Shows somebody whose solution was wrong one test that failed, next to what the program printed for it."""

import re
from dataclasses import dataclass
from typing import Optional

from judge.utils.problem_data import get_numbered_tests, open_archive, read_test

# How much of the output the judge keeps, unless the problem says something else (in bytes)
OUTPUT_KEPT = 128
# With these there is one right answer, compared word by word. The others accept more than what stands in the file.
WORD_BY_WORD = ("", "standard", "rstripped", "linecount", "identical")

WORD = re.compile(r"\S+")


@dataclass
class FailedTest:
    number: int
    is_first: bool
    status: str
    feedback: str
    input: str
    answer: str
    output: str
    output_is_cut: bool
    one_answer: bool
    # (start, end) of what is wrong in the output and of what should have been there
    wrong: Optional[tuple] = None
    wanted: Optional[tuple] = None


def words_by_line(text):
    """Blank lines do not count, just as for the judge."""
    lines = []
    start = 0
    for line in text.split("\n"):
        words = [(start + word.start(), start + word.end()) for word in WORD.finditer(line)]
        if words:
            lines.append(words)
        start += len(line) + 1
    return lines


def find_difference(output, answer, output_is_cut):
    """Where the two first differ, as (start, end) in the output and in the answer. None where one has nothing there."""
    printed, wanted = words_by_line(output), words_by_line(answer)
    for number in range(max(len(printed), len(wanted))):
        if number >= len(printed):
            line = wanted[number]
            return (None, None) if output_is_cut else (None, (line[0][0], line[-1][1]))
        if number >= len(wanted):
            line = printed[number]
            return (line[0][0], line[-1][1]), None
        ours, theirs = printed[number], wanted[number]
        for place in range(max(len(ours), len(theirs))):
            goes_on = output_is_cut and number == len(printed) - 1 and place >= len(ours) - 1
            if place >= len(ours):
                return (None, None) if goes_on else (None, theirs[place])
            if place >= len(theirs):
                return ours[place], None
            word, right = output[slice(*ours[place])], answer[slice(*theirs[place])]
            if word != right and not (goes_on and right.startswith(word)):
                return ours[place], theirs[place]
    return None, None


def get_failed_test(submission, cases):
    """
    The first of the failed cases whose test is short enough to be read, None if there is none. Whether this person may
    see it at all has to be checked before.
    """
    problem = submission.problem
    failed = [case for case in cases if case.status not in ("AC", "SC")]
    if not failed or submission.is_pretested:
        return None

    tests = get_numbered_tests(problem)
    with open_archive(problem) as archive:
        if archive is None:
            return None
        for place, case in enumerate(failed):
            test = tests.get(case.case)
            texts = read_test(archive, test) if test is not None else None
            if texts is None or not texts[2]:
                continue
            input, answer, _ = texts
            data = problem.data_files
            kept = next((size for size in (test.output_prefix, data.output_prefix) if size is not None), OUTPUT_KEPT)
            result = FailedTest(
                number=case.case,
                is_first=place == 0,
                status=case.status,
                feedback=case.feedback,
                input=input,
                answer=answer,
                output=case.output,
                output_is_cut=len(case.output.encode()) >= kept,
                one_answer=(test.checker or data.checker) in WORD_BY_WORD,
            )
            # Whatever a program printed before it was stopped says nothing about the mistake
            if result.one_answer and case.status == "WA":
                result.wrong, result.wanted = find_difference(result.output, answer, result.output_is_cut)
            return result
    return None
