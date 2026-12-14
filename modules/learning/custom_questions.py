import random
import string

from modules.learning.base import LearningModule, LearningQuestion


class CustomQuestions(LearningModule):
    def __init__(self, topic, settings):
        super().__init__(topic, settings)
        self.question_format = settings.get("Question format")
        data = settings.get("data")
        if not isinstance(self.question_format, str) or not self.question_format.strip():
            raise ValueError("CustomQuestions requires a nonempty 'Question format'.")
        if not isinstance(data, list) or not data:
            raise ValueError("CustomQuestions requires a nonempty 'data' list.")

        fields = set()
        try:
            for _, field, format_spec, conversion in string.Formatter().parse(self.question_format):
                if field is not None:
                    if not field.isidentifier() or format_spec or conversion:
                        raise ValueError("Question format placeholders must be simple field names.")
                    fields.add(field)
        except ValueError as error:
            raise ValueError("Invalid Question format: {}".format(error)) from error
        if not fields:
            raise ValueError("Question format must contain at least one field placeholder.")

        self.questions = []
        answer_field = None
        for index, row in enumerate(data, 1):
            if not isinstance(row, dict):
                raise ValueError("CustomQuestions data item {} must be an object.".format(index))
            if not fields.issubset(row):
                raise ValueError("CustomQuestions data item {} is missing a question field.".format(index))
            remaining = set(row) - fields
            if len(remaining) != 1:
                raise ValueError(
                    "CustomQuestions data item {} must have exactly one answer field.".format(index)
                )
            row_answer_field = next(iter(remaining))
            if answer_field is not None and row_answer_field != answer_field:
                raise ValueError("CustomQuestions data items must use the same answer field.")
            answer_field = row_answer_field
            if any(not isinstance(row[field], str) or not row[field].strip()
                   for field in fields | remaining):
                raise ValueError("CustomQuestions data fields must be nonempty strings.")
            self.questions.append((self.question_format.format_map(row), row[answer_field].strip()))

        self.answers = []
        seen_answers = set()
        for _, answer in self.questions:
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
        prompt, answer = self.questions[self.last_index]
        distractors = [item for item in self.answers if item.casefold() != answer.casefold()]
        choices = random.sample(distractors, min(3, len(distractors))) + [answer]
        random.shuffle(choices)
        return LearningQuestion(prompt, answer, choices)
