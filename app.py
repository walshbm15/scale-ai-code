from fastapi import FastAPI


app = FastAPI()


@app.get("/hello_world")
def hello_world() -> dict[str, str]:
    return {"hello": "world"}
