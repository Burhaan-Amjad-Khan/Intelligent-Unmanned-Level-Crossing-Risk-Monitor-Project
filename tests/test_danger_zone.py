import pytest

from monitoring.danger_zone import contains, ground_point, parse_zone, zone_preview

SQUARE = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]


def test_parse_zone_reads_normalized_points():
    assert parse_zone("0.1,0.2; 0.9,0.2; 0.95,0.95") == [(0.1, 0.2), (0.9, 0.2), (0.95, 0.95)]


def test_parse_zone_accepts_newlines_and_spaces():
    assert len(parse_zone("0,0\n1 0\n1,1")) == 3


def test_parse_zone_rejects_empty_input():
    with pytest.raises(ValueError, match="at least three points"):
        parse_zone("   ")


def test_parse_zone_rejects_incomplete_pair():
    with pytest.raises(ValueError, match="x,y"):
        parse_zone("0,0; 1")


def test_parse_zone_rejects_out_of_range_value():
    with pytest.raises(ValueError, match="outside the frame"):
        parse_zone("0,0; 1.4,0; 1,1")


def test_parse_zone_rejects_non_numeric_value():
    with pytest.raises(ValueError, match="non-numeric"):
        parse_zone("0,0; one,0; 1,1")


def test_parse_zone_rejects_degenerate_polygon():
    with pytest.raises(ValueError, match="enclose almost no area"):
        parse_zone("0.1,0.1; 0.2,0.1; 0.15,0.1001")


def test_ground_point_is_bottom_centre():
    assert ground_point((10, 20, 30, 80)) == (20, 80)


def test_object_inside_zone():
    assert contains((40, 40, 60, 60), SQUARE, 100, 100).inside


def test_object_outside_zone():
    assert not contains((110, 40, 130, 60), SQUARE, 100, 100).inside


def test_object_below_zone_is_outside():
    assert not contains((40, 110, 60, 140), SQUARE, 100, 100).inside


def test_invalid_frame_size_is_safe():
    assert contains((0, 0, 10, 10), SQUARE, 0, 0).inside is False


def test_preview_shape():
    assert zone_preview(SQUARE, (120, 80)).shape == (80, 120, 3)
