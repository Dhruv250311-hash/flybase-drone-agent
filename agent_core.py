import re
import sqlite3
from collections import Counter
from typing import Dict, List, Any, Optional


COLORS = ["blue", "red", "white", "black", "silver", "grey", "gray", "green", "yellow"]
OBJECTS = [
    ("ford f150", "truck"),
    ("truck", "truck"),
    ("pickup", "truck"),
    ("van", "van"),
    ("sedan", "car"),
    ("car", "car"),
    ("suv", "car"),
    ("bicycle", "bicycle"),
    ("bike", "bicycle"),
    ("person", "person"),
    ("driver", "person"),
    ("dog", "animal"),
    ("cat", "animal"),
    ("drone", "drone"),
]
SUSPICIOUS_ACTIONS = ["loitering", "pacing", "climbing", "flashlight", "breaking", "forced"]
RESTRICTED_ZONES = {"perimeter_east", "backyard", "vault", "roof"}


class DroneSecurityAgent:
    """Core pipeline: ingestion, entity extraction, alert engine, SQLite frame index, summary & Q&A."""

    def __init__(self, db_path: str = ":memory:") -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_db()
        self.vehicle_counts: Counter = Counter()

    def _init_db(self) -> None:
        cur = self.conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS frames (
                frame_id INTEGER PRIMARY KEY,
                timestamp TEXT NOT NULL,
                hour INTEGER NOT NULL,
                zone TEXT NOT NULL,
                lat REAL,
                lon REAL,
                altitude_m REAL,
                battery_pct REAL,
                description TEXT NOT NULL,
                objects TEXT NOT NULL,
                entity_signature TEXT,
                log_entry TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS alerts (
                alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
                frame_id INTEGER NOT NULL,
                timestamp TEXT NOT NULL,
                severity TEXT NOT NULL,
                rule_name TEXT NOT NULL,
                zone TEXT NOT NULL,
                message TEXT NOT NULL,
                recommendation TEXT NOT NULL,
                FOREIGN KEY(frame_id) REFERENCES frames(frame_id)
            )
            """
        )
        self.conn.commit()

    def reset(self) -> None:
        cur = self.conn.cursor()
        cur.execute("DELETE FROM alerts")
        cur.execute("DELETE FROM frames")
        self.conn.commit()
        self.vehicle_counts.clear()

    def extract_entities(self, description: str) -> Dict[str, Any]:
        text = description.lower()
        found_objects: List[str] = []
        specific_labels: List[str] = []

        for keyword, category in OBJECTS:
            if re.search(rf"\b{re.escape(keyword)}\b", text):
                if category not in found_objects:
                    found_objects.append(category)
                if keyword not in specific_labels:
                    specific_labels.append(keyword)

        found_colors = [c for c in COLORS if re.search(rf"\b{re.escape(c)}\b", text)]
        actions = [a for a in SUSPICIOUS_ACTIONS if re.search(rf"\b{re.escape(a)}\b", text)]

        entity_signature = None
        if any(obj in found_objects for obj in ("truck", "van", "car")):
            color = found_colors[0] if found_colors else "unknown-color"
            model = specific_labels[0] if specific_labels else found_objects[0]
            entity_signature = f"{color} {model}".title()

        return {
            "objects": found_objects,
            "colors": found_colors,
            "actions": actions,
            "entity_signature": entity_signature,
        }

    def format_log(self, frame: Dict[str, Any], extracted: Dict[str, Any]) -> str:
        zone_clean = frame["zone"].replace("_", " ")
        time_short = frame["timestamp"][:5]
        if extracted["entity_signature"]:
            return f"{extracted['entity_signature']} spotted at {zone_clean}, {time_short}."
        return f"{frame['description'].strip().rstrip('.')}, {zone_clean}, {time_short}."

    def evaluate_rules(self, frame: Dict[str, Any], extracted: Dict[str, Any]) -> List[Dict[str, str]]:
        alerts: List[Dict[str, str]] = []
        hour = int(frame["hour"])
        zone = frame["zone"]
        zone_clean = zone.replace("_", " ")
        time_short = frame["timestamp"][:5]
        is_night = hour >= 22 or hour < 5
        objects = set(extracted["objects"])
        actions = set(extracted["actions"])

        if "person" in objects and ("loitering" in actions or "pacing" in actions) and is_night:
            alerts.append(
                {
                    "severity": "CRITICAL",
                    "rule_name": "after_hours_loitering",
                    "message": f"Person loitering at {zone_clean}, {time_short}.",
                    "recommendation": "Dispatch floodlight/siren deterrent and notify on-duty security immediately.",
                }
            )

        if "person" in objects and ("climbing" in actions or (zone in RESTRICTED_ZONES and is_night)):
            alerts.append(
                {
                    "severity": "CRITICAL",
                    "rule_name": "restricted_perimeter_breach",
                    "message": f"Unauthorized person activity at {zone_clean}, {time_short}.",
                    "recommendation": "Lock camera tracking on target, record high-res clip, and verify perimeter breach.",
                }
            )

        sig = extracted["entity_signature"]
        if sig:
            self.vehicle_counts[sig] += 1
            if self.vehicle_counts[sig] >= 2:
                alerts.append(
                    {
                        "severity": "MEDIUM",
                        "rule_name": "repeat_vehicle_sighting",
                        "message": f"{sig} entered {self.vehicle_counts[sig]} times today (latest: {zone_clean}, {time_short}).",
                        "recommendation": "Cross-check license plate against authorized resident/vendor list.",
                    }
                )

        if frame.get("battery_pct", 100) <= 20:
            alerts.append(
                {
                    "severity": "HIGH",
                    "rule_name": "low_drone_battery",
                    "message": f"Drone battery critical ({frame['battery_pct']}%) at {time_short}.",
                    "recommendation": "Initiate Return-to-Dock (RTD) immediately and trigger backup stationary camera.",
                }
            )

        if frame.get("altitude_m", 15) > 50 or frame.get("altitude_m", 15) < 5:
            alerts.append(
                {
                    "severity": "MEDIUM",
                    "rule_name": "altitude_geofence_warning",
                    "message": f"Drone altitude out of optimal band ({frame['altitude_m']}m) at {time_short}.",
                    "recommendation": "Clamp patrol altitude between 10m and 40m for clear identification.",
                }
            )

        return alerts

    def process_frame(self, frame: Dict[str, Any]) -> Dict[str, Any]:
        extracted = self.extract_entities(frame["description"])
        log_entry = self.format_log(frame, extracted)
        new_alerts = self.evaluate_rules(frame, extracted)

        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT OR REPLACE INTO frames (
                frame_id, timestamp, hour, zone, lat, lon,
                altitude_m, battery_pct, description, objects,
                entity_signature, log_entry
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(frame["frame_id"]),
                frame["timestamp"],
                int(frame["hour"]),
                frame["zone"],
                float(frame.get("lat", 0.0)),
                float(frame.get("lon", 0.0)),
                float(frame.get("altitude_m", 15.0)),
                float(frame.get("battery_pct", 100.0)),
                frame["description"],
                ",".join(extracted["objects"]),
                extracted["entity_signature"],
                log_entry,
            ),
        )
        for alert in new_alerts:
            cur.execute(
                """
                INSERT INTO alerts (
                    frame_id, timestamp, severity, rule_name, zone, message, recommendation
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    int(frame["frame_id"]),
                    frame["timestamp"],
                    alert["severity"],
                    alert["rule_name"],
                    frame["zone"],
                    alert["message"],
                    alert["recommendation"],
                ),
            )
        self.conn.commit()
        return {"log_entry": log_entry, "alerts": new_alerts, "extracted": extracted}

    def process_batch(self, frames: List[Dict[str, Any]]) -> None:
        for frame in frames:
            self.process_frame(frame)

    def get_all_frames(self) -> List[Dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM frames ORDER BY timestamp ASC").fetchall()
        return [dict(r) for r in rows]

    def get_all_alerts(self) -> List[Dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM alerts ORDER BY CASE severity WHEN 'CRITICAL' THEN 1 WHEN 'HIGH' THEN 2 WHEN 'MEDIUM' THEN 3 ELSE 4 END, timestamp ASC"
        ).fetchall()
        return [dict(r) for r in rows]

    def query_index(
        self,
        object_filter: Optional[str] = None,
        zone_filter: Optional[str] = None,
        start_hour: int = 0,
        end_hour: int = 23,
        keyword: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        sql = "SELECT * FROM frames WHERE hour BETWEEN ? AND ?"
        params: List[Any] = [start_hour, end_hour]

        if object_filter and object_filter != "all":
            sql += " AND LOWER(objects) LIKE ?"
            params.append(f"%{object_filter.lower()}%")

        if zone_filter and zone_filter != "all":
            sql += " AND zone = ?"
            params.append(zone_filter)

        if keyword and keyword.strip():
            sql += " AND (LOWER(description) LIKE ? OR LOWER(log_entry) LIKE ? OR LOWER(COALESCE(entity_signature, '')) LIKE ?)"
            kw = f"%{keyword.strip().lower()}%"
            params.extend([kw, kw, kw])

        sql += " ORDER BY timestamp ASC"
        rows = self.conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def generate_video_summary(self) -> str:
        frames = self.get_all_frames()
        alerts = self.get_all_alerts()
        if not frames:
            return "No frames processed yet."

        all_objs = Counter()
        for f in frames:
            for obj in f["objects"].split(","):
                if obj:
                    all_objs[obj] += 1

        top_objs = ", ".join(f"{cnt} {name}" for name, cnt in all_objs.most_common(4))
        crit_count = sum(1 for a in alerts if a["severity"] == "CRITICAL")
        repeat_vehicles = [sig for sig, cnt in self.vehicle_counts.items() if cnt >= 2]
        repeat_text = f", including repeated sightings of {', '.join(repeat_vehicles)}" if repeat_vehicles else ""
        return (
            f"Over {len(frames)} indexed frames, the drone tracked {top_objs}{repeat_text}, "
            f"and raised {len(alerts)} total alert(s) ({crit_count} critical)."
        )

    def answer_question(self, question: str) -> str:
        q = question.strip().lower()
        frames = self.get_all_frames()
        alerts = self.get_all_alerts()
        if not frames:
            return "The mission log is empty. Load or add frames first."

        if "object" in q or "what was in" in q or "what were in" in q:
            objs = sorted({o for f in frames for o in f["objects"].split(",") if o})
            return f"Indexed objects across {len(frames)} frames: {', '.join(objs)}."

        if "alert" in q or "threat" in q or "critical" in q or "midnight" in q:
            if not alerts:
                return "No security or safety alerts were triggered."
            lines = [f"- [{a['severity']}] {a['message']} (Action: {a['recommendation']})" for a in alerts]
            return f"Triggered {len(alerts)} alert(s):\n" + "\n".join(lines)

        if "how many" in q or "repeat" in q or "twice" in q:
            for sig, cnt in self.vehicle_counts.items():
                if any(tok in q for tok in sig.lower().split()):
                    return f"{sig} appeared {cnt} time(s) during this patrol."
            for obj_kw in ["truck", "van", "car", "person", "animal", "bicycle"]:
                if obj_kw in q:
                    matches = self.query_index(object_filter=obj_kw)
                    return f"Found {len(matches)} frame(s) containing '{obj_kw}'."

        if "summary" in q or "overview" in q:
            return self.generate_video_summary()

        matches = self.query_index(keyword=q.replace("show", "").replace("all", "").replace("events", "").strip())
        if matches:
            return "Matching events:\n" + "\n".join(f"- {m['log_entry']}" for m in matches)

        return (
            f"I indexed {len(frames)} frames and {len(alerts)} alerts. "
            "Try asking: 'What objects were in the video?', 'Show all critical alerts', or 'How many times did the blue Ford F150 appear?'"
        )