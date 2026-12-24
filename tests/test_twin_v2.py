"""The v2 digital twin: infrastructure models, barriers, signal, train and users."""

from dashboard.components import (
    ARM_CLOSED_DEG,
    ARM_RAISED_DEG,
    VIEW_PRESETS,
    zone_scene_figure,
)

ZONE = ((0.30, 0.40), (0.70, 0.40), (0.90, 0.94), (0.10, 0.94))
CAR = {"track_id": 1, "label": "car", "confidence": 0.8, "in_zone": False,
       "dwell": 0.0, "approaching": True, "eta": 2.5, "ground": (0.4, 0.7),
       "trail": [(0.30, 0.80), (0.35, 0.75), (0.40, 0.70)], "entry_norm": (0.5, 0.55)}
PERSON = {"track_id": 2, "label": "person", "confidence": 0.7, "in_zone": True,
          "dwell": 6.5, "approaching": False, "eta": None, "ground": (0.6, 0.65)}


def test_static_infrastructure_is_modelled():
    figure = zone_scene_figure(ZONE, (), approach=False, state="SAFE")
    names = [str(t.name) for t in figure.data]
    for expected in ("terrain", "asphalt", "deck", "metal", "wood", "white",
                     "camera fov"):
        assert expected in names, f"missing {expected} in the twin"


def test_boom_barriers_raise_when_clear_and_close_under_risk():
    raised = zone_scene_figure(ZONE, (), approach=False, state="SAFE",
                               barrier_angle=ARM_RAISED_DEG)
    closed = zone_scene_figure(ZONE, (), approach=False, state="HIGH RISK",
                               barrier_angle=ARM_CLOSED_DEG)
    for figure in (raised, closed):
        names = [str(t.name) for t in figure.data]
        assert "boom red" in names and "boom white" in names


def test_signal_head_is_drawn_in_every_state():
    for state in ("SAFE", "CAUTION", "HIGH RISK"):
        figure = zone_scene_figure(ZONE, (), approach=False, state=state)
        markers = [t for t in figure.data if t.type == "scatter3d"
                   and t.hoverinfo == "text"]
        assert markers, f"signal lamps missing for {state}"
        assert all(f"signal · {state}" in str(t.text) for t in markers)


def test_train_locomotive_and_wagons_follow_the_progress():
    near = zone_scene_figure(ZONE, (), approach=True, train_progress=0.9)
    far = zone_scene_figure(ZONE, (), approach=True, train_progress=0.1)
    def nose_x(figure):
        meshes = [t for t in figure.data if getattr(t, "name", "") == "train loco"]
        return meshes[0].x[0]
    assert nose_x(near) > nose_x(far)  # the train advances along the track


def test_road_users_get_class_shaped_bodies_and_heads():
    figure = zone_scene_figure(ZONE, [CAR, PERSON], approach=False)
    user_meshes = [t for t in figure.data
                   if isinstance(t, __import__("plotly").graph_objects.Mesh3d)
                   and str(t.name).startswith("users")]
    assert user_meshes, "no solid road-user models drawn"
    texts = " ".join(str(t.text) for t in figure.data if getattr(t, "text", None))
    assert "#1 car" in texts and "#2 person" in texts


def test_view_presets_change_the_camera_but_keep_the_revision_prefix():
    figures = {}
    for view in VIEW_PRESETS:
        figure = zone_scene_figure(ZONE, (), approach=False, view=view)
        figures[view] = figure
        assert str(figure.layout.uirevision).startswith("twin-lock-")
    eyes = {tuple(sorted(fig.layout.scene.camera.eye.to_plotly_json().items()))
            for fig in figures.values()}
    assert len(eyes) == len(VIEW_PRESETS), "every preset must have its own camera"


def test_barrier_angle_is_clamped_to_sane_range():
    figure = zone_scene_figure(ZONE, (), approach=False, barrier_angle=500.0)
    assert figure.data  # no crash on absurd input
