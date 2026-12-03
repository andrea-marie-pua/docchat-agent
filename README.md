# Docchat: a starting point for Project 4

This is our Project 3 solution. You can use it instead of your own code for
[Project 4](https://csci40.rtealwitter.com/projects/04_agents/project.html).
It has the chat loop, conversation history, and the calculate, ls, cat, and grep
tools. You'll add the editing tools and Git commits in Project 4.

Open this folder in VS Code and publish it as a new repository named `docchat-agent`.
Activate a Python 3.11+ environment, then run:

```bash
python -m pip install -r requirements.txt
python -m pip install -e .
python -m pytest --doctest-modules chat.py tools
python demo.py
chat
```

The tests and demo work without an API key. In `chat`, try `/ls .` or
`/calculate "6 * 7"`. To ask the model a question, copy `.env.example` to `.env`
and replace the placeholder with your Groq key. Keep `.env` out of Git; the
included `.gitignore` handles that.

Start with `Chat.send_message` in `chat.py`: it sends the conversation, executes
requested tools, and returns their results to the model. The `functions` dictionary
and `tool_specs` list connect those requests to the functions in `tools/`.
`tools/safe.py` contains the shared path check you'll reuse for your editing tools.

Follow the Project 4 page to create your `agent-work` branch and add `gitpython`.
Install the finished project in this same environment so the `chat` command uses
your changes.



## Project 4: AI Coding Agent

For this project, I added four new tools to DocChat: `doctests`, `write_file`, `write_files`, and `rm`. These allow the agent to edit and delete files, run doctests, and commit changes to Git. I also added a check to make sure the agent is running in a Git repository and reads AGENTS.md if it exists.

### Testing

I tested the tools in a temporary Git repository without using a live API. For example, I used `write_file` to create a Python file called `passing.py` with the following function:

```python
def double(x):
    """Double a number.

    >>> double(2)
    4
    """
    return x * 2
```

The doctest returned:

```text
1 test in 2 items.
1 passed.
Test passed.
```

The Git commit message was:

```text
[docchat] Add passing test
```

I also tested failing doctests, writing multiple files, deleting files using a glob, and rejecting unsafe paths. I used a fake model response to test whether the agent could execute an editing tool and return its result with the correct tool_call_id.

### Extra Credit

I completed both the repair loop and patching extensions.

For the repair loop, I tested whether the agent could fix a failing doctest without changing the original expected answer. I also tested cases where the doctests already passed and where the agent attempted to change the expected answer.

For patching, I tested editing a single file, writing and patching files in the same batch, and rejecting invalid patches without making changes to the other files.

All of my local agent and extra-credit checks passed. One of the original grep doctests failed because of Windows symbolic link permissions.