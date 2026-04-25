"""
llm_client.py — Handles communication with Claude's API.

Uses urllib (available in Sims 4's Python 3.7) instead of requests.
Runs API calls in background threads to avoid freezing the game.
"""

import json
import threading
import urllib.request
import urllib.error

from . import config

# Conversation history kept in memory for the session
_conversation_history = []
MAX_HISTORY = 10  # keep last N message pairs


def clear_history():
    """Reset the conversation history."""
    global _conversation_history
    _conversation_history = []


def send_message_async(system_prompt, user_message, callback):
    """
    Send a message to the Claude API in a background thread.

    Args:
        system_prompt: Full system prompt (personality + sim context)
        user_message:  What the player typed
        callback:      Function to call with the response string
    """
    def _worker():
        try:
            response_text = _make_api_call(system_prompt, user_message)
            callback(response_text)
        except Exception as e:
            callback(f"*scratches head* ...something went wrong: {e}")

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()


def _make_api_call(system_prompt, user_message):
    """
    Synchronous API call to Claude. Returns response text.
    """
    global _conversation_history

    # Add the player's message to history
    _conversation_history.append({
        "role": "user",
        "content": user_message,
    })

    # Trim history to keep context window small
    if len(_conversation_history) > MAX_HISTORY * 2:
        _conversation_history = _conversation_history[-(MAX_HISTORY * 2):]

    payload = {
        "model": config.MODEL,
        "max_tokens": config.MAX_TOKENS,
        "system": system_prompt,
        "messages": list(_conversation_history),
    }

    data = json.dumps(payload).encode('utf-8')

    req = urllib.request.Request(
        config.API_URL,
        data=data,
        headers={
            'Content-Type': 'application/json',
            'x-api-key': config.API_KEY,
            'anthropic-version': '2023-06-01',
        },
        method='POST',
    )

    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            result = json.loads(response.read().decode('utf-8'))
            if 'content' in result and len(result['content']) > 0:
                reply = result['content'][0].get('text', '*confused Simlish noises*')
            else:
                reply = '*stares blankly in Simlish*'
    except urllib.error.HTTPError as e:
        if e.code == 401:
            reply = "[SimAI Error] Bad API key! Open ai_sim_mod/config.py and paste your real key."
        elif e.code == 429:
            reply = "Ugh, my brain is overloaded... try again in a sec, Player. *rubs temples*"
        elif e.code == 400:
            reply = "[SimAI Error] Bad request — check config.py settings."
        else:
            reply = f"[SimAI Error] HTTP {e.code}. Check your internet connection."
    except urllib.error.URLError:
        reply = "[SimAI Error] Can't reach the API. Is your internet on?"
    except Exception as e:
        reply = f"*glitches out* Something broke: {str(e)[:80]}"

    # Add the AI's reply to history
    _conversation_history.append({
        "role": "assistant",
        "content": reply,
    })

    return reply
