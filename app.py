import csv
import json
from io import StringIO
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile


app = FastAPI()
app.state.ingested_tasks_path = Path("ingested_tasks.json")
app.state.ingested_users_path = Path("ingested_users.json")


@app.get("/hello_world")
def hello_world() -> dict[str, str]:
    return {"hello": "world"}


@app.post("/ingest/tasks")
async def ingest_tasks(file: UploadFile = File(...)) -> dict[str, str]:
    expected_headers = [
        "Task_ID",
        "Time_To_Complete",
        "Deadline",
        "Task_String",
    ]

    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="uploaded file must be a csv")

    contents = await file.read()

    try:
        decoded_contents = contents.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="unable to decode csv file") from exc

    reader = csv.DictReader(StringIO(decoded_contents))
    if reader.fieldnames != expected_headers:
        raise HTTPException(status_code=400, detail="invalid csv headers")

    parsed_tasks: list[dict[str, int | float | str]] = []
    for row in reader:
        try:
            parsed_tasks.append(
                {
                    "Task_ID": int(row["Task_ID"]),
                    "Time_To_Complete": float(row["Time_To_Complete"]),
                    "Deadline": float(row["Deadline"]),
                    "Task_String": row["Task_String"],
                }
            )
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail="invalid csv row data") from exc

    output_path = Path(app.state.ingested_tasks_path)
    output_path.write_text(json.dumps(parsed_tasks, indent=2), encoding="utf-8")

    return {"message": "ingestion successful"}


@app.post("/ingest/users")
async def ingest_users(file: UploadFile = File(...)) -> dict[str, str]:
    expected_headers = [
        "User_ID",
        "Education",
        "Experience",
        "Available_Time",
    ]

    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="uploaded file must be a csv")

    contents = await file.read()

    try:
        decoded_contents = contents.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="unable to decode csv file") from exc

    reader = csv.DictReader(StringIO(decoded_contents))
    if reader.fieldnames != expected_headers:
        raise HTTPException(status_code=400, detail="invalid csv headers")

    parsed_users: list[dict[str, int | float | str]] = []
    for row in reader:
        try:
            parsed_users.append(
                {
                    "User_ID": int(row["User_ID"]),
                    "Education": row["Education"],
                    "Experience": row["Experience"],
                    "Avaiable_Time": float(row["Available_Time"]),
                }
            )
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail="invalid csv row data") from exc

    output_path = Path(app.state.ingested_users_path)
    output_path.write_text(json.dumps(parsed_users, indent=2), encoding="utf-8")

    return {"message": "ingestion successful"}
