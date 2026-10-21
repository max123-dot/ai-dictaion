# Maxflowz — Hold-to-Talk AI Dictation (Linux)

Speak anywhere, text gets typed at your cursor.

## How to use

1. **Launch:** click **Maxflowz** in your app grid, or run `./maxflowz.sh`.
   Nothing pops up — the app lives quietly in the tray.
2. **Dictate:** **hold the `Alt` key**, speak, then **release**.
   - Only a small mic pill with live waveform appears bottom-right while listening.
   - On release it transcribes locally (Faster-Whisper), cleans up filler
     words ("um", "uh", false starts), and pastes at your cursor via Ctrl+V.
   - The text is also left in your clipboard, so plain Ctrl+V always works.
3. **Tray menu:** toggle "Clean up my speech", open History / Settings /
   Control Panel, quit.
4. **History window:** every dictation is saved; flip "Show Raw Speech" to
   compare raw vs cleaned. **Settings window:** change hotkey
   (Alt/Super/Ctrl/Shift/F12/Space), microphone, speech model, cleanup prompt.

## Requirements (all already working on this machine)

- Mic access for your user (PipeWire/ALSA) — verified.
- Membership in the `input` group (for the global hotkey) — verified.
- `wl-copy` (clipboard) + `ydotoold` running (paste keystroke) — verified.
- Python deps install automatically via `./maxflowz.sh`
  (`faster-whisper`, `PyQt6`, `sounddevice`, `evdev`, …).
  First launch downloads the `base.en` speech model (~150 MB, one time).

## Troubleshooting

- **Nothing happens on Alt:** open Settings and pick another hotkey.
  (The tray → 🎛️ Show Control Panel gives you a hold-to-talk button too.)
- **Empty result / "Nothing heard":** check mic in Settings → system volume,
  speak louder/longer than ~1 second.
- **Text in clipboard but not pasted:** click the target input box first, then
  press Ctrl+V. On Wayland, paste is simulated with `ydotool`
  (needs the `ydotool` user service running).
- **No tray icon:** normal on GNOME — use the Maxflowz control window.
