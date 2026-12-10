"""Optional Windows Desktop location fallback. No IP geolocation, no writes to OS settings."""
import json, math, subprocess, sys, time
from pathlib import Path
import os

# Fixed script, not generated from user input. PowerShell uses installed .NET Framework.
SCRIPT = r'''$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Device
$w = New-Object System.Device.Location.GeoCoordinateWatcher
try {
  if (-not $w.TryStart($false, [TimeSpan]::FromSeconds(5))) { throw ('Location: ' + $w.Status + '; Permission: ' + $w.Permission) }
  $until = [DateTime]::UtcNow.AddSeconds(2)
  while ($w.Position.Location.IsUnknown -and [DateTime]::UtcNow -lt $until) { Start-Sleep -Milliseconds 200 }
  $p = $w.Position
  if ($p.Location.IsUnknown) { throw 'Windows location unavailable' }
  [pscustomobject]@{lat=$p.Location.Latitude;lon=$p.Location.Longitude;accuracy=$p.Location.HorizontalAccuracy;timestamp=$p.Timestamp.ToUnixTimeMilliseconds()} | ConvertTo-Json -Compress
} finally { $w.Stop(); $w.Dispose() }
'''

def validated_fix(raw, now=None):
    now=time.time()*1000 if now is None else now
    try:
        lat,lon,accuracy,stamp=(float(raw[k]) for k in ('lat','lon','accuracy','timestamp'))
        if not all(map(math.isfinite,(lat,lon,accuracy,stamp))) or not (-90<=lat<=90 and -180<=lon<=180 and accuracy>=0 and -5000<=now-stamp<=60000):raise ValueError()
        return {'ok':True,'lat':lat,'lon':lon,'accuracy':accuracy,'timestamp':stamp}
    except (KeyError,TypeError,ValueError,OverflowError):return {'ok':False,'message':'Windows không trả về tọa độ mới và hợp lệ.'}

def windows_location():
    if sys.platform!='win32':return {'ok':False,'message':'Chức năng chỉ hỗ trợ Windows.'}
    exe=Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32/WindowsPowerShell/v1.0/powershell.exe'
    try:
        result=subprocess.run([str(exe),'-NoProfile','-NonInteractive','-Command',SCRIPT],capture_output=True,timeout=10,creationflags=subprocess.CREATE_NO_WINDOW,check=True)
        return validated_fix(json.loads(result.stdout.decode('utf-8-sig')))
    except subprocess.TimeoutExpired:return {'ok':False,'message':'Windows Location quá thời gian. Kiểm tra quyền và dịch vụ định vị.'}
    except (OSError,ValueError,subprocess.SubprocessError):return {'ok':False,'message':'Windows Location không khả dụng. Kiểm tra Location services, quyền desktop và Geolocation Service.'}
