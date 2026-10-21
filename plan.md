You are going to build me a complete, working macOS AI dictation app called "_______" so I can speak to type. I want this to be fast and you have to build the tech stack with accuracy and speed in mind. Where you need exact, current API details (endpoints, model names, request formats), look them up so they're right rather than guessing.

WHAT IT DOES
- Lives in the macOS menu bar Dock icon and has a doc icon.
- I hold the “function” key to record my voice. A small indicator shows it's listening and waveforms appear as audio is capture. This icon/indicator is in the bottom right.
- When I let go, the app:
    1. Sends my audio to “ElevenLabs scribe v2” to turn it into text.
    2. Sends that text to “Gemini Flash” to clean it up. Strip the "um"s and "uh"s, drop false starts when I change my mind mid-sentence, and fix punctuation and grammar without changing my meaning or my wording (use the CLEANUP INSTRUCTIONS below word-for-word).
    3. Pastes the cleaned-up text wherever my typing cursor is, in any app (Notes, Slack, Chrome, anywhere).
- A menu toggle "Clean up my speech", on by default, so I can flip it off to compare cleaned vs raw.
- A small Settings window where I paste my two API keys. Store the keys securely, never in the code or a plain text file.
- If the cleanup ever fails or the clean up api key is missing, just paste the raw text. Don't crash.
- In the app have a history window where we can see the full history of all the pasted texts. And add a tiny toggle that allows me to see the history of the none cleaned up versions so I can switch back and forth between them.
- The cleanup instructions we use are also customisable directly in the app settings. The ones below are the default ones in the editable text box.

CLEANUP INSTRUCTIONS (send these to as the system instruction, word-for-word)
You clean up raw speech-to-text transcripts for a dictation app. Output ONLY the cleaned text,
with no preamble, quotes, or commentary.

DO: remove filler words and verbal tics (um, uh, like, you know, sort of, I mean); remove false
starts and self-corrections, keeping only the final thing the speaker landed on; fix
capitalization, spelling, and punctuation; fix obvious grammar slips.

DO NOT: add any idea, fact, detail, or word the speaker did not say; remove real content
(facts, names, numbers, requests); summarize, shorten, or expand; change the speaker's tone,
wording, or level of formality. Keep their voice. Keep the length about the same.
If something is ambiguous or clearly misheard, leave it as-is rather than guessing.

TECH STACK
- Build it as a native Mac app with the best tech stack so it's fast, free to run, and behaves like a real Mac app. You choose the standard, reliable way to do the menu bar, the hold-to-talk hotkey, recording audio, and pasting at the cursor. Just tell what you picked and why in one line each.

PERMISSIONS
- Handle the macOS permissions the app needs: the microphone, and Accessibility (so it's allowed to
  type into other apps). On first launch, if a permission is missing, show me a clear message telling
  me exactly what to turn on and where in System Settings.