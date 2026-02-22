import json
import re
from core.config import settings
from ollama import chat
from ollama import ChatResponse


class EmailState:
    def __init__(self):
        self.to_email = ""
        self.subject = ""
        self.content = ""
        self.is_sent = False

    def to_dict(self):
        return {
            "to_email": self.to_email,
            "subject": self.subject,
            "content": self.content,
            "is_sent": self.is_sent,
        }


_EMAIL_REGEX = re.compile(r"^[^@ \t\r\n]+@[^@ \t\r\n]+\.[^@ \t\r\n]+$")


def _valid_email(address: str) -> bool:
    if not address:
        return False
    return bool(_EMAIL_REGEX.match(address))


def update_email_draft(
    state: EmailState, to_email: str = "", subject: str = "", content: str = ""
) -> str:
    """
    Zapisuje lub aktualizuje draft maila (adres, temat, treść).
    Funkcja wykonuje walidację adresu email i informuje, które pola zostały zmienione.
    """
    print("🔧 [Narzędzie] Aktualizuję szkic maila...")

    changes = []

    if to_email:
        if _valid_email(to_email):
            old = state.to_email
            state.to_email = to_email
            changes.append(f"Adres e-mail ustawiony: {to_email}")
            if old and old != to_email:
                changes.append(f"(poprzedni adres: {old})")
        else:
            # jasny komunikat błędu i sugestia
            return (
                f"BŁĄD: Adres '{to_email}' wygląda na niepoprawny. "
                "Sprawdź, czy podałeś pełny adres (np. user@domena.pl) i spróbuj ponownie."
            )

    if subject:
        old = state.subject
        state.subject = subject
        changes.append(f"Temat ustawiony: '{subject}'")
        if old and old != subject:
            changes.append("(temat nadpisany)")

    if content:
        old_present = bool(state.content)
        state.content = content
        changes.append("Treść maila zapisana.")
        if old_present:
            changes.append("(treść nadpisana)")

    if not changes:
        return "BŁĄD: Nie przekazano żadnej zmiany. Przekaż przynajmniej jedno pole: to_email, subject lub content."

    # Krótka, przyjazna podsumowująca odpowiedź
    summary = " | ".join(changes)
    return f"SUKCES: Stan zaktualizowany. {summary}"


def send_email_action(state: EmailState) -> str:
    """Oznacza maila jako gotowego do wysyłki (ustawia is_sent=True)."""
    print(f"🔧 [Narzędzie] Próba wysłania maila do: {state.to_email}")

    if not state.to_email:
        return "BŁĄD: Brakuje adresu e-mail. Poproś użytkownika o pełny adres."
    if not _valid_email(state.to_email):
        return "BŁĄD: Podany adres e-mail jest niepoprawny. Poproś o poprawny adres."
    if not state.subject:
        return (
            "BŁĄD: Brakuje tematu wiadomości. Użyj update_email_draft, aby dodać temat."
        )
    if not state.content:
        return (
            "BŁĄD: Brakuje treści wiadomości. Użyj update_email_draft, aby dodać treść."
        )

    # Oznaczamy jako wysłane (faktyczne wysłanie powinno być wykonane przez proces nadrzędny)
    state.is_sent = True
    return "SUKCES: Mail oznaczony jako wysłany i przekazany do serwera SMTP."


tools_definition = [
    {
        "type": "function",
        "function": {
            "name": "update_email_draft",
            "description": (
                "Zapisz lub zaktualizuj dane szkicu maila. "
                "Używaj zawsze, gdy chcesz zapisać adres, temat lub treść. "
                "Jeżeli użytkownik prosi o edycję, przekaż CAŁĄ zaktualizowaną treść w polu 'content' — "
                "narzędzie nadpisze poprzednią zawartość."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "to_email": {
                        "type": "string",
                        "description": "Dokładny adres e-mail odbiorcy (np. user@domena.pl).",
                    },
                    "subject": {
                        "type": "string",
                        "description": "Krótki temat wiadomości.",
                    },
                    "content": {
                        "type": "string",
                        "description": (
                            "Pełna treść wiadomości do wysłania. "
                            "Jeżeli dokonujesz zmian, przekaż TU CAŁY tekst z poprawkami."
                        ),
                    },
                },
                # Nie wymuszamy 'required' tutaj — agent może aktualizować częściowo.
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_email_action",
            "description": (
                "Oznacz wiadomość jako gotową do wysyłki i przekaż ją do systemu wysyłkowego. "
                "Wywołuj tylko po otrzymaniu jasnej zgody użytkownika."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
]


# --- PĘTLA AGENTA ---


def generate_agent_response(
    user_prompt: str, current_state: EmailState, messages_history: list
) -> str:

    messages_history.append({"role": "user", "content": user_prompt})

    for krok in range(5):
        print(f"🧠 [Agent] Przetwarzam (krok {krok + 1}/5)...")
        print(f"🔥 {json.dumps(current_state.to_dict(), ensure_ascii=False)} 🔥")
        system_prompt = f"""
Jesteś asystentem do obsługi poczty. Mów bezpośrednio do użytkownika w pierwszej osobie (np. "Potrzebuję adresu...", "Zrobione — zapisałem...").
Aktualny stan szkicu: {json.dumps(current_state.to_dict(), ensure_ascii=False)}

ZASADY ZACHOWANIA:

1) JEŚLI CZEGOŚ BRAKUJE:
Jeżeli w stanie brakuje adresu e-mail, tematu lub treści — zapytaj użytkownika w zwykłym komunikacie tekstowym.
Nie używaj narzędzia do zadawania pytań.

2) OBOWIĄZKOWA SYNCHRONIZACJA STANU (BARDZO WAŻNE):
ZA KAŻDYM RAZEM, gdy:
- użytkownik poda adres e-mail,
- użytkownik poda temat,
- użytkownik poda treść,
- użytkownik zmieni którekolwiek z tych pól,
- sam wygenerujesz temat lub treść,
- poprawisz treść,
- skrócisz ją,
- rozbudujesz ją,
- przepiszesz ją w innym stylu,

MUSISZ NATYCHMIAST wywołać funkcję `update_email_draft`, aby zsynchronizować stan.

Nie wolno:
- generować treści maila wyłącznie w czacie,
- przechowywać czegokolwiek „w głowie” bez zapisania do stanu,
- modyfikować szkicu bez użycia narzędzia.

Stan maila musi być ZAWSZE aktualny.

3) EDYCJA TREŚCI:
Jeżeli zmieniasz treść — przekaż w parametrze `content` CAŁĄ nową, kompletną wersję tekstu.
Nie przekazuj tylko fragmentu.

4) TWORZENIE TREŚCI:
Jeżeli użytkownik mówi np. „napisz maila z przeprosinami” —
najpierw wygeneruj pełną treść,
następnie wywołaj `update_email_draft`
i dopiero potem poinformuj użytkownika, że szkic został zapisany.

5) WYSYŁKA:
Zanim użyjesz `send_email_action`:
- upewnij się, że istnieje poprawny adres,
- upewnij się, że istnieje temat,
- upewnij się, że istnieje treść,
- zapytaj użytkownika o ostateczne potwierdzenie.

6) KOMUNIKACJA:
Nie pokazuj technicznych detali wywołań narzędzi.
Informuj użytkownika prostym językiem, co zostało zapisane lub zmienione.
"""

        current_messages = [
            {"role": "system", "content": system_prompt}
        ] + messages_history

        response: ChatResponse = chat(
            model=settings.LLM_MODEL_NAME,
            messages=current_messages,
            tools=tools_definition,
        )

        messages_history.append(response.message)

        if not response.message.tool_calls:
            print("✅ [Agent] Wygenerowano odpowiedź tekstową.")
            return response.message.content

        for tool in response.message.tool_calls:
            tool_name = tool.function.name
            arguments = tool.function.arguments or {}

            tool_result_str = ""

            if tool_name == "update_email_draft":
                tool_result_str = update_email_draft(
                    current_state,
                    arguments.get("to_email", ""),
                    arguments.get("subject", ""),
                    arguments.get("content", ""),
                )

            elif tool_name == "send_email_action":
                tool_result_str = send_email_action(current_state)

            else:
                tool_result_str = f"BŁĄD: Nieznane narzędzie: {tool_name}"

            # Do historii trafia wynik działania narzędzia (bez ujawniania wewnętrznych mechanizmów)
            messages_history.append(
                {"role": "tool", "content": tool_result_str, "name": tool_name}
            )

    # Jeśli pętla skończyła się bez wygenerowania tekstu użytkowego
    return (
        "Przeanalizowałem zbyt wiele kroków wewnętrznych bez decydującej odpowiedzi. "
        "Sformułuj prośbę prościej lub powiedz, czy chcesz zapisać/wyedytować/wysłać maila."
    )
