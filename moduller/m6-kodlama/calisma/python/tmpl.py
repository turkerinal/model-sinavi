"""A small template language. See the task description for the full specification."""


class TemplateError(Exception):
    pass


def render(template: str, context: dict) -> str:
    raise NotImplementedError
