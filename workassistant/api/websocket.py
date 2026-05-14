from __future__ import annotations

import asyncio
import uuid
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from workassistant.database import AsyncSessionLocal
from workassistant.models.working_copy_scan_jobs import WorkingCopyScanJob
from workassistant.utils.logging import get_logger

router = APIRouter(tags=["websocket"])
log = get_logger(__name__)


class ScanProgressManager:
    def __init__(self) -> None:
        self._connections: dict[str, list[WebSocket]] = {}

    async def connect(self, channel: str, ws: WebSocket) -> None:
        await ws.accept()
        self._connections.setdefault(channel, []).append(ws)
        log.debug("ws_connected", channel=channel)

    def disconnect(self, channel: str, ws: WebSocket) -> None:
        conns = self._connections.get(channel, [])
        if ws in conns:
            conns.remove(ws)
        log.debug("ws_disconnected", channel=channel)

    async def broadcast(self, channel: str, data: dict) -> None:
        dead = []
        for ws in self._connections.get(channel, []):
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(channel, ws)


progress_manager = ScanProgressManager()


@router.websocket("/ws/scans/{root_scan_job_id}/progress")
async def scan_progress_websocket(
    websocket: WebSocket,
    root_scan_job_id: uuid.UUID,
) -> None:
    channel = str(root_scan_job_id)
    await progress_manager.connect(channel, websocket)
    try:
        while True:
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(WorkingCopyScanJob).where(
                        WorkingCopyScanJob.root_scan_job_id == root_scan_job_id
                    )
                )
                jobs = list(result.scalars().all())

            status_counts: dict[str, int] = {}
            for job in jobs:
                status_counts[job.status] = status_counts.get(job.status, 0) + 1

            payload = {
                "root_scan_job_id": str(root_scan_job_id),
                "total_jobs": len(jobs),
                "status_counts": status_counts,
            }
            try:
                await websocket.send_json(payload)
            except Exception:
                break

            await asyncio.sleep(5)
    except WebSocketDisconnect:
        pass
    finally:
        progress_manager.disconnect(channel, websocket)
