// Diktat-Aufräumer: schickt den Rohtext an den lokalen llama-server und
// räumt ihn dort auf. Bei jedem Problem kommt der Rohtext unverändert
// zurück (Entscheidungen 34 und 47: Server aus oder zu langsam -> Rohtext).
//
// Diese Datei wird NICHT automatisch aktiv. Zum Einschalten später nach
// ~/.config/hex/hex.config.ts kopieren und in Hex unter „Output" die
// Netzwerk-Erlaubnis für genau diesen Dateiinhalt erteilen.
// Anleitung: docs/hex-anbindung.md
import { defineHexConfig } from "@hex/commands"

// Einzige Stelle für die Serveradresse. Die Tests unter hex/ ersetzen
// diese Zeile durch einen anderen Port, sonst nichts.
const SERVER_URL = "http://127.0.0.1:8080/v1/chat/completions"
const SYSTEM_PROMPT = "Räume das Diktat auf. Gib nur den aufgeräumten Text aus. Schreibweise der Begriffe: Claude; Claude Code; CLAUDE.md (verhört: cloud.md); AGENTS.md (verhört: agents.md); SKILL.md; Skill; Skills; Codex; Gemini; Antigravity (verhört: Anti-Gravity); OpenCode (verhört: Open Code); Cursor; Copilot; Ollama (verhört: Olama); DeepSeek; MCP (verhört: Mcps); MCPs; Hex (verhört: Hacks); Herdr (verhört: Herr der); Parakeet; Grilling; Prompt; Token; LoRA (verhört: LoRa); QLoRA (verhört: CoolORA, Colora, QLORARA, Q LoRa); Fine-Tuning; feintunen; Qwen; llama.cpp; llama-server; GGUF; Hugging Face; PEFT; TRL; bitsandbytes; MLflow; Lookup-Decoding; Encoder; Benchmark; Latenz; WER; YOLO (verhört: JOLO); OCR; PyTorch; NumPy; pandas; scikit-learn (verhört: SkyKit); Jupyter; Machine Learning; GitHub; GitHub Actions; Repo; Repos; Commit; Branch; Pull Request; README; CI/CD (verhört: CICD); Python; uv; conda; npm; TypeScript; shadcn/ui (verhört: Schatzian); Rust; C++ (verhört: CPP); JSON; Markdown (verhört: MD); CLI; API; Docker; Cloud Run; Terminal; Linux; Ubuntu; GNOME; Wayland; systemd; SSH; VPS; GPU; CUDA; Vulkan; VRAM; LinkedIn; GRIPS (verhört: Grips); Mobbin (verhört: Mobbing); BAföG; Telegram."
// Lange Diktate brauchen mehr Zeit (Entscheidung 47).
const ABBRUCH_MS = 1000
const ABBRUCH_LANG_MS = 3000
const LANG_AB_WOERTERN = 61

export default defineHexConfig({
  transformations: {
    "diktat-aufraeumen": {
      name: "Diktat aufräumen (lokales Modell)",
      description:
        "Rohtext an den lokalen llama-server schicken; nach 1 s (über 60 Wörter: 3 s) oder bei Fehlern bleibt der Rohtext stehen.",
      // Hex darf erst nach unserer eigenen Grenze abbrechen, sonst
      // käme Hex' Abbruch (Standard 1000 ms) unserem zuvor bzw. liefe ihm zuwider.
      timeout: 5000,
      transform: async (text: string) => {
        if (!text || !text.trim()) {
          return text
        }
        const woerter = text.trim().split(/\s+/).length
        const grenze = woerter >= LANG_AB_WOERTERN ? ABBRUCH_LANG_MS : ABBRUCH_MS
        const controller = new AbortController()
        const timer = setTimeout(() => controller.abort(), grenze)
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
              max_tokens: 3 * woerter + 64,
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
          // Server aus, zu langsam (Abbruch an der Grenze) oder Antwort unverständlich.
          return text
        } finally {
          clearTimeout(timer)
        }
      },
    },
  },
})
