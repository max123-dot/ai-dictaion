import re
import requests

DEFAULT_SYSTEM_INSTRUCTIONS = """You clean up raw speech-to-text transcripts for a dictation app. Output ONLY the cleaned text,
with no preamble, quotes, or commentary.

DO: remove filler words and verbal tics (um, uh, like, you know, sort of, I mean); remove false
starts and self-corrections, keeping only the final thing the speaker landed on; fix
capitalization, spelling, and punctuation; fix obvious grammar slips.

DO NOT: add any idea, fact, detail, or word the speaker did not say; remove real content
(facts, names, numbers, requests); summarize, shorten, or expand; change the speaker's tone,
wording, or level of formality. Keep their voice. Keep the length about the same.
If something is ambiguous or clearly misheard, leave it as-is rather than guessing."""

class TextCleaner:
    def __init__(self, ollama_url="http://localhost:11434", model_name="llama3.2"):
        self.ollama_url = ollama_url
        self.model_name = model_name
        self.system_instructions = DEFAULT_SYSTEM_INSTRUCTIONS
        self.enabled = True

    def clean_text(self, raw_text: str) -> str:
        if not raw_text or not raw_text.strip():
            return ""

        if not self.enabled:
            return raw_text

        # 1. Try local Ollama LLM
        ollama_result = self._clean_with_ollama(raw_text)
        if ollama_result:
            return ollama_result

        # 2. Fallback to built-in offline Python speech cleaner
        return self._clean_offline_fallback(raw_text)

    def _clean_with_ollama(self, raw_text: str) -> str | None:
        try:
            payload = {
                "model": self.model_name,
                "prompt": f"{self.system_instructions}\n\nTranscript: {raw_text}",
                "stream": False,
                "options": {
                    "temperature": 0.1
                }
            }
            resp = requests.post(f"{self.ollama_url}/api/generate", json=payload, timeout=5)
            if resp.status_code == 200:
                cleaned = resp.json().get("response", "").strip()
                # Strip leading/trailing quotes if LLM added them
                if (cleaned.startswith('"') and cleaned.endswith('"')) or (cleaned.startswith("'") and cleaned.endswith("'")):
                    cleaned = cleaned[1:-1].strip()
                return cleaned if cleaned else None
        except Exception as e:
            print(f"[TextCleaner] Ollama connection skipped/failed: {e}")
        return None

    def _clean_offline_fallback(self, text: str) -> str:
        """
        Fast offline regex-based filler word remover and grammar slip cleaner.
        Used if Ollama is not running.
        """
        cleaned = text

        # Remove filler words case-insensitively
        fillers = [
            r'\b[uU]m+[\s,.]*',
            r'\b[uU]h+[\s,.]*',
            r'\b[eE]rr+[\s,.]*',
            r'\b[aA]h+[\s,.]*',
            r'\b[yY]ou know[\s,.]*',
            r'\b[iI] mean[\s,.]*',
            r'\b[sS]ort of[\s,.]*',
            r'\b[kK]ind of[\s,.]*',
            r'\b[lL]ike,\s+'
        ]
        for pattern in fillers:
            cleaned = re.sub(pattern, '', cleaned)

        # Remove immediate duplicated words ("the the" -> "the")
        cleaned = re.sub(r'\b(\w+)\s+\1\b', r'\1', cleaned, flags=re.IGNORECASE)

        # Clean up double spaces or floating punctuation
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        cleaned = re.sub(r'\s+([,.?!])', r'\1', cleaned)

        # Capitalize first letter
        if cleaned and cleaned[0].islower():
            cleaned = cleaned[0].upper() + cleaned[1:]

        return cleaned
