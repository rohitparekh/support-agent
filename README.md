# Deskhand: an AI support assistant

A support assistant for a small bike shop. It decides which tools to use, asks before it changes anything, and shows every step it took. All names and data are invented.

**Status:** demo project. It has been tested with scripted and stand-in answers, not yet with the live Claude API. The screenshots show demo mode.

![The agent waiting for approval before a refund](docs/approval.png)

![The finished answer and the activity log](docs/answer.png)

![The evaluation page](docs/evaluation.png)

## Features

- Chat in plain language
- Tools for orders, bookings, policy search and email drafts (drafts are never sent)
- Plans tasks with several steps
- Refunds and cancellations wait for your approval
- Policy answers quote the passage they came from
- Says when something fails or is not found
- Activity log of every question, tool call and result
- Evaluation page that compares two prompts on tool choice, time and cost

## Run it

You need Python 3.10 or newer.

```bash
python -m agent --demo      # no API key or packages needed; answers follow fixed rules
```

For real answers:

```bash
pip install -r requirements.txt
ant auth login              # or set ANTHROPIC_API_KEY in .env (cp .env.example .env)
python -m agent
```

Use of the API costs money. The `ant` command line tool is described at https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart.

Open http://127.0.0.1:8000.

## Tests

```bash
python -m unittest discover
```

## How it works

| Path | Contents |
|---|---|
| `agent/loop.py` | The agent loop and the approval step |
| `agent/tools.py` | Tool definitions and what they do |
| `agent/search.py` | Keyword search over the policy documents |
| `agent/claude.py` | Claude API calls and error messages |
| `agent/demo.py` | The scripted stand-in used by demo mode |
| `agent/evaluate.py` | The evaluation run |
| `agent/server.py`, `web/` | Local web server and interface |
| `data/` | Sample orders, bookings and policies |

## Design decisions

- **Approval is enforced in code.** The loop holds back tools that change data, whatever the model says.
- **The loop has a step limit,** so it cannot run forever.
- **No database.** Sample data is read from JSON files and changes stay in memory.
- **Keyword search, not embeddings.** It is simple, needs no second service and is enough for a few short documents.

## Known limits

- One shared conversation, on your own computer only. There is no login.
- Data changes are lost when the server stops.
- Keyword search misses passages that use different words from the question.
- The evaluation checks which tools were used, not whether the answer is good.
- Demo mode results say nothing about AI quality.
