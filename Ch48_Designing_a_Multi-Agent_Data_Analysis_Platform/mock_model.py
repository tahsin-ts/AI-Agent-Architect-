# MOCK model for the scenario: no language model runs. For each question it returns the SQL
# (and answer contract) a model wrote on each attempt, scripted in questions.py, and it records
# every prompt it was sent, so the run measures the guard, the validator and the loop.
class ScriptedModel:
    def __init__(self, candidates):
        self.candidates, self.prompts = candidates, []
    def generate(self, question, feedback=None):
        prompt = question if feedback is None else f"{question}\nPrevious attempt failed: {feedback}"
        self.prompts.append(prompt)
        return self.candidates[min(len(self.prompts), len(self.candidates)) - 1]
