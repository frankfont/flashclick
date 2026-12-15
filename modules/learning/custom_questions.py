import random
import re
import string

from modules.learning.base import LearningModule, LearningQuestion


def _template_fields(template, label, require_fields=False):
    if not isinstance(template, str) or not template.strip():
        raise ValueError("{} must be a nonempty string.".format(label))
    fields = set()
    try:
        for _, field, format_spec, conversion in string.Formatter().parse(template):
            if field is not None:
                if not field.isidentifier() or format_spec or conversion:
                    raise ValueError("placeholders must be simple field names")
                fields.add(field)
    except ValueError as error:
        raise ValueError("Invalid {}: {}".format(label, error)) from error
    if require_fields and not fields:
        raise ValueError("{} must contain at least one field placeholder.".format(label))
    return fields


class CustomQuestions(LearningModule):
    def __init__(self, topic, settings):
        super().__init__(topic, settings)
        self.question_format = settings.get("Question format")
        data = settings.get("data")
        question_fields = _template_fields(self.question_format, "Question format", True)
        if not isinstance(data, list) or not data:
            raise ValueError("CustomQuestions requires a nonempty 'data' list.")

        answer_template = settings.get("answer")
        answer_fields = (
            _template_fields(answer_template, "answer")
            if "answer" in settings else set()
        )
        trick_template = settings.get("trick_answers")
        trick_field = None
        if "trick_answers" in settings:
            match = (re.fullmatch(r"\{([^\W\d]\w*)\}", trick_template)
                     if isinstance(trick_template, str) else None)
            if match is None:
                raise ValueError("trick_answers must be a single field placeholder.")
            trick_field = match.group(1)

        self.difficulty = settings.get("difficulty", "low")
        if self.difficulty not in ("low", "high"):
            raise ValueError("difficulty must be 'low' or 'high'.")

        self.questions = []
        answer_field = None
        for index, row in enumerate(data, 1):
            if not isinstance(row, dict):
                raise ValueError("CustomQuestions data item {} must be an object.".format(index))
            required_fields = question_fields | answer_fields
            if not required_fields.issubset(row):
                raise ValueError("CustomQuestions data item {} is missing a template field.".format(index))
            if answer_template is None:
                remaining = set(row) - question_fields
                if trick_field:
                    remaining.discard(trick_field)
                if len(remaining) != 1:
                    raise ValueError(
                        "CustomQuestions data item {} must have exactly one answer field.".format(index)
                    )
                row_answer_field = next(iter(remaining))
                if answer_field is not None and row_answer_field != answer_field:
                    raise ValueError("CustomQuestions data items must use the same answer field.")
                answer_field = row_answer_field
                required_fields.add(answer_field)
            if any(not isinstance(row[field], str) or not row[field].strip()
                   for field in required_fields):
                raise ValueError("CustomQuestions data fields must be nonempty strings.")
            answer = (row[answer_field] if answer_template is None
                      else answer_template.format_map(row)).strip()
            if not answer:
                raise ValueError("CustomQuestions data item {} has an empty answer.".format(index))
            tricks = row.get(trick_field, []) if trick_field else []
            if not isinstance(tricks, list) or any(
                    not isinstance(item, str) or not item.strip() for item in tricks):
                raise ValueError(
                    "CustomQuestions data item {} trick answers must be a list of nonempty strings."
                    .format(index)
                )
            unique_tricks = []
            seen_tricks = {answer.casefold()}
            for item in tricks:
                item = item.strip()
                if item.casefold() not in seen_tricks:
                    seen_tricks.add(item.casefold())
                    unique_tricks.append(item)
            self.questions.append((self.question_format.format_map(row), answer, unique_tricks))

        self.has_trick_answers = any(tricks for _, _, tricks in self.questions)
        self.answers = []
        seen_answers = set()
        for _, answer, _ in self.questions:
            if answer.casefold() not in seen_answers:
                self.answers.append(answer)
                seen_answers.add(answer.casefold())
        self.remaining = []
        self.last_index = None

    def next_question(self):
        if not self.remaining:
            self.remaining = list(range(len(self.questions)))
            random.shuffle(self.remaining)
            if len(self.remaining) > 1 and self.remaining[-1] == self.last_index:
                self.remaining[-1], self.remaining[0] = self.remaining[0], self.remaining[-1]
        self.last_index = self.remaining.pop()
        prompt, answer, tricks = self.questions[self.last_index]
        selected = (random.sample(tricks, min(3, len(tricks)))
                    if self.difficulty == "high" else [])
        excluded = {answer.casefold()} | {item.casefold() for item in tricks}
        distractors = [item for item in self.answers if item.casefold() not in excluded]
        selected.extend(random.sample(distractors, min(3 - len(selected), len(distractors))))
        choices = selected + [answer]
        random.shuffle(choices)
        return LearningQuestion(prompt, answer, choices)
