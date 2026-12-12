from datetime import datetime, timezone
import json
import pandas as pd
from fastapi import FastAPI, UploadFile, File, HTTPException, Form, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select, update, delete
from app.config import settings
from app.database import init_db, get_db, EnergyDataset, EnergyRecord, ElectricityPrice, AuditEvent
from app.schemas import SimulationRequest, AgentQuestion
from app.services import analytics as svc
from app.services.prices import parse_price_csv

app = FastAPI(title=settings.app_name, version="0.2.0", description="Energy intelligence for small and medium-sized businesses")
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in settings.cors_origins.split(",") if x.strip()], allow_credentials=True, allow_methods=["GET", "POST"], allow_headers=["*"])

@app.on_event("startup")
def startup():
    init_db()

def active_dataset(db: Session):
    return db.scalar(select(EnergyDataset).where(EnergyDataset.active.is_(True)).order_by(EnergyDataset.id.desc()).limit(1))

def dataset_frame(db: Session):
    dataset = active_dataset(db)
    if not dataset:
        raise HTTPException(404, "Upload a consumption CSV dataset first.")
    rows = db.scalars(select(EnergyRecord).where(EnergyRecord.dataset_id == dataset.id).order_by(EnergyRecord.timestamp)).all()
    return dataset, pd.DataFrame([{"timestamp": r.timestamp, "consumption_kwh": r.consumption_kwh} for r in rows])

def audit(db: Session, event_type: str, entity_type: str, entity_id: str, details: dict):
    db.add(AuditEvent(event_type=event_type, entity_type=entity_type, entity_id=str(entity_id), details=json.dumps(details, ensure_ascii=False), created_at=datetime.now(timezone.utc)))

@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    return {"status":"ok", "app":settings.app_name, "version":"0.2.0", "database":"connected", "llm_configured":bool(settings.litellm_api_key), "llm_model":settings.litellm_model}

@app.post("/api/datasets/upload")
async def upload(file: UploadFile = File(...), data_type: str = Form("synthetic"), source: str = Form("user upload"), db: Session = Depends(get_db)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(400, "Please upload a .csv file.")
    if data_type not in {"synthetic", "real"}:
        raise HTTPException(422, "data_type must be synthetic or real.")
    raw = await file.read()
    if len(raw) > 20 * 1024 * 1024:
        raise HTTPException(413, "CSV exceeds the 20 MB upload limit.")
    try:
        frame, meta = svc.parse_energy_csv(raw)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    db.execute(update(EnergyDataset).values(active=False))
    dataset = EnergyDataset(filename=file.filename, data_type=data_type, source=source[:255], record_count=len(frame), coverage_start=str(frame.timestamp.iloc[0]), coverage_end=str(frame.timestamp.iloc[-1]), created_at=datetime.now(timezone.utc), active=True)
    dataset.records = [EnergyRecord(timestamp=row.timestamp, consumption_kwh=float(row.consumption_kwh)) for row in frame.itertuples(index=False)]
    db.add(dataset); db.flush()
    audit(db, "dataset_uploaded", "energy_dataset", dataset.id, {"data_type":data_type,"source":source,"records":len(frame)})
    db.commit()
    return {"dataset_id":dataset.id,"filename":file.filename,**meta,"data_type":data_type,"source":source,"coverage":{"from":dataset.coverage_start,"to":dataset.coverage_end},"notice":"Uploader-declared provenance is not independently verified. Synthetic/demo data must remain labelled synthetic."}

@app.get("/api/datasets")
def list_datasets(db: Session = Depends(get_db)):
    rows = db.scalars(select(EnergyDataset).order_by(EnergyDataset.id.desc()).limit(50)).all()
    return {"items":[{"id":r.id,"filename":r.filename,"data_type":r.data_type,"source":r.source,"records":r.record_count,"coverage":{"from":r.coverage_start,"to":r.coverage_end},"created_at":r.created_at.isoformat(),"active":r.active} for r in rows]}

@app.post("/api/prices/upload")
async def upload_prices(file: UploadFile = File(...), market: str = Form("MEMO"), source: str = Form("FINKI Energy Time Series"), db: Session = Depends(get_db)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(400, "Please upload a .csv price file.")
    raw = await file.read()
    if len(raw) > 50 * 1024 * 1024:
        raise HTTPException(413, "Price CSV exceeds the 50 MB upload limit.")
    try:
        rows, meta = parse_price_csv(raw, market=market.upper())
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    # Replace only the selected market's imported price series.
    db.execute(delete(ElectricityPrice).where(ElectricityPrice.market == market.upper()))
    db.add_all([ElectricityPrice(timestamp=row["timestamp"], market=market.upper(), price_eur_mwh=float(row["price_eur_mwh"]), source=source[:255]) for row in rows])
    audit(db, "prices_imported", "electricity_price_series", market.upper(), {"source":source,"records":len(rows)})
    db.commit()
    return {**meta,"source":source,"coverage":{"from":rows[0]["timestamp"],"to":rows[-1]["timestamp"]},"unit":"EUR/MWh","notice":"Day-ahead market prices are not the final electricity bill or the customer's contracted tariff."}

@app.get("/api/prices")
def list_prices(market: str = Query("MEMO"), db: Session = Depends(get_db)):
    rows = db.scalars(select(ElectricityPrice).where(ElectricityPrice.market == market.upper()).order_by(ElectricityPrice.timestamp).limit(5000)).all()
    return {"market":market.upper(),"count":len(rows),"items":[{"timestamp":r.timestamp,"price_eur_mwh":r.price_eur_mwh,"source":r.source} for r in rows]}

@app.get("/api/analytics")
def get_analytics(db: Session = Depends(get_db)):
    dataset, frame = dataset_frame(db)
    result = svc.analytics(frame); result.update({"dataset_id":dataset.id,"filename":dataset.filename,"data_type":dataset.data_type,"source":dataset.source})
    return result

@app.get("/api/anomalies")
def anomalies(db: Session = Depends(get_db)):
    _, frame = dataset_frame(db); items = svc.detect_anomalies(frame)
    return {"count":len(items),"items":items}

@app.get("/api/forecast")
def get_forecast(periods: int = Query(24, ge=1, le=168), db: Session = Depends(get_db)):
    _, frame = dataset_frame(db)
    return svc.forecast(frame, periods)

@app.get("/api/costs")
def costs(market: str = Query("MEMO"), price_eur_mwh: float | None = Query(None, ge=0), db: Session = Depends(get_db)):
    _, frame = dataset_frame(db)
    rows = db.scalars(select(ElectricityPrice).where(ElectricityPrice.market == market.upper())).all()
    prices = pd.DataFrame([{"timestamp":r.timestamp,"price_eur_mwh":r.price_eur_mwh,"market":r.market} for r in rows])
    return svc.cost_analysis(frame, prices if not prices.empty else None, price_eur_mwh)

@app.post("/api/simulate")
def simulate(req: SimulationRequest, db: Session = Depends(get_db)):
    result = svc.simulate(req)
    audit(db, "simulation_created", "simulation", "adhoc", result["assumptions"]); db.commit()
    return result

@app.post("/api/agent/ask")
def ask_agent(req: AgentQuestion, db: Session = Depends(get_db)):
    from app.services.agent import explain
    dataset, frame = dataset_frame(db)
    anomalies_result = svc.detect_anomalies(frame)
    forecast_result = svc.forecast(frame, 24)
    price_rows = db.scalars(select(ElectricityPrice)).all()
    prices = pd.DataFrame([{"timestamp":r.timestamp,"price_eur_mwh":r.price_eur_mwh,"market":r.market} for r in price_rows])
    facts = {"dataset":{"id":dataset.id,"type":dataset.data_type,"source":dataset.source,"records":dataset.record_count},"analytics":svc.analytics(frame),"anomalies":anomalies_result,"forecast":forecast_result,"costs":svc.cost_analysis(frame, prices if not prices.empty else None)}
    try:
        response = explain(req.question, facts)
        audit(db, "assistant_question", "energy_dataset", dataset.id, {"mode":response.get("mode"),"question_length":len(req.question)})
        db.commit()
        return response
    except Exception as exc:
        raise HTTPException(502, f"AI provider request failed: {type(exc).__name__}. Check LiteLLM configuration and model access.") from exc

@app.get("/api/audit")
def audit_log(limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db)):
    rows = db.scalars(select(AuditEvent).order_by(AuditEvent.id.desc()).limit(limit)).all()
    return {"items":[{"id":r.id,"event_type":r.event_type,"entity_type":r.entity_type,"entity_id":r.entity_id,"details":json.loads(r.details),"created_at":r.created_at.isoformat()} for r in rows]}
