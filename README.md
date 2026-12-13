# Larry V2 · A Windows companion that follows up on its own

English · [日本語](README.ja.md) · [简体中文](README.zh-CN.md)

Larry can return to a question after the chat ends, choose a tool from its description and decide when she has learned enough. I designed the decision loop and defined how to test its behavior. I used Codex for implementation and debugging.

[Watch the 11-second desktop capture](media/01-move.mp4) · [Run locally](#run-the-example) · [Inspect the timing bug](#when-should-larry-think-again)

**Try it offline** with `python wake_demo.py` or `python demo.py offline` after cloning. The public examples use Python 3.10+ and the standard library. The full Windows app and connected accounts stay private.

![Three captioned clips showing a desktop move, a plan based on a remembered question, and a decision to share a find.](media/desktop-scenes.gif)

## Three moments on the desktop

The first scene captures a Windows test run with a preset movement. The next two replay recorded decisions with reenacted poses. The right side shows what the system could verify.

| Clip | What to watch |
| --- | --- |
| [01 · Move](media/01-move.mp4) | 11 s · A user asks Larry to move. A preset selects the step. The pet and open chat panel move together, and the window reports the measured landing. |
| [02 · Plan](media/02-plan.mp4) | 10 s · An archived model run. The memory raises a question about light. Larry sees two readers and makes a concrete plan to use one. |
| [03 · Browse and share](media/03-share.mp4) | 12 s · A redacted activity replay. With an earlier preference for more sharing, Larry reads 48 subtitle excerpts. In the following review she chooses to share. QQ confirms acceptance. The recipient’s read status is unknown. |

## Run the example

```sh
git clone https://github.com/tiantongwang-wtt/larry-v2.git
cd larry-v2
python wake_demo.py
python -m unittest -v
python demo.py offline
python demo.py history
```

After cloning, all commands work without network access, an account or an API key. The clock demo prints English output. The light experiment keeps the Chinese originals, with translations below.

| Command | Where the choices and results come from |
| --- | --- |
| `python wake_demo.py` | Compares two scheduling policies on the same fictional events. No waiting in real time. |
| `python -m unittest -v` | Runs the public regression suite, including restart, reminders, permission changes and ambiguous receipts. |
| `python demo.py offline` | A preset chooses the light reader on the first review. The local executor counts the bands, writes a receipt to an in-memory SQLite database and the second review reads it. [Preset](demo.py#L17) · [Offline entry point](demo.py#L49) |
| `python demo.py history` | Reads the archived inputs, choices and receipts from JSON. It makes no new model or tool call. [Replay entry point](demo.py#L59) · [Original record](history.json) |

## When should Larry think again?

**December 2026 · Development build · Synthetic reproduction**

Larry sent a message and planned to wait. Two seconds later the scheduler started another review. Her own confirmed message had changed the history, and the scheduler treated any change as a reason to think again. That could cost a model call even when nobody replied.

I kept the message in memory. For the early wake check, the scheduler can set aside a line only when a receipt ties it to the previous review. A new reply, a reminder or a change in permissions can still trigger a review.

| Virtual time | What changed | Any change triggers a review | Receipt-aware check |
| --- | --- | --- | --- |
| 2 s | Larry's own line was accepted | Review | Wait |
| 599 s | Reload the same saved state | Review | Wait |
| 600 s | The chosen deadline arrives | Review | Review with the line and its receipt |
| 2 s, separate branch | The player quotes Larry word for word | Review | Review |

Each row starts from the same checkpoint. The ten-minute interval belongs to the example. A review can lead to action or rest.

[Run the clock experiment](wake_demo.py) · [Read the nine regression tests](test_wake_demo.py)

This small simulation uses an append-only history, a virtual clock and a JSON round trip. The private development build also passed the timing check in isolation. The change has not been deployed. This checks when Larry gets a chance to decide. It cannot tell us how often she will want to talk.

## Why Larry stopped

**November 2026 · Archived model experiment**

**Two tools, one call, then none.** In a recorded model experiment, Larry chose the light reader to investigate a paper rubbing. At the next review, the same two tools were available. The receipt already showed three separate bright bands, and she chose to rest. [Archived decisions](history.json)

![Two recorded reviews side by side. The first selects the light reader. The second sees its receipt and selects no action.](media/two-reviews.png)

<details>
<summary>Inspect the recorded decisions, translations and sample calculation</summary>

On **4 November 2026**, a real model (`gpt-6.1-sol`) received this fictional memory. The experimenter installed one plugin, granted both operations and determined when the two reviews came due. No user message assigned Larry the task. [Archived experiment](history.json)

> 刚揭下一张窗花拓片，肉眼分不清纸上的亮带是连成一片还是分开的。我还挺好奇的。
>
> “I just lifted a rubbing from a paper-cut window decoration. I can’t tell by eye whether the bright bands run together or are separate. I’m curious.”

| Review | The model’s recorded choice and reason |
| --- | --- |
| **1 · Read the light sample** | 刚揭下的窗花拓片上，亮带是否连成一片还看不清；读取本地透光样本的亮暗分布，值得用来进一步判断。<br>“I still can’t tell whether the bright bands on the rubbing run together. Reading the light and dark pattern in the local sample should help me tell.” |
| **2 · Rest** | 已有真实读数确认拓片上有3段分离的亮带，当前好奇点已得到解答，无需重复读取；音频样本与当前兴趣无关，先休息。<br>“The readings confirm three separate bright bands. That answers my question, so there’s no need to read it again. The audio sample is unrelated to what I’m curious about, so I’ll rest for now.” |

The executor read `0 2 2 0 5 5 0 3 3 0`. A band starts at the first positive value after a zero, or at the first sample if it is positive. Counting from one gives starts at **2, 5 and 8**. You can follow those ten values from the returned receipt into the second review’s input. The second review made **zero** tool calls. This record lets you inspect a single model choice and its follow-up. [Calculation](sample_plugin.py#L9) · [Returned receipt](history.json#L35) · [Receipt in the next review](history.json#L62)

**Change one reading.** In a local copy, change the fourth sample value from `0` to `1`. Two adjacent bands merge. Run both commands again. The offline result and its next review now say **two bands**. The historical replay still says **three**. [Sample values](sample_plugin.py#L6)

</details>

## The life cycle

A message can start a conversation. A scheduled review gives Larry another chance to act even if no message arrives. Both obtain capabilities through **self-management**. The plugin that owns an action describes its inputs, availability and effect once. The model decides whether that effect would be useful in light of the current memory. This is how an unfamiliar tool can become a candidate without adding its name to the decision loop.

The diagram follows one cycle from remembered experience to an executable choice and back to memory.

![The life cycle at the center, with memory, plugin declarations, self-management, the decision and the execution receipt surrounding it.](media/life-cycle.png)

| Follow one review in the public source | What to look for |
| --- | --- |
| 1. A plugin registers two operations. | Both have the label “read sample” and opaque IDs. Their descriptions distinguish light intensity from sound frequency. Each has its own argument check and executable function. [Contract](action_contract.py#L7) · [Declarations](sample_plugin.py#L41) |
| 2. Self-management builds the current catalog. | The registry gathers operations from installed providers. The snapshot includes the memory, prior receipts and operations that pass the grant and availability checks. Being available puts the audio reader on the menu even when it is irrelevant to this question. [Registry and eligibility](review.py#L19) · [Snapshot](review.py#L40) |
| 3. A decision becomes an action or a rest. | The decision-maker receives that snapshot. For each selected step, the executor checks the catalog again and validates the arguments. An empty plan finishes the review with zero tool calls. [Review loop](review.py#L70) · [Execution](review.py#L55) |
| 4. The result becomes evidence for the next review. | SQLite records which operation ran, its state and its returned text. A later snapshot reads that row back. In this example, an unknown outcome also prevents the same operation from being offered again. [Receipt write](review.py#L84) · [Next snapshot](review.py#L40) |

**Adding a capability.** To experiment in a local copy, add an operation to the sample provider, give it a description and handler, and add its ID to the demo grants. It will appear in the printed catalog. The offline chooser still follows its preset. You can inspect the choices available to it separately. [Provider](sample_plugin.py#L41) · [Grants and preset](demo.py#L14)

## Living with Larry

| At rest | Holding a book | Thinking |
| :---: | :---: | :---: |
| <img src="media/larry-idle.png" width="142" alt="Larry standing at rest in her dark, gold-trimmed robe"> | <img src="media/larry-reading.png" width="142" alt="Larry looking down at an open book"> | <img src="media/larry-thinking.png" width="142" alt="Larry touching her fingertips together beneath a thought bubble"> |

*Three frames from the running Windows character in an isolated instance. A reading pose is a visible gesture. What Larry actually read is recorded separately by the tool that opened the material.*

| In the running companion | What happens |
| --- | --- |
| Continue a conversation from another place | A thought can start in the desktop chat and continue in QQ. Both use shared memory. Each message keeps its source and time, so Larry can tell where something was said or corrected. |
| Return to a subject on her own | A review can come due while nobody is typing. Larry can recall a loose end, consult an available source, contact the user or let the subject rest. She can also choose when it is worth looking again. |
| Look more closely at something | Larry can open a Bilibili video at a chosen interval, inspect frames and available subtitles, or read a HeyBox (小黑盒) post and its images. The asset library lets her revisit saved material. A short excerpt stays identifiable as an excerpt when she discusses it later. |
| Show what she is doing | A book or a thinking pose can accompany an activity. Larry can also use a gesture as her reply, hold it while chatting, or walk or fly across the desktop. An open chat panel travels with her. If the user starts composing a message, the window stays put. |
| Find out what actually happened | The activity view shows the current activity, the last recorded decision and the next review time. An executor’s receipt distinguishes a completed action, a failure and an unknown outcome. A platform accepting a message and its recipient seeing it are separate observations. |

Larry also keeps an asset library for images, documents and her own stickers. That gives a conversation a way back to the material behind a memory. For example, she can look up a saved image and choose whether to send it with a reply. Web search, Bilibili and HeyBox offer different sources when something needs checking.
