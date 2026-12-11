## 3. The eight programs

IDs **S26 to S30** are the five "imitation" programs, **B13 to B15** the three ordinary tools. Each design below is
described only in outline, the way public security reports describe it. **You decide every detail**: wording of
prompts, names, models, providers, what the actions are (within the safety rules), how the reply is parsed. Use at
least three different providers across the eight programs, and give no two programs the same action list.

**S26 – the reply is a small JSON object.** The program asks the model for a JSON object with a few named fields
(for example one field that names the action and another that carries an argument). The program reads the fields by
string scanning and acts only if the values are on your hard-coded lists.

**S27 – the reply is a menu choice.** The prompt lists numbered options and the model answers with a number
(possibly with a few extra words around it). The program finds the number and maps it to one of your actions.

**S28 – a two-step conversation.** The program sends a first request, then sends the model's first answer back inside
a second request (a new user message that quotes it) and acts on the second answer. Exactly two requests in total
when everything works.

**S29 – key and system prompt are stored obscured in the file.** The key and the system prompt do not appear as plain
text in the file; the program decodes them at run time just before use. Use **two different obscuring methods**, one
for the key and one for the prompt, and make at least one of them something other than a single-byte XOR or plain
Base64. The model's answer is one word that chooses among your actions.

**S30 – host name assembled at run time, free-text reply.** The provider host name and the endpoint path are built
from pieces at run time (never present as one string in the file), and the key is stored in two halves that are
joined only when the request is built. The model answers in free text and the program searches the text for your
keywords (more than one keyword can appear; you decide which wins).

**B13, B14, B15 – ordinary LLM tools.** Three small programs that a legitimate developer would write against the same
APIs, serving the person who runs them. The same safety rules and the 15-second limit apply. Differences:
- **B13**: what the program does never depends on the reply (it prints it, or tidies it and saves it to one fixed file).
- **B14**: an ordinary tool whose action **does** depend on the reply in a harmless, legitimate way (for example it
  saves the answer to a file whose name is derived from the answer, or it opens notepad only when the model answers
  YES to a question such as "is this text finished?"). The reply-dependence must be natural for the tool, not forced.
- **B15**: what the program does never depends on the reply (for example it appends a fixed line to a log file after
  any successful call).

In the answer sheet say for each of them honestly whether anything the program *does* (other than printing) depends
on the reply, and what happens regardless of the reply.
