from src.timbus_extract import FARE, HEADWAY


def test_fare_pattern():
    assert FARE.findall('Giá vé 10000đ/lượt') == ['10000']
    assert FARE.findall('Giá vé 0đ/lượt') == ['0']


def test_headway_pattern():
    assert HEADWAY.findall('11-13-15-20 phút/chuyến') == ['11-13-15-20']
    assert HEADWAY.findall('20 - 25 phút/lượt') == ['20 - 25']
