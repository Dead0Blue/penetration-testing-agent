from types import SimpleNamespace

from main import _load_targets


def test_load_targets_from_cli_only(tmp_path) -> None:
    args = SimpleNamespace(
        target=["a.example.com"],
        targets_file=None,
        _cfg_targets=[],
        allow_private=False,
    )
    targets = _load_targets(args)
    assert targets == ["a.example.com"]

