from bff_service.clients.base_client import DownstreamError, ServiceUnavailable

GROUPS = [
    {"id": 10, "name": "CS-10", "faculty_id": 1, "course_year": 2},
    {"id": 11, "name": "CS-11", "faculty_id": 1, "course_year": 3},
    {"id": 20, "name": "MATH-20", "faculty_id": 2, "course_year": 1},
]

STUDENTS = [
    {"id": 1, "full_name": "Ivan Petrenko", "email": "ivan@pnu.edu.ua", "study_mode": "full_time", "group_id": 10},
    {"id": 2, "full_name": "Olha Shevchenko", "email": "olha@pnu.edu.ua", "study_mode": "full_time", "group_id": 10},
    {"id": 3, "full_name": "Petro Bondar", "email": "petro@pnu.edu.ua", "study_mode": "part_time", "group_id": 11},
    {"id": 4, "full_name": "Maria Koval", "email": "maria@pnu.edu.ua", "study_mode": "full_time", "group_id": 20},
]


def risks(**levels):
    names = ("expulsion", "academic_debt", "exam_admission_denial")
    return [
        {"risk_type": name, "kind": "status" if name == "exam_admission_denial" else "forecast",
         "level": levels.get(name, "low")}
        for name in names
    ]


INSIGHTS = [
    {"student_id": 1, "group_id": 10, "index_value": 25.0, "index_category": "low",
     "headline": "Not admitted to exams", "risks": risks(exam_admission_denial="high")},
    {"student_id": 2, "group_id": 10, "index_value": 85.0, "index_category": "high",
     "headline": "No significant risks", "risks": risks()},
    {"student_id": 3, "group_id": 11, "index_value": 60.0, "index_category": "medium",
     "headline": "Needs attention: moderate risk of expulsion", "risks": risks(expulsion="moderate")},
    {"student_id": 4, "group_id": 20, "index_value": 55.0, "index_category": "medium",
     "headline": "High risk of academic debt", "risks": risks(academic_debt="high")},
]

RUN = {"id": 5, "source_job_id": 9, "semester_id": 6, "students_count": 4, "created_at": "2026-11-15T10:00:00"}

CHANGES = [
    {"student_id": 1, "group_id": 10, "kind": "risk_level", "risk_type": "exam_admission_denial",
     "from_value": "low", "to_value": "high", "direction": "worsened", "text": "Exam admission: admitted → not admitted"},
    {"student_id": 2, "group_id": 10, "kind": "index_category", "risk_type": None,
     "from_value": "medium", "to_value": "high", "direction": "improved", "text": "Academic index: medium → high"},
    {"student_id": 4, "group_id": 20, "kind": "risk_level", "risk_type": "academic_debt",
     "from_value": "moderate", "to_value": "high", "direction": "worsened", "text": "Risk of academic debt: moderate → high"},
]


class FakeImport:
    service_name = "import-service"

    def get_groups(self):
        return GROUPS

    def get_group(self, group_id):
        return next((g for g in GROUPS if g["id"] == group_id), None)

    def get_student(self, student_id):
        return next((s for s in STUDENTS if s["id"] == student_id), None)

    def get_students(self):
        return STUDENTS

    def get_students_by_group(self, group_id):
        return [s for s in STUDENTS if s["group_id"] == group_id]

    def health(self):
        return True


class FakeInsights:
    service_name = "insights-service"

    def __init__(self):
        self.calls = []

    def get_current_students(self, group_ids=None, student_ids=None, limit=50, offset=0):
        self.calls.append(("current", group_ids, limit, offset))
        items = [i for i in INSIGHTS if group_ids is None or i["group_id"] in group_ids]
        return {"run": RUN, "total": len(items), "items": items[offset:offset + limit]}

    def get_student_card(self, student_id):
        return {"student_id": student_id, "run_id": RUN["id"], "is_current": True, "index_reasons": [], "risks": []}

    def get_student_history(self, student_id, limit=20):
        return [{"student_id": student_id, "run_id": RUN["id"]}]

    def get_student_changes(self, student_id, limit=50):
        return [c for c in CHANGES if c["student_id"] == student_id]

    def get_latest_changes(self, group_ids=None, worsened_only=False):
        self.calls.append(("changes", group_ids, worsened_only))
        items = [
            c for c in CHANGES
            if (group_ids is None or c["group_id"] in group_ids) and (not worsened_only or c["direction"] == "worsened")
        ]
        return {"run": RUN, "items": items}

    def get_group_summaries(self, group_ids=None):
        self.calls.append(("summaries", group_ids))
        ids = group_ids if group_ids is not None else [g["id"] for g in GROUPS]
        return {"run": RUN, "items": [{"group_id": gid, "students_count": 1, "attention_count": 1} for gid in ids]}

    def health(self):
        return True


class FakeAuth:
    service_name = "auth-service"

    def __init__(self):
        self.events = []
        self.forwarded = []
        self.audit_down = False

    def record_event(self, access_token, action, target_type=None, target_id=None, details=None):
        if self.audit_down:
            raise ServiceUnavailable("auth-service")
        self.events.append({"action": action, "target_type": target_type, "target_id": target_id, "details": details})
        return {"id": len(self.events)}

    def me(self, access_token):
        return {"first_name": "Olena", "last_name": "Curatorenko"}

    def get_group_curators(self, access_token, group_ids):
        assignments = [
            {"assignment_id": 1, "group_id": 10, "user_id": 7, "first_name": "Olena", "last_name": "C", "is_active": True},
            {"assignment_id": 2, "group_id": 11, "user_id": 8, "first_name": "Taras", "last_name": "D", "is_active": False},
        ]
        return [a for a in assignments if group_ids is None or a["group_id"] in group_ids]

    def forward(self, access_token, method, path, params=None, json=None):
        self.forwarded.append((method, path, params, json))
        if path == "/users/999":
            raise DownstreamError("auth-service", 404, "User not found")
        return (204, None) if method == "DELETE" else (200, {"path": path})

    def login(self, login, password):
        if password != "right":
            raise DownstreamError("auth-service", 401, "Invalid login or password")
        return {"access_token": "a", "refresh_token": "r", "token_type": "bearer"}

    def refresh(self, refresh_token):
        return {"access_token": "a2", "refresh_token": "r2", "token_type": "bearer"}

    def logout(self, refresh_token):
        return None

    def health(self):
        return True


class FakeMl:
    service_name = "ml-service"

    def __init__(self):
        self.started = []

    def start_job(self, job_type, requested_by):
        if self.started:
            raise DownstreamError("ml-service", 409, {"message": "already running"})
        self.started.append((job_type, requested_by))
        return {"id": 31, "job_type": job_type, "status": "queued"}

    def get_job(self, job_type, job_id):
        return None

    def get_latest_job(self, job_type):
        return {"id": 31, "job_type": job_type}

    def get_model_versions(self):
        return []

    def health(self):
        return False
