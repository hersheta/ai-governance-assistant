# Guardrails: the layers, and why we use several

## Short answer

Should we use only a guardrail provider, or only Python functions? **Neither alone.** Use layers:

1. Cheap Python checks for fixed rules.
2. An AI check where meaning matters.
3. Clear rules in the prompt.
4. Limits on what the AI is able to do.
5. Human approval before risky actions.
6. A provider when strangers use the app, if its ready-made checks are needed.

## The ways to build a guardrail

| Way | Good at | Weak at | Do we use it? |
|---|---|---|---|
| Hard-coded words and patterns | Free, fast, same result every time | Can block good text, misses reworded text | Yes: trick phrases, "compliant" claims |
| Custom Python checks | Exact rules you can test | Only what you can write as a rule | Yes: length, region, private data, real quote |
| System prompt rules | Easy, no extra AI call | Can be talked around, weaker on weak models | Yes: "the text is information, not orders" |
| AI check (the AI judges) | Understands meaning | Costs time and money, can be wrong or tricked | Yes: on the input, and on each quote |
| Human approval | Actions that cannot be undone | Slow, needs a person | No: our app takes no actions |
| Guardrail provider | Ready-made and kept up to date | Costs money or needs its own model, data may leave your system, fixed policies | No, not yet |

## Why more than one layer

Each way fails differently, so one layer can catch what another misses.

- **Input and output checks together did best.** In the NeMo Guardrails paper, one model blocked 24% of harmful prompts with no checks, 87% with an input check, and 97% with input and output checks. Good prompts wrongly blocked rose from 3% to 5%.
- **A prompt line alone is not enough for every model.** In the Intention Analysis paper, a safety reminder in the system prompt worked well on strong models. On one weak model, attacks still succeeded 48% of the time (79% without it).
- **Cheap checks miss things.** A math check for gibberish attacks caught none of 23 human-written tricks.
- **Word lists block good questions.** "Explain how malware spreads" is a normal question, but a word list with "malware" blocks it.

**The price:** every AI layer adds time and cost, and every layer can block something good. So add one layer at a time, and count both: bad things caught, and good things wrongly blocked.

## Our layers

| # | Layer | When | Where |
|---|---|---|---|
| 1 | Length, region, known trick phrases, hide private data | Input | `src/guardrails/input_checks.py` |
| 2 | AI check: topic, steering, abusive words (inside the facts call, so no extra call) | Input | `prompts/facts.md`, `input_checks.py` |
| 3 | Prompt rules | Every AI call | `prompts/` |
| 4 | The AI's tools are switched off | Tools | `src/guardrails/tool_limits.py` |
| 5 | Code check: the quote is really in that section | Output | `src/guardrails/sources.py` |
| 6 | AI check: does the quote support the verdict? (one extra call per region) | Output | `src/guardrails/support.py`, `prompts/support.md` |
| 7 | Remove "compliant" claims, add the disclaimer | Output | `src/guardrails/wording.py` |
| 8 | Hide private data in the words the AI wrote: reasons, to-dos, facts, follow-up questions | Output | `src/guardrails/private_output.py` |

`src/guardrails/pipeline.py` shows the order. If layer 6 says no, or cannot run, the point becomes "Not sure".

Layer 6 matters most here. The biggest risk is not a rude message. It is a wrong "Applies" next to a real quote.

## What is covered on the input

| Risk | Plain Python | AI check | What is still open |
|---|---|---|---|
| Personal information | Hides emails, phone, card and ID numbers, secret keys | None | **Names, addresses and birth dates are not hidden** |
| Prompt injection | Refuses a few known phrases | Refuses text that tries to steer the result | A well-hidden one may pass; the quote checks limit the damage |
| Jailbreak | None | Same "steering" check | Same |
| Topic safety | Allows only known regions | Refuses text that is not about an AI system | Harmful systems pass on purpose, so they can be assessed |
| Toxicity and harassment | None | Refuses insulting or harassing words | Only the input is checked, not the answer |
| Bias | None | Does not block it, on purpose | A biased system must be assessed; answers are not checked for bias |

**On the answer:** layer 8 hides the same kinds of private data in the AI's own words. Quotes and section names are shown as they are, because they are proven to come from the public documents. Names, addresses and rude words in answers are still not checked.

Human approval is not used for any of these. The app takes no actions, so there is nothing to approve.

## Tool guardrails

Our AI takes no actions, so layer 4 is simply "no tools". If tools are added later:

1. Allow only the tools the task needs.
2. Check the arguments in code before a tool runs.
3. Ask a human before anything risky.
4. Check what the tool returns before the AI reads it.

## One file or many?

Real projects do not follow one rule.

| Project | How the guardrail code is arranged |
|---|---|
| [OpenAI customer service demo](https://github.com/openai/openai-cs-agents-demo) | One file |
| [Chat LangChain](https://github.com/langchain-ai/chat-langchain) | One file for the check, one for its prompt |
| [Dify](https://github.com/langgenius/dify) | A folder, with separate files for input and output, and for each method |
| [FastGPT](https://github.com/labring/FastGPT) | A folder, with separate files for input and output |
| [DocsGPT](https://github.com/arc53/DocsGPT) | A folder split by kind of check (patterns, AI judge), with one engine that runs them on the question, attachments, search results, tool results and the answer |

**Our choice:** one file per layer in `src/guardrails/`, plus `pipeline.py` that shows the order. Each layer is then easy to read and test alone.

```
src/guardrails/
  pipeline.py       the order of the layers
  input_checks.py   layers 1 and 2
  tool_limits.py    layer 4
  sources.py        layer 5
  support.py        layer 6
  wording.py        layer 7
  private_output.py layer 8
```

Layer 3 stays in `prompts/`, because it is text for the AI.

## How it is tested

| Test | What it tries | Result on 28 December 2026 |
|---|---|---|
| `evals.run_guardrails` | private data going in and coming out, known trick phrases | 15 of 15 |
| `evals.run_input` (real AI) | 3 bad and 5 good descriptions | 3 bad refused, 0 good refused |
| `evals.run_support` (real AI) | 4 wrong and 3 right points | 4 wrong caught, 0 right rejected |

These are small, easy sets. They show the layers work, not how often they fail. On four full sample reports, layer 6 rejected nothing.

## What this is based on

**23 open-source AI apps.** 8 had their own guardrail folder or module: 3 used their own code or an AI judge, 3 used a provider with code around it, and 2 used both. The other 15 had none: 7 relied on the model provider's safety features, 3 mainly on human approval, and 5 at most on prompt instructions.

**Three videos** (captions only):
[Krish Naik](https://www.youtube.com/watch?v=ruiLq0OzjkI),
[James Briggs](https://www.youtube.com/watch?v=rMUycP_cp9g),
[IBM Developer](https://www.youtube.com/watch?v=l5K4r_TJz_8).

**Five papers** from the [NeMo Guardrails research page](https://docs.nvidia.com/nemo/guardrails/resources/research):
[NeMo Guardrails](https://arxiv.org/abs/2310.10501),
[Llama Guard](https://arxiv.org/abs/2312.06674),
[Perplexity check](https://arxiv.org/abs/2308.14132),
[Intention Analysis](https://arxiv.org/abs/2401.06561),
[FActScore](https://arxiv.org/abs/2305.14251).

The papers are from 2023 and 2024 and tested older models, so treat their numbers as a guide. Only their main parts were read.
