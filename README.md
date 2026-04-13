# scale-ai-code

## Setup

Install dependencies:

```bash
pip install -r requirements.txt
```

## Run the Server

Start the FastAPI app locally on port `8000`:

```bash
uvicorn app:app --host 127.0.0.1 --port 8000
```

## Call the Endpoint

In another terminal, call the local endpoint:

```bash
curl http://127.0.0.1:8000/hello_world
```

Expected response:

```json
{"hello":"world"}
```

## Run the Tests

Run the test suite with:

```bash
pytest
```
