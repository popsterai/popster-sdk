# Popster.ai SDK

[Popster.ai](https://popster.ai) prepares, reviews and publishes social media posts, and brings their comments and statistics together. This repository has the `popster` command, the Python client and the agent skills. It is also the public tracker for bugs and ideas about all of Popster.ai.

## Set up your agent

Paste this into Claude Code, Codex, Cursor or another agent that can run commands:

> Set up Popster.ai for me. Follow https://popster.ai/docs/agent-setup.md

**Agents:** follow [that guide](https://popster.ai/docs/agent-setup.md). It covers the working folder, this command, the skills, the sign-in and the MCP server. All documentation is in [llms.txt](https://popster.ai/llms.txt).

## Install only the command

You need Git and [uv](https://docs.astral.sh/uv/getting-started/installation/).

```sh
uv tool install 'git+https://github.com/popsterai/popster-sdk@stable'
popster login
popster whoami
```

`stable` is always the newest release. The command looks for a new release once a day in the background. The next command installs it, with the skills of the working folder. Set `POPSTER_NO_UPDATE=1` to turn this off.

Put a post in the review queue:

```sh
popster channels
popster post --channel CHANNEL_ID --text 'Fresh bread at seven.' \
  --file bread.jpg --alt 'Three loaves on a wooden table' --at 2027-03-05T08:00:00+01:00
```

An upload goes on after a lost connection of up to 5 minutes. When it stops, run the same command again within an hour: a file of 16 MiB or more continues where it stopped.

Copy a complete workspace, with its data and media, to a folder. This needs the role admin:

```sh
popster export ./workspace-export
```

The [command reference](https://popster.ai/docs/sdk/) lists the commands.

## Python

```sh
uv add 'popster-sdk @ git+https://github.com/popsterai/popster-sdk@stable'
```

```python
from pathlib import Path

from popster_sdk import PopsterClient

with PopsterClient.from_env() as popster:
    channels = [channel.id for channel in popster.list_channels()]
    picture = popster.upload_media(Path("bread.jpg"))
    post = {
        "kind": "image",
        "channels": channels,
        "text": "Fresh bread at seven.",
        "media": [{"id": picture.id, "alt_text": "Three loaves on a wooden table"}],
        "stage": "review",
        "client_ref": "bread-2027-03-05",
    }
    if not popster.check_publication(post).problems:
        print(popster.create_publication(post).publication.id)
```

Set `stage`: a post without it is published. `from_env` uses `POPSTER_API_TOKEN` when it is set, else the sign-in of `popster login`. The methods are in [_operations.py](popster_sdk/_operations.py) and [client.py](popster_sdk/client.py), the models in [models.py](popster_sdk/models.py), and the contract in [openapi.json](openapi.json). A method takes a model or a mapping. When a request fails, look at `PopsterError.status_code` and `PopsterError.problems`.

## Report a problem or an idea

Search the documentation and known issues with `popster reports --search 'upload stops'`. Use `popster report --body 'An upload stops at 70 percent. Retrying works.'` to preview a private report. Review it before repeating with `--send PREVIEW_ID`. Run `popster reports` to check for replies. The [reporting guide](https://popster.ai/docs/feedback/) explains agent permissions and how to follow an issue.

Use `popster feedback` only when you want to post on the [public GitHub board](https://github.com/popsterai/popster-sdk/issues).

For a security problem, skip search and select **Security** in [Reports](https://app.popster.ai/reports) or use `popster report --kind security --body -`. These reports stay private and skip matching, AI review and GitHub.

## License

[MIT](LICENSE). Maintainers: read [AGENTS.md](AGENTS.md).
