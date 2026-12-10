from zipfile import ZipFile
from src.data_prep import audit_gtfs, audit_all, gtfs_seconds

def test_gtfs_time():
    assert gtfs_seconds('25:01:02') == 90062
    assert gtfs_seconds('12:60:00') is None
    assert gtfs_seconds('') is None

def test_missing_files(tmp_path):
    assert all(x['status']=='missing' for x in audit_all(tmp_path).values())

def test_gtfs_audit(tmp_path):
    path = tmp_path/'sample.zip'
    with ZipFile(path,'w') as z:
        z.writestr('routes.txt','route_id\n01_1\n')
        z.writestr('trips.txt','trip_id,route_id\nT1,01_1\n')
        z.writestr('stops.txt','stop_id,stop_lat,stop_lon\n01_1_S1,21,105\n02_1_S2,21.1,105.1\n')
        z.writestr('stop_times.txt','trip_id,stop_id,stop_sequence,arrival_time\nT1,01_1_S1,1,08:00:00\nT1,02_1_S2,2,08:05:00\n')
    report = audit_gtfs(path)
    assert report['prefix_mismatch_rows']==1
    assert report['stop_times_unknown_stop']==0
    assert report['prefix_mismatch_rate_pct_all_rows']==50
