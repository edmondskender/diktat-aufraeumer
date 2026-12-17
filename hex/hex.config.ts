// Diktat-Aufräumer: schickt den Rohtext an den lokalen llama-server und
// räumt ihn dort auf. Bei jedem Problem kommt der Rohtext unverändert
// zurück (Entscheidung 34: Server aus oder über 1 s -> Rohtext).
//
// Diese Datei wird NICHT automatisch aktiv. Zum Einschalten später nach
// ~/.config/hex/hex.config.ts kopieren und in Hex unter „Output" die
// Netzwerk-Erlaubnis für genau diesen Dateiinhalt erteilen.
// Anleitung: docs/hex-anbindung.md
import { defineHexConfig } from "@hex/commands"

// Einzige Stelle für die Serveradresse. Die Tests unter hex/ ersetzen
// diese Zeile durch einen anderen Port, sonst nichts.
const SERVER_URL = "http://127.0.0.1:8080/v1/chat/completions"
const SYSTEM_PROMPT = "Räume das Diktat auf. Gib nur den aufgeräumten Text aus."
const ABBRUCH_MS = 1000

export default defineHexConfig({
  transformations: {
    "diktat-aufraeumen": {
      name: "Diktat aufräumen (lokales Modell)",
      description:
        "Rohtext an den lokalen llama-server schicken; nach 1 s oder bei Fehlern bleibt der Rohtext stehen.",
      // Hex darf erst nach unserer eigenen 1-s-Grenze abbrechen, sonst
      // käme Hex' Abbruch (Standard 1000 ms) unserem zuvor bzw. liefe ihm zuwider.
      timeout: 5000,
      transform: async (text: string) => {
        if (!text || !text.trim()) {
          return text
        }
        const controller = new AbortController()
        const timer = setTimeout(() => controller.abort(), ABBRUCH_MS)
        try {
          const antwort = await fetch(SERVER_URL, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              messages: [
                { role: "system", content: SYSTEM_PROMPT },
                { role: "user", content: text },
              ],
              temperature: 0,
              // Notbremse gegen Endlos-Antworten, wie in scripts/laufen.py.
              max_tokens: 3 * text.trim().split(/\s+/).length + 64,
              cache_prompt: true,
              chat_template_kwargs: { enable_thinking: false },
            }),
            signal: controller.signal,
          })
          if (!antwort.ok) {
            return text
          }
          const daten = await antwort.json()
          const wahl =
            daten && daten.choices && daten.choices[0] && daten.choices[0].message
              ? daten.choices[0].message.content
              : null
          if (typeof wahl !== "string") {
            return text
          }
          const sauber = wahl.trim()
          if (!sauber) {
            return text
          }
          // Verdächtig lang (Modell antwortet, statt aufzuräumen): Rohtext behalten.
          if (sauber.length > 1.5 * text.length) {
            return text
          }
          return sauber
        } catch {
          // Server aus, zu langsam (Abbruch nach 1 s) oder Antwort unverständlich.
          return text
        } finally {
          clearTimeout(timer)
        }
      },
    },
  },
})
