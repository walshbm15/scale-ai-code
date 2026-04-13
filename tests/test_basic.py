import asyncio
import csv
import json
from io import BytesIO
from io import StringIO
from pathlib import Path
import sys

from starlette.datastructures import UploadFile

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app import app, ingest_tasks, ingest_users


def test_sanity() -> None:
    assert 1 == 1


def test_ingest_tasks_writes_json_file(tmp_path) -> None:
    output_path = tmp_path / "ingested_tasks.json"
    app.state.ingested_tasks_path = output_path
    prompts: list[str] = []

    def fake_task_category_generator(prompt: str) -> str:
        prompts.append(prompt)
        return "Legal"

    app.state.task_category_generator = fake_task_category_generator

    csv_contents = "\n".join(
        [
            "Task_ID,Time_To_Complete,Deadline,Task_String",
            "1,2.5,3.75,first task",
            "2,4.0,8.25,second task",
        ]
    )

    upload = UploadFile(
        filename="tasks.csv",
        file=BytesIO(csv_contents.encode("utf-8")),
    )
    response = asyncio.run(ingest_tasks(upload))

    assert response == {"message": "ingestion successful"}
    assert json.loads(output_path.read_text(encoding="utf-8")) == [
        {
            "Task_ID": 1,
            "Time_To_Complete": 2.5,
            "Deadline": 3.75,
            "Task_String": "first task",
            "Category": "Legal",
        },
        {
            "Task_ID": 2,
            "Time_To_Complete": 4.0,
            "Deadline": 8.25,
            "Task_String": "second task",
            "Category": "Legal",
        },
    ]
    assert "This is a task with the following description:" in prompts[0]
    assert "Choose exactly one label from this list:" in prompts[0]
    assert "Legal" in prompts[0]
    assert "Automotive" in prompts[0]
    assert "Geography" in prompts[0]
    assert "Healthcare" in prompts[0]
    assert "Math" in prompts[0]
    assert "Music" in prompts[0]
    assert "Task_ID" not in prompts[0]
    assert "Time_To_Complete" not in prompts[0]
    assert "Deadline" not in prompts[0]
    del app.state.task_category_generator


def test_ingest_users_writes_json_file(tmp_path) -> None:
    output_path = tmp_path / "ingested_users.json"
    app.state.ingested_users_path = output_path
    prompts: list[str] = []

    def fake_specialization_generator(prompt: str) -> str:
        prompts.append(prompt)
        return "Backend Engineering"

    app.state.specialization_generator = fake_specialization_generator

    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["User_ID", "Education", "Experience", "Available_Time"])
    writer.writerow(
        [
            10,
            "[{'_id': 'edu-1', 'degree': 'BS Computer Science'}]",
            "[{'_id': 'exp-1', 'jobTitle': 'Backend Engineer', 'skills': ['Python', 'APIs']}] ",
            6.5,
        ]
    )
    writer.writerow([11, "High School", "support ops", 3.25])
    csv_contents = buffer.getvalue()

    upload = UploadFile(
        filename="users.csv",
        file=BytesIO(csv_contents.encode("utf-8")),
    )
    response = asyncio.run(ingest_users(upload))

    assert response == {"message": "ingestion successful"}
    assert json.loads(output_path.read_text(encoding="utf-8")) == [
        {
            "User_ID": 10,
            "Education": "[{'_id': 'edu-1', 'degree': 'BS Computer Science'}]",
            "Experience": "[{'_id': 'exp-1', 'jobTitle': 'Backend Engineer', 'skills': ['Python', 'APIs']}] ",
            "Avaiable_Time": 6.5,
            "Specialization": "Backend Engineering",
        },
        {
            "User_ID": 11,
            "Education": "High School",
            "Experience": "support ops",
            "Avaiable_Time": 3.25,
            "Specialization": "Backend Engineering",
        },
    ]
    assert "_id" not in prompts[0]
    assert "Choose exactly one label from this list:" in prompts[0]
    assert "Mechanic/Technician" in prompts[0]
    assert "Healthcare Professional" in prompts[0]
    assert "Legal Professional" in prompts[0]
    assert "Software Developer" in prompts[0]
    assert "Other" in prompts[0]
    assert "Student" in prompts[0]
    del app.state.specialization_generator
