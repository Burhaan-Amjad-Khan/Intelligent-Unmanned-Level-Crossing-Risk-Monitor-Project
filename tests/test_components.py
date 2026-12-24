"""Tests for the dashboard component builders (3D twin, pipeline, trends)."""

import plotly.graph_objects as go
import pytest

from dashboard.components import (
    _depth,
    _lat,
    pipeline_flow,
    zone_scene_figure,
)

ZONE = ((0.30, 0.40), (0.70, 0.40), (0.90, 0.94), (0.10, 0.94))

OBJECTS = [
    {"track_id": 1, "label": "car", "confidence": 0.81, "in_zone": True,
     "dwell": 2.0, "approaching": False, "eta": None, "ground": (0.55, 0.60)},
    {"track_id": 2, "label": "person", "confidence": 0.66, "in_zone": False,
     "dwell": 0.0, "approaching": True, "eta": 3.2, "ground": (0.30, 0.75)},
]

ADVANCED_OBJECTS = [
    {"track_id": 1, "label": "car", "confidence": 0.8, "in_zone": False,
     "dwell": 0.0, "approaching": True, "eta": 2.5, "ground": (0.40, 0.70),
     "trail": [(0.30, 0.80), (0.35, 0.75), (0.40, 0.70)],
     "entry_norm": (0.50, 0.55)},
    {"track_id": 2, "label": "person", "confidence": 0.7, "in_zone": True,
     "dwell": 6.5, "approaching": False, "eta": None, "ground": (0.60, 0.65),
     "trail": [(0.55, 0.60), (0.60, 0.65)], "entry_norm": None},
]


def test_coordinate_mapping_spans_the_road():
    assert _lat(0.5) == pytest.approx(0.0)
    assert _lat(1.0) > 0 and _lat(0.0) < 0
    assert _depth(0.0) > _depth(1.0)  # y=0 is far, y=1 is near the camera


def test_zone_scene_figure_builds_with_objects():
    figure = zone_scene_figure(ZONE, OBJECTS, approach=False)
    assert isinstance(figure, go.Figure)
    assert len(figure.data) >= 6          # road, terrain, grid, rails, sleepers, zone, users
    texts = [trace.text for trace in figure.data if getattr(trace, "text", None)]
    joined = " ".join(str(t) for t in texts)
    assert "#1 car" in joined and "ETA 3.2s" in joined


def test_zone_scene_figure_marks_train_inbound():
    figure = zone_scene_figure(ZONE, (), approach=True)
    texts = [trace.text for trace in figure.data if getattr(trace, "text", None)]
    assert any("INBOUND TRAIN" in str(t) for t in texts)


def test_zone_scene_figure_survives_degenerate_zone_and_objectless_scene():
    figure = zone_scene_figure((), (), approach=False)
    assert isinstance(figure, go.Figure)
    assert len(figure.data) >= 4


def test_objects_without_ground_points_are_skipped():
    objects = [{"track_id": 9, "label": "car", "confidence": 0.5, "in_zone": False,
                "dwell": 0.0, "approaching": False, "eta": None}]  # no ground
    figure = zone_scene_figure(ZONE, objects, approach=False)
    text = [trace.text for trace in figure.data if getattr(trace, "text", None)]
    assert all("#9" not in str(t) for t in text)


def test_pipeline_flow_lists_every_stage():
    html = pipeline_flow()
    for stage in ("Frame in", "YOLO11n detect", "IoU tracker", "Zone test",
                  "Trajectory ETA", "Risk engine", "Outputs"):
        assert stage in html


def test_zone_scene_locks_the_camera_across_refreshes():
    figure = zone_scene_figure(ZONE, (), approach=False)
    assert figure.layout.uirevision == "twin-lock-Orbit"  # default preset


def test_zone_scene_draws_trails_forecast_rays_and_zone_walls():
    figure = zone_scene_figure(ZONE, ADVANCED_OBJECTS, approach=False)
    texts = " ".join(str(t.text) for t in figure.data if getattr(t, "text", None))
    assert "in zone" in texts                      # dwell label on the zone occupant
    mesh_names = [t.name for t in figure.data if isinstance(t, go.Mesh3d)]
    assert "zone walls" in mesh_names and "camera fov" in mesh_names
    # Trail polyline: one hoverable path trace per tracked object.
    trails = [t for t in figure.data if t.type == "scatter3d"
              and t.hovertemplate and "recent path" in str(t.hovertemplate)]
    assert len(trails) == 1, "trail paths merge into one hoverable trace"
    # Dashed forecast ray with an ETA annotation.
    dashes = [t for t in figure.data if t.type == "scatter3d"
              and t.line is not None and t.line.dash == "dash"]
    assert dashes and any("ETA 2.5s" in str(t.text) for t in dashes)


def test_train_silhouette_is_drawn_when_the_feed_is_active():
    figure = zone_scene_figure(ZONE, (), approach=True)
    meshes = [t for t in figure.data if isinstance(t, go.Mesh3d)]
    assert any(str(t.name).startswith("train") for t in meshes)
    texts = " ".join(str(t.text) for t in figure.data if getattr(t, "text", None))
    assert "schematic" in texts  # honest labelling: feed carries on/off, not distance
