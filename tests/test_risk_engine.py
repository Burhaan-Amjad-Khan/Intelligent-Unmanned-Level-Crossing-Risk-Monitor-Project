from risk_engine.risk_calculator import RiskCalculator

calculator = RiskCalculator()


def road_user(label="car", dwell=0.0, in_zone=True):
    return {"label": label, "confidence": 0.9, "in_zone": in_zone, "dwell": dwell}


def test_clear_zone_is_safe():
    result = calculator.assess([])
    assert (result.state, result.score, result.level) == ("SAFE", 0, 0)


def test_approach_only_is_caution():
    result = calculator.assess([], True, "SIMULATED FEED")
    assert (result.state, result.score) == ("CAUTION", 35)
    assert any("approach" in factor.lower() for factor in result.factors)


def test_single_road_user_in_zone_is_caution():
    result = calculator.assess([road_user()])
    assert (result.state, result.score) == ("CAUTION", 45)


def test_sustained_occupancy_escalates():
    quick = calculator.assess([road_user(dwell=1)])
    long = calculator.assess([road_user(dwell=12)])
    stalled = calculator.assess([road_user(dwell=22)])
    assert quick.score < long.score < stalled.score
    assert (quick.state, long.state, stalled.state) == ("CAUTION", "CAUTION", "HIGH RISK")


def test_approach_with_occupancy_is_high_risk():
    result = calculator.assess([road_user("person", 3)], True, "SIMULATED FEED")
    assert (result.state, result.score) == ("HIGH RISK", 95)
    assert len(result.factors) >= 3


def test_two_road_users_weigh_more_than_one():
    one = calculator.assess([road_user()])
    two = calculator.assess([road_user(), road_user("truck")])
    assert two.score > one.score


def test_vulnerable_road_user_adds_weight():
    car = calculator.assess([road_user("car", 12)])
    person = calculator.assess([road_user("person", 12)])
    assert person.score == car.score + 5


def test_object_outside_zone_does_not_raise_risk():
    assert calculator.assess([road_user(in_zone=False)]).state == "SAFE"


def approaching(label="car", eta=2.5):
    return {"label": label, "confidence": 0.9, "in_zone": False, "dwell": 0.0,
            "approaching": True, "eta": eta}


def test_single_approaching_object_lifts_score_to_caution():
    result = calculator.assess([approaching()])
    assert result.state == "CAUTION"
    assert result.score == 25
    assert any("moving towards" in factor.lower() for factor in result.factors)
    assert any("~2.5" in factor for factor in result.factors)


def test_multiple_approaching_objects_add_up_with_a_cap():
    one = calculator.assess([approaching()])
    two = calculator.assess([approaching(), approaching("truck", 4.0)])
    five = calculator.assess([approaching(f"car-{i}", 3.0 + i) for i in range(5)])
    assert two.score == one.score + 5
    assert five.score == 25 + 5 * 3  # capped at APPROACHING_MAX_OBJECTS


def test_approaching_object_inside_the_zone_does_not_double_count():
    inside_and_flagged = {"label": "car", "confidence": 0.9, "in_zone": True, "dwell": 0.0,
                          "approaching": True, "eta": 1.0}
    result = calculator.assess([inside_and_flagged])
    assert result.score == 45  # occupancy only; approaching is ignored for zone members


def test_approach_input_plus_closing_traffic_adds_the_combination_weight():
    without = calculator.assess([approaching()])
    with_input = calculator.assess([approaching()], True, "SIMULATED FEED")
    assert with_input.score == without.score + 35 + 5


def test_stale_eta_does_not_crash_the_factor_text():
    result = calculator.assess([approaching(eta=None)])
    assert result.state == "CAUTION"


def test_reason_always_explains_the_state():
    cases = (([], False), ([road_user()], False), ([], True), ([road_user("person", 30)], True))
    for objects, approach in cases:
        result = calculator.assess(objects, approach, "SIMULATED FEED")
        assert result.reason.strip()
        assert result.factors
