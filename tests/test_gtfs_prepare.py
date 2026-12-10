from zipfile import ZipFile
from src.gtfs_prepare import prepare, seconds
from src.toidi_profile import profile


def sample(tmp_path):
    path = tmp_path/'sample.zip'
    with ZipFile(path,'w') as z:
        z.writestr('routes.txt','route_id,route_long_name,route_type\n01_1,One,3\n02_1,Two,3\n')
        z.writestr('trips.txt','trip_id,route_id,service_id\nA,01_1,F\nB,01_1,F\nC,02_1,F\nD,02_1,F\n')
        z.writestr('stops.txt','stop_id,stop_name,stop_lat,stop_lon\n01_1_S1,A,21,105\n01_1_S2,B,21.01,105\n02_1_S1,C,21.02,105\n02_1_S2,D,21.03,105\n')
        z.writestr('stop_times.txt','trip_id,stop_id,stop_sequence,arrival_time,departure_time\nA,01_1_S1,1,08:00:00,08:01:00\nA,01_1_S2,3,08:06:00,08:06:00\nB,01_1_S1,1,08:10:00,08:11:00\nB,01_1_S2,3,08:18:00,08:18:00\nC,02_1_S1,1,08:00:00,08:00:00\nC,01_1_S2,2,08:05:00,08:05:00\nD,02_1_S1,1,08:00:00,08:00:00\nD,02_1_S2,2,08:05:00,08:05:00\n')
    return path


def test_am_quarantine(tmp_path):
    f,r = prepare(sample(tmp_path),'AM')
    assert r['prefix_mismatch_rows']==1
    assert r['retained_trips']==2
    assert r['removed_stop_times']==4
    assert set(f['quarantined_trips'].trip_id)=={'C','D'}
    assert f['ride_edges'].iloc[0].ride_mean_s==360
    assert f['ride_edges'].iloc[0].sample_count==2
    assert f['headways'].iloc[0].estimated_wait_s==300


def test_md_quarantine_only_bad_trip(tmp_path):
    f,r = prepare(sample(tmp_path),'MD')
    assert r['retained_trips']==3
    assert set(f['quarantined_trips'].trip_id)=={'C'}
    assert len(f['ride_edges'])==2


def test_time():
    assert seconds('25:01:02')==90062
    assert seconds('12:60:00') is None


def test_toidi_profile():
    r=profile({'stops':[[1,'A']], 'routes':[{'type':'metro','patterns':[{'stops':[1,2]}]}], 'walks':[]})
    assert r['route_types']['metro']['count']==1
    assert r['stop_examples']==[[1,'A']]


def test_empty_after_quarantine(tmp_path):
    path=tmp_path/'empty.zip'
    with ZipFile(path,'w') as z:
        z.writestr('routes.txt','route_id,route_long_name,route_type\n01_1,One,3\n')
        z.writestr('trips.txt','trip_id,route_id,service_id\nA,01_1,F\n')
        z.writestr('stops.txt','stop_id,stop_name,stop_lat,stop_lon\n01_1_S1,A,21,105\n')
        z.writestr('stop_times.txt','trip_id,stop_id,stop_sequence,arrival_time,departure_time\nA,01_1_S1,1,08:00:00,08:01:00\n')
    f,r=prepare(path,'MD')
    assert r['retained_trips']==0
    assert f['ride_edges'].empty
    assert f['quarantined_trips'].iloc[0].reasons=='fewer_than_two_stops'
