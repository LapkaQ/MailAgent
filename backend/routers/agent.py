from fastapi import APIRouter, BackgroundTasks
from pydantic import BaseModel
from services.agent_services import generate_agent_response, EmailState

# TUTAJ ZAIMPORTUJ SWOJĄ FUNKCJĘ DO WYSYŁKI MAILI
# Ścieżka zależy od tego, gdzie umieściłeś swój kod (np. services/mail_sender.py)
from services.mail_sender import send_email

router = APIRouter(prefix="/agent", tags=["Agent"])

# Prosta pamięć RAM dla testów
SESSIONS = {}


class ChatRequest(BaseModel):
    session_id: str
    prompt: str


@router.post("/chat")
def chat_with_agent(request: ChatRequest, background_tasks: BackgroundTasks):
    if request.session_id not in SESSIONS:
        SESSIONS[request.session_id] = {"state": EmailState(), "history": []}

    session = SESSIONS[request.session_id]
    state: EmailState = session["state"]

    reply = generate_agent_response(
        user_prompt=request.prompt,
        current_state=state,
        messages_history=session["history"],
    )

    if state.is_sent:

        html_content = state.content.replace("\n", "<br>")
        background_tasks.add_task(
            send_email,
            to_email=state.to_email,
            subject=state.subject,
            html_content=html_content,
        )
        reply += "\n\n(Wiadomość została przekazana do wysłania w tle)."

        SESSIONS.pop(request.session_id, None)

    return {"reply": reply, "current_email_state": state.to_dict()}
