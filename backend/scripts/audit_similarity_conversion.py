"""C3 inventory only: parse sources and list artifacts; never import legacy code or deserialize models."""
import ast
import hashlib
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
LEGACY=Path.home()/'Desktop'/'實習個案'/'abs2025'
SUFFIXES={'.joblib','.pkl','.pickle','.skops','.onnx','.ubj'}

def audit():
    sources=[]
    for name in ['pitch_movement_models.py','active_spin_model.py']:
        path=ROOT/'data/research/player_similarity_v1/legacy_v1/sources'/name
        content=path.read_bytes();tree=ast.parse(content.decode('utf-8'))
        constants={}
        for node in tree.body:
            if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id in {'MODEL_TRAIN_YEARS','FORWARD_FEATURE_COLUMNS','INVERSE_FEATURE_COLUMNS','MOVEMENT_MODEL_BASE_FEATURES'} for t in node.targets):
                try:constants[node.targets[0].id]=ast.literal_eval(node.value)
                except (ValueError,TypeError):constants[node.targets[0].id]=ast.unparse(node.value)
        sources.append(dict(path=str(path.relative_to(ROOT)).replace('\\','/'),sha256=hashlib.sha256(content).hexdigest(),constants=constants,
            fit_calls=sum(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='fit' for n in ast.walk(tree))))
    roots=[('legacy-project',LEGACY),('current-data',ROOT/'data')];counts={};relevant=[]
    for label,base in roots:
        count=0
        if not base.exists():counts[label]=dict(exists=False,artifact_count=0);continue
        for current,dirs,files in os.walk(base):
            dirs[:]=[d for d in dirs if d not in {'node_modules','.venv','venv','.git','__pycache__','.nuxt','.output'}]
            for name in files:
                if Path(name).suffix.lower() not in SUFFIXES:continue
                count+=1
                path=Path(current)/name
                relative=str(path.relative_to(base)).lower()
                if not any(term in relative for term in ['movement','active_spin','spin_model','conversion']):continue
                relevant.append(dict(root=label,path=str(path.relative_to(base)).replace('\\','/'),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),size=path.stat().st_size))
        counts[label]=dict(exists=True,artifact_count=count)
    result=dict(version='similarity_conversion_audit_v1',date='2026-12-06',sources=sources,roots=counts,relevant_artifacts=relevant,
        status='unavailable',admission='No admitted immutable conversion bundle with preprocessing, split/validation, units, pitch/hand domain and uncertainty metadata.',
        findings=['Legacy conversion fits four ExtraTrees models in Streamlit cache_resource using 2021-2025.',
            'Forward depends on a physics-active-spin proxy and release features; inverse additionally uses observed HB/IVB.',
            'Inverse is not unique; legacy picks an axis using an optional reference, without a certified uncertainty interval.',
            'Official Active Spin CSV and unrelated Plus models are not substitutes. No deserialization, training or downloads performed.'],
        available_geometry='atan2(HB,IVB), raw Statcast axis minus 180 degrees and shortest circular gap; zero vector returns null.')
    dest=ROOT/'data/sample/petehub_similarity_conversion_audit_v1.json';dest.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status=result['status'],roots=counts,relevant_artifacts=len(relevant),output=dest.name)))

if __name__=='__main__':audit()
