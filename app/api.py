import json, re, sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from .db import connect, init_db, event, new_code, DATA

app = FastAPI(title="Assistente Residencial Aurora")
init_db()

class SessionIn(BaseModel): apartamento: str
class MessageIn(BaseModel): texto: str
class ConfirmationIn(BaseModel): id: str; confirmado: bool

def pending(db, sid):
    return [{"id": r["id"], "acao": r["action"], "detalhes": json.loads(r["details"])} for r in __import__('app.db', fromlist=['pending_confirmations']).pending_confirmations(db, sid)]
def result(db, sid, text=""):
    return {"resposta": text, "confirmacoes_pendentes": pending(db, sid)}
def session(db, sid):
    row=__import__('app.db', fromlist=['get_session']).get_session(db, sid)
    if not row: raise HTTPException(404,"Sessão não encontrada")
    return row
def area_match(text):
    t=text.lower()
    if "salão" in t or "salao" in t: return "salao-de-festas"
    if "churrasqueira" in t: return "churrasqueira"
    if "quadra" in t: return "quadra"
    return None
def date_match(text):
    m=re.search(r"\b(\d{4}-\d{2}-\d{2})\b",text); return m.group(1) if m else None

@app.post("/sessoes", status_code=201)
def create_session(body: SessionIn):
    db=connect(); sid=__import__('uuid').uuid4().hex; __import__('app.db', fromlist=['create_session']).create_session(db, sid, body.apartamento); db.close(); return {"session_id":sid}

@app.get("/sessoes/{sid}/eventos")
def events(sid: str):
    db=connect(); session(db,sid); rows=__import__('app.db', fromlist=['list_events']).list_events(db, sid); db.close(); return [{"tipo":r["kind"],"conteudo":json.loads(r["payload"]),"data":r["created_at"]} for r in rows]

@app.get("/apartamentos/{apt}/reservas")
def reservations(apt: str):
    db=connect(); rows=__import__('app.db', fromlist=['list_reservations']).list_reservations(db, apt); db.close(); return [dict(r) for r in rows]
@app.get("/apartamentos/{apt}/visitantes")
def visitors(apt: str):
    db=connect(); rows=__import__('app.db', fromlist=['list_visitors']).list_visitors(db, apt); db.close(); return [dict(r) for r in rows]

def execute(db,sid,action,details):
    apt=session(db,sid)["apartamento"]
    if action=="reserve":
        try:
            code, reason = __import__('app.db', fromlist=['create_reservation_atomic']).create_reservation_atomic(db, apt, details["area"], details["data"]); return f"Reserva criada: {code}." if code else "Essa área já está reservada nessa data."
        except sqlite3.IntegrityError: db.rollback(); return "Essa área já está reservada nessa data."
    if action=="visitor":
        __import__('app.db', fromlist=['create_visitor']).create_visitor(db, apt, details["nome"], details["data"]); return "Visitante autorizado."
    return ""

@app.post("/sessoes/{sid}/mensagens")
def message(sid: str, body: MessageIn):
    db=connect(); apt=session(db,sid)["apartamento"]; text=body.texto; low=text.lower(); event(db,sid,"mensagem",{"texto":text})
    area=area_match(text); date=date_match(text)
    if ("reserva" in low or "reserve" in low) and area and date:
        occupied=not __import__('app.db', fromlist=['reservation_available']).reservation_available(db, area, date)
        if occupied: out="Essa área já está ocupada nessa data."
        else:
            fee={"salao-de-festas":150,"churrasqueira":80,"quadra":0}[area]
            if fee:
                cid=__import__('uuid').uuid4().hex; details={"area":area,"data":date,"taxa":fee}; __import__('app.db', fromlist=['create_confirmation']).create_confirmation(db, cid, sid, "reservar", details); out=""
            else: out=execute(db,sid,"reserve",{"area":area,"data":date})
    elif ("cancel" in low or "cancele" in low) and area and date:
        count=__import__('app.db', fromlist=['cancel_reservation']).cancel_reservation(db,apt,area,date); out="Reserva cancelada." if count else "Não encontrei essa reserva."
    elif ("visitante" in low or "entrada" in low or "libera" in low):
        name=re.search(r"(?:da|o|a)\s+([A-ZÁÉÍÓÚÃÕÇ][\wÁÉÍÓÚÃÕÇ]+(?:\s+[A-ZÁÉÍÓÚÃÕÇ][\wÁÉÍÓÚÃÕÇ]+)+)",text)
        if name and date:
            cid=__import__('uuid').uuid4().hex; details={"nome":name.group(1),"data":date}; __import__('app.db', fromlist=['create_confirmation']).create_confirmation(db,cid,sid,"autorizar_visitante",details); out=""
        else: out="Informe o nome e a data da visita."
    elif "piscina" in low and "domingo" in low:
        out="A piscina funciona aos domingos até 20h."
    elif "minhas reservas" in low:
        rows=__import__('app.db', fromlist=['list_reservation_areas_for_apartment']).list_reservation_areas_for_apartment(db,apt); out="; ".join(f"{r['area']} em {r['data']}" for r in rows) or "Você não tem reservas."
    else: out="Posso ajudar com reservas, cancelamentos, visitantes e dúvidas sobre o regulamento."
    event(db,sid,"resposta",{"texto":out}); db.commit(); ans=result(db,sid,out); db.close(); return ans

@app.post("/sessoes/{sid}/confirmacoes")
def confirm(sid: str, body: ConfirmationIn):
    db=connect(); session(db,sid); row=__import__('app.db', fromlist=['get_pending_confirmation']).get_pending_confirmation(db,body.id,sid)
    if not row: db.close(); raise HTTPException(409,"Confirmação inexistente ou já respondida")
    details=json.loads(row["details"]); __import__('app.db', fromlist=['resolve_confirmation']).resolve_confirmation(db,body.id,"approved" if body.confirmado else "denied"); out=execute(db,sid,"reserve" if row["action"]=="reservar" else "visitor",details) if body.confirmado else "Ação não executada."
    event(db,sid,"confirmacao",{"id":body.id,"confirmado":body.confirmado}); db.commit(); ans=result(db,sid,out); db.close(); return ans
