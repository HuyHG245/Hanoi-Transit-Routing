import json
import subprocess
from types import SimpleNamespace
from src import windows_location as wl

def test_windows_failure_codes(monkeypatch):
    monkeypatch.setattr(wl.sys,'platform','win32')
    monkeypatch.setattr(wl.subprocess,'CREATE_NO_WINDOW',0,raising=False)
    for code in ('denied','service_disabled','disabled','no_fix'):
        monkeypatch.setattr(wl.subprocess,'run',lambda *a,**k: SimpleNamespace(stdout=json.dumps({'code':code,'status':'NoData','permission':'Denied'}).encode()))
        result=wl.windows_location()
        assert not result['ok'] and result['code']==code and result['status']=='NoData'

def test_windows_timeout(monkeypatch):
    monkeypatch.setattr(wl.sys,'platform','win32')
    monkeypatch.setattr(wl.subprocess,'CREATE_NO_WINDOW',0,raising=False)
    def timed_out(*a,**k): raise subprocess.TimeoutExpired('powershell',14)
    monkeypatch.setattr(wl.subprocess,'run',timed_out)
    assert wl.windows_location()['code']=='timeout'


def test_modern_fallback_and_provider_order(monkeypatch):
    monkeypatch.setattr(wl.sys, 'platform', 'win32')
    calls = []
    def provider(script, name, timeout):
        calls.append(name)
        if name == 'WinRT':
            return {**wl.failure('no_fix'), 'provider': name}
        return {'ok': True, 'lat': 21.0, 'lon': 105.0, 'accuracy': 40,
                'timestamp': 100000, 'provider': name}
    monkeypatch.setattr(wl, '_run_provider', provider)
    result = wl.windows_location()
    assert calls == ['WinRT', 'System.Device']
    assert result['ok'] and result['provider'] == 'System.Device'
    assert result['attempts'][0]['code'] == 'no_fix'
    assert 'lat' not in result['attempts'][1]


def test_modern_success_and_denial_stop(monkeypatch):
    monkeypatch.setattr(wl.sys, 'platform', 'win32')
    for response in ({'ok': True}, wl.failure('denied'), wl.failure('disabled'), wl.failure('service_disabled')):
        calls = []
        def provider(script, name, timeout):
            calls.append(name)
            return {**response, 'provider': name}
        monkeypatch.setattr(wl, '_run_provider', provider)
        assert wl.windows_location()['ok'] == response['ok']
        assert calls == ['WinRT']


def test_invalid_fix_and_malformed_provider(monkeypatch):
    for raw in ([], {'code': ['not a string']}, {'lat': 100, 'lon': 105, 'accuracy': 3, 'timestamp': 100000}):
        monkeypatch.setattr(wl.subprocess, 'run', lambda *a, **kw: SimpleNamespace(stdout=json.dumps(raw).encode()))
        result = wl._run_provider('', 'WinRT', 1)
        assert not result['ok']
        assert result['code'] in ('provider_error', 'invalid_fix')


def test_bridge_local_only_and_serialized(monkeypatch, tmp_path):
    import desktop_launcher as launcher
    calls = []
    url = 'http://127.0.0.1:8766'
    window = SimpleNamespace(get_current_url=lambda: url + '/')
    def create(*a, **kw):
        calls.append(kw['js_api'])
        return window
    monkeypatch.setitem(launcher.sys.modules, 'webview', SimpleNamespace(create_window=create, start=lambda **kw: None))
    monkeypatch.setattr(launcher, 'windows_location', lambda: {'ok': True})
    launcher.show_window(url, tmp_path / 'profile')
    bridge = calls[0]
    # pywebview traverses every public member recursively; Window must remain private.
    assert {name for name in dir(bridge) if not name.startswith('_')} == {'windows_location','open_location_settings'}
    assert bridge._window is window
    assert bridge.windows_location()['ok']
    with bridge._lock:
        assert bridge.windows_location()['code'] == 'busy'
    window.get_current_url = lambda: 'https://example.org/'
    assert not bridge.windows_location()['ok']
    assert bridge.open_location_settings() is False
