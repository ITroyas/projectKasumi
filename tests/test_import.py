from pathlib import Path

import kasumi


def test_import_local_package():
    expected = Path(__file__).resolve().parents[1] / "kasumi" / "__init__.py"
    assert Path(kasumi.__file__).resolve() == expected
