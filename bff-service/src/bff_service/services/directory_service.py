from bff_service.clients.import_service_client import ImportServiceClient


class DirectoryService:
    def __init__(self, import_client: ImportServiceClient):
        self.import_client = import_client

    def student(self, student_id: int) -> dict | None:
        return self.import_client.get_student(student_id)

    def group(self, group_id: int) -> dict | None:
        return self.import_client.get_group(group_id)

    def groups_by_id(self, group_ids: list[int] | None) -> dict[int, dict]:
        wanted = set(group_ids) if group_ids is not None else None
        return {
            group["id"]: group
            for group in self.import_client.get_groups()
            if wanted is None or group["id"] in wanted
        }

    def students_by_id(self, group_ids: list[int] | None) -> dict[int, dict]:
        if group_ids is None:
            students = self.import_client.get_students()
        else:
            students = [
                student
                for group_id in group_ids
                for student in self.import_client.get_students_by_group(group_id)
            ]
        return {student["id"]: student for student in students}
