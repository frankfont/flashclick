import random

from modules.learning.base import LearningModule, LearningQuestion


class Math(LearningModule):
    def next_question(self):
        if self.topic == "add":
            left = random.randint(1, 99)
            right = random.randint(1, 99)
            prompt = "{} + {} = ?".format(left, right)
            answer = left + right
        elif self.topic == "subtract":
            left = random.randint(1, 99)
            right = random.randint(1, left)
            prompt = "{} - {} = ?".format(left, right)
            answer = left - right
        elif self.topic == "multiply":
            left = random.randint(2, 12)
            right = random.randint(2, 12)
            prompt = "{} * {} = ?".format(left, right)
            answer = left * right
        elif self.topic == "divide":
            divisor = random.randint(2, 12)
            answer = random.randint(2, 12)
            prompt = "{} / {} = ?".format(divisor * answer, divisor)
        elif self.topic == "percent":
            percentage = random.choice((5, 10, 20, 25, 50, 75))
            number = random.randint(1, 10) * 20
            prompt = "{}% of {} = ?".format(percentage, number)
            answer = percentage * number // 100
        else:
            raise ValueError("Unsupported math topic: {}".format(self.topic))

        answer = str(answer)
        choices = self._make_choices(int(answer))
        return LearningQuestion(prompt, answer, choices)

    @staticmethod
    def _make_choices(answer):
        distractors = set()
        offsets = (1, -1, 2, -2, 3, -3, 5, -5, 10, -10)
        while len(distractors) < 3:
            distractors.add(str(answer + random.choice(offsets)))
        choices = list(distractors)
        choices.append(str(answer))
        random.shuffle(choices)
        return choices
