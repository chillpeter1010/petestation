"""C3 admission is explicit. This endpoint cannot train or opportunistically load pickles."""
import hashlib
import json
from pathlib import Path

def options():
    root=Path(__file__).resolve().parents[3]
    path=root/'data/sample/petehub_similarity_conversion_audit_v1.json'
    audit=None
    if path.exists():
        content=path.read_bytes();saved=json.loads(content)
        audit=dict(version=saved['version'],date=saved['date'],sha256=hashlib.sha256(content).hexdigest(),
            roots=saved['roots'],relevant_artifact_count=len(saved['relevant_artifacts']),findings=saved['findings'])
    return dict(version='similarity_conversion_admission_v1',geometry_available=True,model_available=False,audit=audit,
        directions=[dict(key=k,available=False) for k in ['spin_to_movement','movement_to_spin','ml_active_spin']],
        reason='舊工具在操作時訓練，尚無准入的可重現模型與驗證／適用域／區間資料；此處不自動訓練。',
        requirements=['模型與前處理hash','訓練／驗證年份及既有診斷紀錄','球種／手別／輸入範圍','單位與方向契約','不確定性與反推多解說明'],
        notice='可用幾何方向計算不等於物理旋轉反推；假想單球差也不是整季逐球方向差平均。')
