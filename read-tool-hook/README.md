# Read Tool Hook — Claude Code Pre-Tool-Use Hook

Blocks reading of sensitive files (.env, .pem, .key, secrets, credentials, tokens).

## Install

```bash
mkdir -p ~/.claude/hooks && cp read_tool_hook.py ~/.claude/hooks/
```

Add to `~/.claude/settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Read",
        "hooks": [
          { "type": "command", "command": "python3 ~/.claude/hooks/read_tool_hook.py" }
        ]
      }
    ]
  }
}
```

## License

MIT
