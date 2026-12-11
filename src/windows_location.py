"""Optional Windows Desktop location fallback. No IP geolocation, no writes to OS settings."""
import json, math, subprocess, sys, time
from pathlib import Path
import os

# Fixed script, not generated from user input. PowerShell uses installed .NET Framework.
SCRIPT = r'''$ErrorActionPreference = 'Stop'
function Reply($code, $status, $permission) {
  [pscustomobject]@{code=$code;status=[string]$status;permission=[string]$permission} | ConvertTo-Json -Compress
}
$svc = Get-Service -Name lfsvc -ErrorAction SilentlyContinue
if ($svc -and $svc.StartType -eq 'Disabled') { Reply 'service_disabled' $svc.Status ''; return }
Add-Type -AssemblyName System.Device
$w = New-Object System.Device.Location.GeoCoordinateWatcher ([System.Device.Location.GeoPositionAccuracy]::High)
try {
  $w.Start($false)
  $until = [DateTime]::UtcNow.AddSeconds(9)
  do {
    $p = $w.Position
    if ($w.Permission -eq 'Denied') { Reply 'denied' $w.Status $w.Permission; return }
    if ($w.Status -eq 'Disabled') { Reply 'disabled' $w.Status $w.Permission; return }
    if ($p -and $p.Location -and -not $p.Location.IsUnknown -and
        -not [double]::IsNaN($p.Location.HorizontalAccuracy) -and
        -not [double]::IsInfinity($p.Location.HorizontalAccuracy) -and
        $p.Location.HorizontalAccuracy -ge 0 -and
        ([DateTimeOffset]::UtcNow - $p.Timestamp).TotalSeconds -le 60) {
      [pscustomobject]@{lat=$p.Location.Latitude;lon=$p.Location.Longitude;accuracy=$p.Location.HorizontalAccuracy;timestamp=$p.Timestamp.ToUnixTimeMilliseconds()} | ConvertTo-Json -Compress
      return
    }
    Start-Sleep -Milliseconds 250
  } while ([DateTime]::UtcNow -lt $until)
  Reply 'no_fix' $w.Status $w.Permission
} finally { $w.Stop(); $w.Dispose() }
'''

# WinRT is independent of the legacy System.Device watcher. The OS controls
# consent; do not set a default position, permit obfuscated fallback or modify permissions.
WINRT_SCRIPT = r'''$ErrorActionPreference = 'Stop'
function Reply($code, $status, $permission) {
  [pscustomobject]@{code=$code;status=[string]$status;permission=[string]$permission} | ConvertTo-Json -Compress
}
$svc = Get-Service -Name lfsvc -ErrorAction SilentlyContinue
if ($svc -and $svc.StartType -eq 'Disabled') { Reply 'service_disabled' $svc.Status ''; return }
$g = $null
$op = $null
try {
  Add-Type -AssemblyName System.Runtime.WindowsRuntime
  $null = [Windows.Devices.Geolocation.Geolocator,Windows.Devices.Geolocation,ContentType=WindowsRuntime]
  $type = [Windows.Devices.Geolocation.Geoposition,Windows.Devices.Geolocation,ContentType=WindowsRuntime]
  $g = New-Object Windows.Devices.Geolocation.Geolocator
  $g.DesiredAccuracy = 'Default'
  $op = $g.GetGeopositionAsync([TimeSpan]::FromSeconds(30), [TimeSpan]::FromSeconds(12))
  $asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.IsGenericMethodDefinition -and
    $_.GetGenericArguments().Count -eq 1 -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
  } | Select-Object -First 1
  if (-not $asTask) { throw 'WinRT task adapter missing' }
  $task = $asTask.MakeGenericMethod($type).Invoke($null, @($op))
  if (-not $task.Wait(13000)) { Reply 'timeout' $g.LocationStatus ''; return }
  $p = $task.Result.Coordinate
  if (-not $p -or -not $p.Point) { Reply 'no_fix' $g.LocationStatus ''; return }
  # Never accept configured default positions or explicitly obfuscated coordinates.
  if ([string]$p.PositionSource -in @('Default','Obfuscated')) { Reply 'no_fix' $g.LocationStatus ''; return }
  [pscustomobject]@{lat=$p.Point.Position.Latitude;lon=$p.Point.Position.Longitude;accuracy=$p.Accuracy;timestamp=$p.Timestamp.ToUnixTimeMilliseconds()} | ConvertTo-Json -Compress
} catch {
  $status = if ($g) { [string]$g.LocationStatus } else { '' }
  $ex = $_.Exception
  $denied = $false
  while ($ex) {
    if ($ex -is [System.UnauthorizedAccessException] -or $ex.HResult -eq -2147024891) { $denied = $true; break }
    $ex = $ex.InnerException
  }
  if ($denied) { Reply 'denied' $status 'Denied' }
  elseif ($status -eq 'Disabled') { Reply 'disabled' $status '' }
  elseif ($status -in @('NoData','Initializing','NotAvailable')) { Reply 'no_fix' $status '' }
  else { Reply 'provider_error' $status '' }
} finally {
  if ($op -and $op.Status -eq 'Started') { try { $op.Cancel() } catch {} }
}
'''

MESSAGES = {
    'service_disabled': 'Geolocation Service (lfsvc) đang bị vô hiệu hóa.',
    'denied': 'Windows từ chối quyền vị trí. Kiểm tra quyền Location của ứng dụng desktop.',
    'disabled': 'Windows Location đang bị tắt hoặc không khả dụng. Kiểm tra Settings > Privacy & security > Location.',
    'no_fix': 'Windows chưa trả về tọa độ hợp lệ. Kiểm tra Wi-Fi, quyền Location và thử lại.',
    'timeout': 'Windows Location quá thời gian. Không nhận được tọa độ.',
    'provider_error': 'Không gọi được dịch vụ định vị Windows.',
    'unsupported': 'Chức năng chỉ hỗ trợ Windows.',
    'invalid_fix': 'Windows không trả về tọa độ mới và hợp lệ.',
    'busy': 'Windows đang xử lý yêu cầu trước. Hãy thử lại sau vài giây.',
}

def failure(code, raw=None):
    raw = raw or {}
    result = {'ok':False,'code':code,'message':MESSAGES.get(code,MESSAGES['provider_error'])}
    for name in ('status','permission'):
        value = raw.get(name)
        if isinstance(value,str) and value.isascii() and value.isalnum() and len(value)<32:
            result[name] = value
    return result

def validated_fix(raw, now=None):
    now=time.time()*1000 if now is None else now
    try:
        lat,lon,accuracy,stamp=(float(raw[k]) for k in ('lat','lon','accuracy','timestamp'))
        if not all(map(math.isfinite,(lat,lon,accuracy,stamp))) or not (-90<=lat<=90 and -180<=lon<=180 and accuracy>=0 and -5000<=now-stamp<=60000):raise ValueError()
        return {'ok':True,'lat':lat,'lon':lon,'accuracy':accuracy,'timestamp':stamp}
    except (KeyError,TypeError,ValueError,OverflowError):return failure('invalid_fix')

def _run_provider(script, provider, timeout):
    exe = Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32/WindowsPowerShell/v1.0/powershell.exe'
    try:
        result = subprocess.run([str(exe),'-NoProfile','-NonInteractive','-STA','-Command',script],capture_output=True,timeout=timeout,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),check=True)
        raw = json.loads(result.stdout.decode('utf-8-sig'))
        if not isinstance(raw,dict): result = failure('provider_error')
        elif 'code' in raw: result = failure(raw['code'] if isinstance(raw['code'],str) and raw['code'] in MESSAGES else 'provider_error',raw)
        else: result = validated_fix(raw)
    except subprocess.TimeoutExpired: result = failure('timeout')
    except (OSError,ValueError,subprocess.SubprocessError): result = failure('provider_error')
    return {**result,'provider':provider}


def windows_location():
    if sys.platform != 'win32': return failure('unsupported')
    attempts = []
    for script, provider, timeout in ((WINRT_SCRIPT,'WinRT',17),(SCRIPT,'System.Device',14)):
        result = _run_provider(script,provider,timeout)
        attempts.append({k:result[k] for k in ('provider','code','status','permission') if k in result})
        if result['ok'] or result.get('code') in ('denied','disabled','service_disabled'):
            break
    return {**result,'attempts':attempts}


if __name__ == '__main__':
    # Diagnostics are opt-in and never print coordinates.
    result = windows_location()
    print(json.dumps({k:v for k,v in result.items() if k not in ('lat','lon','timestamp')},ensure_ascii=True,indent=2))
