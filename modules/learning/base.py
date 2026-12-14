from abc import ABC, abstractmethod


class LearningQuestion:
    def __init__(self, prompt, answer, choices=(), explanation=""):
        self.prompt = str(prompt)
        self.answer = str(answer)
        self.choices = tuple(str(choice) for choice in choices)
        self.explanation = str(explanation)


class LearningModule(ABC):
    def __init__(self, topic, settings):
        self.topic = topic
        self.settings = dict(settings)

    @abstractmethod
    def next_question(self):
        """Return the next LearningQuestion for this module's topic."""
        raise NotImplementedError
