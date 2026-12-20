import pytest
from agent_core import DroneSecurityAgent
from sample_data import SAMPLE_MISSION


@pytest.fixture
def agent():
    a = DroneSecurityAgent()
    a.process_batch(SAMPLE_MISSION)
    return a


def test_truck_logged_correctly(agent):
    results = agent.query_index(object_filter="truck")
    assert len(results) == 2
    assert "Blue Ford F150" in results[0]["log_entry"]
    assert "garage" in results[1]["log_entry"]


def test_alert_raised_at_midnight(agent):
    alerts = agent.get_all_alerts()
    loiter_alerts = [a for a in alerts if a["rule_name"] == "after_hours_loitering"]
    assert len(loiter_alerts) >= 1
    assert loiter_alerts[0]["severity"] == "CRITICAL"
    assert "00:01" in loiter_alerts[0]["message"]


def test_repeat_vehicle_detection(agent):
    alerts = agent.get_all_alerts()
    repeat_alerts = [a for a in alerts if a["rule_name"] == "repeat_vehicle_sighting"]
    assert len(repeat_alerts) == 1
    assert "2 times today" in repeat_alerts[0]["message"]


def test_low_battery_telemetry_alert(agent):
    alerts = agent.get_all_alerts()
    bat_alerts = [a for a in alerts if a["rule_name"] == "low_drone_battery"]
    assert len(bat_alerts) == 1
    assert bat_alerts[0]["severity"] == "HIGH"


def test_summary_and_qa(agent):
    summary = agent.generate_video_summary()
    assert "10 indexed frames" in summary
    assert "truck" in agent.answer_question("What objects were in the video?")
    assert "2 time(s)" in agent.answer_question("How many times did the blue Ford F150 appear?")


def test_dynamic_emergency_injection():
    a = DroneSecurityAgent()
    res = a.process_frame(
        {
            "frame_id": 99,
            "timestamp": "01:30:00",
            "hour": 1,
            "zone": "perimeter_east",
            "lat": 26.14,
            "lon": 91.73,
            "altitude_m": 65.0,
            "battery_pct": 12,
            "description": "Person climbing fence with flashlight",
        }
    )
    rules = {al["rule_name"] for al in res["alerts"]}
    assert "restricted_perimeter_breach" in rules
    assert "low_drone_battery" in rules
    assert "altitude_geofence_warning" in rules