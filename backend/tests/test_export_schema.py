from app.export_schema import SCHEMA_FILE, schema_text


def test_the_frontend_has_the_latest_schema():
    """If this fails, run the two commands in the README under "Changing the API"."""
    assert SCHEMA_FILE.read_text(encoding="utf-8") == schema_text()
