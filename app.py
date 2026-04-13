import ast
import csv
import json
import os
from io import StringIO
from pathlib import Path
from typing import Any

import requests
from fastapi import FastAPI, File, HTTPException, UploadFile


app = FastAPI()
app.state.ingested_tasks_path = Path("ingested_tasks.json")
app.state.ingested_users_path = Path("ingested_users.json")


@app.get("/hello_world")
def hello_world() -> dict[str, str]:
    return {"hello": "world"}


def _remove_id_fields(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: _remove_id_fields(nested_value)
            for key, nested_value in value.items()
            if key != "_id"
        }
    if isinstance(value, list):
        return [_remove_id_fields(item) for item in value]
    return value


def _sanitize_profile_field(raw_value: str) -> str:
    try:
        parsed_value = ast.literal_eval(raw_value)
    except (SyntaxError, ValueError):
        return raw_value

    sanitized_value = _remove_id_fields(parsed_value)
    return json.dumps(sanitized_value, ensure_ascii=True)


def _build_specialization_prompt(education: str, experience: str) -> str:
    return (
        "You are classifying a user into one specialization label.\n\n"
        "This is a user with the following education:\n"
        f"{education}\n\n"
        "And this experience:\n"
        f"{experience}\n\n"
        "Choose exactly one label from this list:\n"
        "Mechanic/Technician\n"
        "Healthcare Professional\n"
        "Legal Professional\n"
        "Software Developer\n"
        "Other\n"
        "Student\n\n"
        "Respond with only one label from that list."
    )


def _build_task_category_prompt(task_description: str) -> str:
    return (
        "You are classifying a task into one category label.\n\n"
        "This is a task with the following description:\n"
        f"{task_description}\n\n"
        "Choose exactly one label from this list:\n"
        "Legal\n"
        "Automotive\n"
        "Geography\n"
        "Healthcare\n"
        "Math\n"
        "Music\n\n"
        "Respond with only one label from that list."
    )


def _generate_label_from_proxy(prompt: str, request_error_detail: str) -> str:
    api_key = os.getenv("API_KEY") or "sk-CODigWPmiCzdZU-9PSaOVg"
    if not api_key:
        raise HTTPException(
            status_code=500,
            detail="API_KEY or OPENAI_API_KEY must be set to generate labels",
        )

    url = "https://litellm-proxy.ml.scale.com/v1/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    data = {
        "model": "openai/gpt-4o",
        "messages": [
            {
                "role": "user",
                "content": prompt,
            }
        ],
    }

    try:
        response = requests.post(url, headers=headers, json=data, timeout=30)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise HTTPException(
            status_code=502,
            detail=request_error_detail,
        ) from exc

    try:
        response_json = response.json()
        label = response_json["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=502,
            detail="label generation returned an invalid response",
        ) from exc

    if not label:
        raise HTTPException(
            status_code=500,
            detail="label generation returned an empty response",
        )
    return label


def _generate_specialization_label(prompt: str) -> str:
    return _generate_label_from_proxy(
        prompt,
        request_error_detail="specialization generation request failed",
    )


def _generate_task_category_label(prompt: str) -> str:
    return _generate_label_from_proxy(
        prompt,
        request_error_detail="category generation request failed",
    )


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
    category_generator = getattr(
        app.state,
        "task_category_generator",
        _generate_task_category_label,
    )
    for row in reader:
        try:
            category_prompt = _build_task_category_prompt(row["Task_String"])
            parsed_tasks.append(
                {
                    "Task_ID": int(row["Task_ID"]),
                    "Time_To_Complete": float(row["Time_To_Complete"]),
                    "Deadline": float(row["Deadline"]),
                    "Task_String": row["Task_String"],
                    "Category": category_generator(category_prompt),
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
    specialization_generator = getattr(
        app.state,
        "specialization_generator",
        _generate_specialization_label,
    )

    for row in reader:
        try:
            sanitized_education = _sanitize_profile_field(row["Education"])
            sanitized_experience = _sanitize_profile_field(row["Experience"])
            specialization_prompt = _build_specialization_prompt(
                sanitized_education,
                sanitized_experience,
            )

            parsed_users.append(
                {
                    "User_ID": int(row["User_ID"]),
                    "Education": row["Education"],
                    "Experience": row["Experience"],
                    "Avaiable_Time": float(row["Available_Time"]),
                    "Specialization": specialization_generator(specialization_prompt),
                }
            )
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail="invalid csv row data") from exc

    output_path = Path(app.state.ingested_users_path)
    output_path.write_text(json.dumps(parsed_users, indent=2), encoding="utf-8")

    return {"message": "ingestion successful"}
