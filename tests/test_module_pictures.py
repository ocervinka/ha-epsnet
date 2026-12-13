"""The drawings of the module types in the editor page's script and in the README."""

from xml.etree import ElementTree

from tools import module_pictures


def test_the_page_holds_the_drawings_as_the_tool_draws_them():
    """A drawing is changed in the tool and written from it, never by hand in the script."""
    text = module_pictures.SCRIPT.read_text(encoding="utf-8")
    start, end = module_pictures.in_script(text)
    assert text[start:end] == module_pictures.block()


def test_the_files_the_readme_shows_are_as_the_tool_draws_them():
    files = {path.name: path.read_text(encoding="utf-8") for path in module_pictures.DOCUMENTS.glob("*.svg")}
    assert files == module_pictures.documents()
    for name, markup in files.items():  # a file is read strictly, unlike a drawing inside a page
        assert ElementTree.fromstring(markup).tag.endswith("svg"), name


def test_each_readme_shows_every_drawing():
    root = module_pictures.DOCUMENTS.parent.parent
    for readme in ("README.md", "README.cs.md"):
        text = (root / readme).read_text(encoding="utf-8")
        for name in module_pictures.documents():
            assert f"](docs/modules/{name})" in text, (readme, name)
