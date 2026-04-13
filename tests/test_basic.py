import asyncio
import json
from io import BytesIO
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
        },
        {
            "Task_ID": 2,
            "Time_To_Complete": 4.0,
            "Deadline": 8.25,
            "Task_String": "second task",
        },
    ]


def test_ingest_users_writes_json_file(tmp_path) -> None:
    output_path = tmp_path / "ingested_users.json"
    app.state.ingested_users_path = output_path

    csv_contents = "\n".join(
        [
            "User_ID,Education,Experience,Available_Time",
            '10,"BS Computer Science","5 years backend",6.5',
            '11,"High School","support ops",3.25',
        ]
    )

    upload = UploadFile(
        filename="users.csv",
        file=BytesIO(csv_contents.encode("utf-8")),
    )
    response = asyncio.run(ingest_users(upload))

    assert response == {"message": "ingestion successful"}
    assert json.loads(output_path.read_text(encoding="utf-8")) == [
        {
            "User_ID": 10,
            "Education": "BS Computer Science",
            "Experience": "5 years backend",
            "Avaiable_Time": 6.5,
        },
        {
            "User_ID": 11,
            "Education": "High School",
            "Experience": "support ops",
            "Avaiable_Time": 3.25,
        },
    ]
