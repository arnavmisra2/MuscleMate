from fastapi import FastAPI

app = FastAPI(title="MuscleMate")

@app.get("/")
def home():
    return {"message": "MuscleMate is running"}