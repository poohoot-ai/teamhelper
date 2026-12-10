from fastapi import FastAPI

app = FastAPI(title="TeamHelper API")


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": "Hello World"}


@app.get("/health")
def health() -> dict[str, str]:
    # 오토힐링(컨테이너 HEALTHCHECK, ALB/ECS 헬스체크)에서 사용하는 엔드포인트
    return {"status": "ok"}
