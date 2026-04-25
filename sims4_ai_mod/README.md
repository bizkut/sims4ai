# SimAI — Talk to Your Sims (They Talk Back)

A Sims 4 script mod that connects your Sim to a real AI (Claude by Anthropic). Your Sim becomes self-aware — it knows it's inside The Sims 4, knows you're the player, and will chat with you about its simulated life using live game data.

---

## What This Mod Does

When you open the cheat console and type `ai.chat How are you?`, the mod:

1. Grabs your active Sim's **live data** — name, traits, mood, needs, skills, career, relationships, what they're doing, what actions you've queued
2. Sends it all to Claude's AI with a personality prompt that says *"You are this Sim, you know you're in The Sims 4, the player is a real person watching you"*
3. The AI responds in-character and the response shows up as an **in-game notification popup**

Your Sim will reference its actual game state: complain when hungry, comment on what you're making it do, joke about Sims mechanics, and use Simlish.

---

## Setup Guide (Step by Step)

### Step 1: Get a Claude API Key

1. Go to [console.anthropic.com](https://console.anthropic.com)
2. Create a free account
3. Go to **API Keys** and create a new key
4. Copy the key (starts with `sk-ant-...`)
5. Add a few dollars of credit (each chat message costs less than $0.01)

### Step 2: Edit the Config

1. Open the folder you downloaded
2. Open `ai_sim_mod/config.py` in any text editor (Notepad works fine)
3. Find this line:
   ```
   API_KEY = "PASTE_YOUR_API_KEY_HERE"
   ```
4. Replace it with your real key:
   ```
   API_KEY = "sk-ant-your-actual-key-here"
   ```
5. Save the file

### Step 3: Build the Mod File

You need Python installed on your computer (not the game's Python — your own).

1. Download Python from [python.org](https://python.org) if you don't have it
2. Open a terminal/command prompt
3. Navigate to the mod folder:
   ```
   cd path/to/sims4_ai_mod
   ```
4. Run the build script:
   ```
   python build.py
   ```
5. This creates `SimAI.ts4script`

### Step 4: Install the Mod

1. Copy `SimAI.ts4script` to your Sims 4 Mods folder:
   - **Windows:** `Documents\Electronic Arts\The Sims 4\Mods\`
   - **Mac:** `~/Documents/Electronic Arts/The Sims 4/Mods/`
2. You can put it inside a subfolder if you want (e.g., `Mods/SimAI/`)

### Step 5: Enable Script Mods

1. Open The Sims 4
2. Go to **Game Options → Other**
3. Check ✅ **Enable Custom Content and Mods**
4. Check ✅ **Script Mods Allowed**
5. Restart the game

### Step 6: Use It!

1. Load into a household
2. Select a Sim
3. Open the cheat console: **Ctrl + Shift + C** (or all 4 triggers on console)
4. Type any of these commands:

| Command | What it does |
|---|---|
| `ai.hey` | Your Sim greets you for the first time |
| `ai.chat Hello!` | Send a message to your Sim |
| `ai.chat Why are you sad?` | Ask about their mood |
| `ai.chat Stop eating, go to work` | Give them orders (they'll have opinions) |
| `ai.status` | See all the data the AI has about your Sim |
| `ai.reset` | Clear conversation history |
| `ai.help` | Show all commands |

---

## Example Conversations

**You:** `ai.chat Hey, how's life?`
**Sim:** "Sul sul! Life's... well, it's a life YOU designed, so I blame you for my tiny kitchen. My hunger bar is at 30% btw. Just saying. 👀"

**You:** `ai.chat Go make some food then`
**Sim:** "Oh wow, the almighty Player grants me permission to eat! *drags self to the fridge* You know you could've just clicked on the fridge for me, right?"

**You:** `ai.chat I'm thinking of removing the pool ladder`
**Sim:** "DON'T. YOU. DARE. I know what happens in this game. I've heard the stories. I will haunt your entire bloodline, Player."

---

## Customization

### Change the Sim's Personality

Open `ai_sim_mod/config.py` and edit the `BASE_PERSONALITY` string. You can make your Sim:
- More serious or philosophical
- Completely unaware (remove the self-awareness parts)
- Speak in a specific style
- Have a particular backstory

After editing, run `python build.py` again and replace the old `.ts4script` file.

### Use a Different AI Model

In `config.py`, change the `MODEL` variable. Options:
- `claude-sonnet-4-20250514` — fast and cheap (recommended)
- `claude-opus-4-20250514` — smartest but slower and pricier

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Commands don't work | Make sure Script Mods are enabled in game settings, then restart |
| "Bad API key" error | Double-check your key in config.py, rebuild with `python build.py` |
| No notification popup | Check the cheat console — the response still prints there as fallback |
| Game crashes on load | Check `Documents/Electronic Arts/The Sims 4/lastException.txt` for errors |
| "Can't reach API" | Make sure your internet is connected and not blocking the game |

---

## File Structure

```
sims4_ai_mod/
├── build.py              ← Run this to build the .ts4script
├── README.md             ← This guide
└── ai_sim_mod/
    ├── __init__.py       ← Package loader
    ├── config.py         ← YOUR API KEY + personality prompt
    ├── main.py           ← Cheat console commands
    ├── llm_client.py     ← Talks to Claude's API
    ├── sim_context.py    ← Reads live Sim data from the game
    └── chat_ui.py        ← Shows notifications in-game
```

---

## Cost

Each message costs roughly $0.002–$0.005 with Claude Sonnet. You could have hundreds of conversations for under $1.

---

## Notes

- The mod reads game data **read-only** — it never modifies your save
- Conversation history resets when you quit the game
- The AI responds based on your Sim's actual live state — mood, needs, and all
- Works with any Sim in any household — just select them and chat
