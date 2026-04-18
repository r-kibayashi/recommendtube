import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models import Video, Vote
from schemas import VideoCreate, VideoDetailResponse, VideoResponse, VoteCreate, VoteCountResponse

logger = logging.getLogger("uvicorn.error")
BASE_DIR = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 起動時: 接続先 DB を確認してからテーブルを作成する
    logger.info("DB 接続先: %s", engine.url.render_as_string(hide_password=True))
    Base.metadata.create_all(engine)
    logger.info("DB テーブルの確認・作成が完了しました")
    yield


app = FastAPI(
    title="RecommendTube",
    description="YouTube URL を登録してランダムに取得する API",
    version="1.0.0",
    lifespan=lifespan,
)

# ─── CORS 設定（ブラウザから localhost の API を呼べるようにする） ───────────
# ローカル開発用なので全オリジンを許可。本番では origins を絞ること。
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── トップページ（HTML を返す） ──────────────────────────────────────────────
@app.get("/", include_in_schema=False)
def index():
    return FileResponse(BASE_DIR / "static" / "index.html")


# ─── LP ───────────────────────────────────────────────────────────────────────
@app.get("/lp", include_in_schema=False)
def lp():
    return FileResponse(BASE_DIR / "static" / "lp.html")


# ─── 予期しないエラーをすべてここで受け取り、500 を返す ─────────────────────
@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("予期しないエラーが発生しました: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "サーバー内部でエラーが発生しました。しばらくしてから再試行してください。"},
    )


# ─── ヘルスチェック ────────────────────────────────────────────────────────────
@app.get("/health", tags=["System"])
def health():
    """サーバーが正常に動いているか確認するエンドポイント"""
    return {"status": "ok", "timestamp": datetime.now(timezone.utc).isoformat()}


# ─── YouTube URL を登録 ────────────────────────────────────────────────────────
@app.post("/videos", response_model=VideoResponse, status_code=201, tags=["Videos"])
def create_video(body: VideoCreate, db: Session = Depends(get_db)):
    """YouTube URL を DB に保存する。同じ URL を二重登録しようとすると 409 を返す。"""
    video = Video(url=body.url)
    db.add(video)
    try:
        db.commit()
    except IntegrityError:
        # unique 制約違反 = 重複 URL
        db.rollback()
        raise HTTPException(status_code=409, detail="その URL はすでに登録済みです")
    except SQLAlchemyError as e:
        # それ以外の DB エラー（ディスク満杯など）
        db.rollback()
        logger.exception("DB 書き込みエラー: %s", e)
        raise HTTPException(status_code=500, detail="データベースへの保存に失敗しました")
    db.refresh(video)
    return video


# ─── ランダムで 1 件取得 ───────────────────────────────────────────────────────
@app.get("/videos/random", response_model=VideoDetailResponse, tags=["Videos"])
def get_random_video(db: Session = Depends(get_db)):
    """登録済み動画の中からランダムで 1 件返す。0 件のときは 404。"""
    video = db.query(Video).order_by(func.random()).first()
    if video is None:
        raise HTTPException(status_code=404, detail="動画が 1 件も登録されていません")
    good_count = db.query(Vote).filter(Vote.video_id == video.id, Vote.vote_type == "good").count()
    bad_count  = db.query(Vote).filter(Vote.video_id == video.id, Vote.vote_type == "bad").count()
    return VideoDetailResponse(
        id=video.id,
        url=video.url,
        created_at=video.created_at,
        good_count=good_count,
        bad_count=bad_count,
    )


# ─── 投票 ─────────────────────────────────────────────────────────────────────
@app.post("/videos/{video_id}/vote", response_model=VoteCountResponse, tags=["Videos"])
def vote_video(video_id: int, body: VoteCreate, db: Session = Depends(get_db)):
    """good/bad を投票する。同一 visitor_id は 1 動画につき 1 回のみ。"""
    if db.query(Video).filter(Video.id == video_id).first() is None:
        raise HTTPException(status_code=404, detail="動画が見つかりません")
    db.add(Vote(video_id=video_id, visitor_id=body.visitor_id, vote_type=body.vote_type))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="すでに投票済みです")
    except SQLAlchemyError as e:
        db.rollback()
        logger.exception("DB 書き込みエラー: %s", e)
        raise HTTPException(status_code=500, detail="データベースへの保存に失敗しました")
    good_count = db.query(Vote).filter(Vote.video_id == video_id, Vote.vote_type == "good").count()
    bad_count  = db.query(Vote).filter(Vote.video_id == video_id, Vote.vote_type == "bad").count()
    return VoteCountResponse(good_count=good_count, bad_count=bad_count)
