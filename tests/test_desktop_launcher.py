from types import SimpleNamespace
import sys
import desktop_launcher as launcher


def test_embedded_window_arguments(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setitem(sys.modules, 'webview', SimpleNamespace(
        create_window=lambda *a, **kw: calls.append(('create', a, kw)),
        start=lambda **kw: calls.append(('start', kw))))
    launcher.show_window('http://127.0.0.1:8765', tmp_path / 'profile')
    assert calls[0][1][1] == 'http://127.0.0.1:8765'
    assert calls[1][1]['gui'] == 'edgechromium'
    assert (tmp_path / 'profile').is_dir()
