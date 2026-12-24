from judge.jinja2 import registry
from judge.themes import get_active_theme


@registry.function
def active_theme():
    """For emails, which are rendered without a request. Pages use ``site_theme`` from the context instead."""
    return get_active_theme()
