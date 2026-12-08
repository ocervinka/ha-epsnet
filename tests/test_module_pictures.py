"""The drawings of the module types in the editor page's script."""

from tools import module_pictures


def test_the_page_holds_the_drawings_as_the_tool_draws_them():
    """A drawing is changed in the tool and written from it, never by hand in the script."""
    text = module_pictures.SCRIPT.read_text(encoding="utf-8")
    start, end = module_pictures.in_script(text)
    assert text[start:end] == module_pictures.block()
