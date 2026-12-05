# Foundations: start here if you know nothing

*Read this **before** `ONBOARDING.md` and `VIVA_GUIDE.md`. It assumes zero background: you haven't read the paper, seen the project, read the assignment, or attended the little-language lecture.*

It has five parts, about **2–3 hours** in total. Don't rush Part 2; everything else builds on it.

| Part | You will understand | Time |
|---|---|---|
| 1 | What a "little language" is | 20 min |
| 2 | How a computer reads a language (lexer, parser, AST, interpreter) | 60 min |
| 3 | What the AgentClinic paper and project are | 30 min |
| 4 | What Assignment 2 actually asks for | 15 min |
| 5 | How our work maps onto Parts 1–4 | 20 min |

At the end of each part there are self-check questions. Answer them out loud before opening the answers.

---

## Part 1: What is a little language?

### Start with something you already know

You've used little languages without calling them that:

| You wrote | Language | What it's for |
|---|---|---|
| `SELECT name FROM students WHERE cgpa > 3.5` | SQL | asking a database questions |
| `h1 { color: red; }` | CSS | styling web pages |
| `^\d{4}-\d{2}-\d{2}$` | Regular expression | matching text patterns (here, a date) |
| `=SUM(A1:A10)` | Excel formula | spreadsheet calculations |

Each is **small** (you can learn the important parts in an hour) and **focused on one job** (only databases, only styling, only text patterns). You couldn't write a game in CSS, and that's the point.

> **Definition.** A *little language* (Jon Bentley, 1986), also called a *domain-specific language* or **DSL**, is a small notation designed for one problem area (a "domain"), instead of a general-purpose language like Python or Java.

### Why bother making one?

Compare the same idea written two ways.

**In Python (general purpose):**
```python
if case["vitals"]["oxygen"] is not None and case["vitals"]["oxygen"] < 92:
    warnings.append(("hypoxaemia", "critical"))
```

**In a little language (our ClinicRules):**
```
rule hypoxaemia priority 95 on CASE_START
  when vitals.spo2 < 92%
then
  flag "Hypoxaemia (SpO2 < 92 %)" severity critical;
end
```

The second version:
- reads almost like English, so a doctor could check it;
- can't do anything dangerous (it can't delete files or loop forever);
- can be checked for mistakes *before* it runs (for example, "`%` is the right unit for oxygen").

**The trade-off:** someone has to *build* the language first: write the rules for what valid text looks like, write code that reads it, and so on. That's real work.

### External vs internal: the most important distinction

- **External DSL:** the language has **its own syntax**, its own text files, and you write a program that reads that text. SQL and CSS are external. **Ours is external.**
- **Internal (embedded) DSL:** you fake a "language" using functions and objects inside an existing language. For example, Python code like `rule("hypoxaemia").when(spo2 < 92).flag("critical")`. It *feels* like a language, but it's really just Python.

Quick way to tell: **does it need its own reader?** If yes, it's external.

### When to build one, and when not to

- **Build:** when the same kind of rule or configuration is written again and again, especially by people who aren't programmers.
- **Don't build:** for one-off tasks, or when a normal library already does the job.

<details>
<summary><b>Self-check (Part 1)</b>, try first, then click</summary>

1. *Name two little languages you've used.* For example SQL, CSS, regex, Excel formulas, HTML.
2. *External vs internal?* External has its own syntax and needs its own reader; internal is built from the host language's functions and objects.
3. *One benefit and one cost of a DSL?* Benefit: readable, checked, safe. Cost: you must build the reader and checker first, and people must learn it.
</details>

---

## Part 2: How a computer reads a language

This is the core of the whole assignment. We'll use a **tiny calculator language** first, because it's simple, then show that ours works the same way.

Imagine the input text:

```
2 + 3 * 4
```

A computer sees only characters: `'2'`, `' '`, `'+'`, `' '`, `'3'` … It goes through **four stages** to turn them into an answer. The same four stages are behind every external DSL, including ours.

### Stage 1: Lexer (also called tokenizer): characters → words

The lexer groups characters into meaningful chunks called **tokens** and throws away spaces:

```
NUMBER(2)  PLUS  NUMBER(3)  TIMES  NUMBER(4)
```

It's like splitting a sentence into words. The lexer doesn't care whether the order makes sense; `+ + 3` would still lex fine.

### Stage 2: Parser: words → structure (the parse tree)

The parser checks that the tokens follow the **grammar** (the language's rules) and builds a tree showing the structure. It knows `*` binds tighter than `+` (this is called **precedence**), so `2 + 3 * 4` means `2 + (3 * 4)`:

```
        +
       / \
      2   *
         / \
        3   4
```

If the text breaks the rules (like `2 + * 4`), the parser reports a **syntax error**, ideally with the line and column ("line 1, column 5: expected a number").

**What's a grammar?** A set of rules written in a special notation. For the calculator:

```
expr   : expr '+' term | term ;
term   : term '*' NUMBER | NUMBER ;
```

Read it as: "an *expr* is an expr plus a term, or just a term", and so on. Our grammar file (`ClinicRules.g4`) is exactly this kind of thing, just bigger.

### Stage 3: AST: a clean version of the tree

A **parse tree** contains *everything*, including punctuation and the helper rules of the grammar. An **AST (abstract syntax tree)** keeps only what matters for meaning. In code it becomes objects:

```python
Add(left=Num(2), right=Mul(Num(3), Num(4)))
```

Think of it like this: the parse tree is the full transcript of a conversation; the AST is the summary.

### Stage 4: Interpreter: structure → result

The interpreter walks the AST and *does* something: `Mul(3, 4)` gives 12, then `Add(2, 12)` gives **14**. In our project, "doing something" means checking clinical conditions and producing actions such as "flag this patient" or "block this diagnosis".

### There's often a Stage 3½: semantic checking

Text can be grammatically correct but **meaningless**. In English, "Colourless green ideas sleep furiously" is grammatical nonsense. In our language, `vitals.heart_rate > 100 degC` is grammatical (field, operator, number, unit) but meaningless, because heart rate isn't measured in degrees. A **semantic checker** catches that *after* parsing and *before* running.

### The whole picture

```
 text ──► LEXER ──► tokens ──► PARSER ──► parse tree ──► (visitor) ──► AST ──► SEMANTIC CHECK ──► INTERPRETER ──► result
          "words"              "grammar"                  "summary"           "does it make sense?"   "do it"
```

**Memorise this line.** Almost every viva question about the DSL is about one of these boxes.

### Two tool words you'll hear

- **ANTLR**: a tool that *generates* the lexer and parser for you from a grammar file (`.g4`). We write the grammar; ANTLR writes thousands of lines of parser code. That's why there's a folder called `generated/`.
- **Visitor**: the pattern we use to walk the parse tree and build the AST. It has one method per kind of tree node (for example `visitAndCondition`), and each method *returns* the AST piece for its node. (The alternative, a **listener**, gets called as the tree is walked but returns nothing, which makes building a new tree more awkward.)

<details>
<summary><b>Self-check (Part 2)</b></summary>

1. *What does the lexer produce?* Tokens (the "words" of the text).
2. *What does the parser check, and what does it produce?* That the tokens follow the grammar; it produces a parse tree.
3. *Parse tree vs AST?* The parse tree has every detail of how the text matched the grammar; the AST keeps only the meaning.
4. *Why does `2 + 3 * 4` give 14 and not 20?* Precedence: `*` binds tighter than `+`.
5. *Give an example that is syntactically fine but semantically wrong.* `heart_rate > 100 degC`.
6. *What does ANTLR do?* It generates the lexer and parser from a grammar file.
</details>

---

## Part 3: The paper and the project, in plain words

### The problem the paper solves

AI models (LLMs like GPT-4) now pass medical exams with multiple-choice questions. But a real doctor doesn't get a neat question with four options. They have to **talk to the patient, decide which tests to order, and then diagnose**. The paper asks: *can an AI do that?*

### What AgentClinic is

A **simulated clinic** where several AI "agents" (each is an LLM given a role) talk to each other:

| Agent | Role | Knows |
|---|---|---|
| 🩺 **Doctor** | the AI being tested | almost nothing: just "a patient has chest pain" |
| 🤒 **Patient** | answers the doctor's questions | their symptoms and history (but not the disease name) |
| 🧪 **Measurement** | returns test results | the lab and exam results for this case |
| ⚖️ **Moderator** | grades the final answer | the correct diagnosis |

### One consultation

1. The doctor says something, e.g. "Where does it hurt?"
2. The patient answers.
3. The doctor can type `REQUEST TEST: ECG`, and the measurement agent replies with results.
4. Eventually the doctor types `DIAGNOSIS READY: heart attack`.
5. The moderator says whether that's correct.
6. There's a limit on how many turns the doctor gets (20 in the paper).

The cases come from medical exam questions (the **MedQA** files, 107 or 215 cases) and from New England Journal of Medicine image cases (the **NEJM** files).

### Main findings (worth remembering for the viva)

- GPT-4 diagnosed correctly **52 %** of the time.
- Being good at multiple-choice exams didn't mean being good in AgentClinic.
- Adding **biases** (e.g. telling the doctor "you recently saw a cancer patient") lowered accuracy, and made the patient trust the doctor less.
- Too few turns (10) or too many (30) both made accuracy worse.

### The weakness we found in the code

Those commands (`REQUEST TEST:`, `DIAGNOSIS READY:`) are a tiny language too, but the code detects them by simply checking whether the text **contains** those words. So if the AI doctor says *"I am not DIAGNOSIS READY yet"*, the program thinks it **gave a diagnosis** and ends the consultation. That's a real bug, and we demonstrate it.

<details>
<summary><b>Self-check (Part 3)</b></summary>

1. *Name the four agents.* Doctor, patient, measurement, moderator.
2. *Which one is being tested?* The doctor.
3. *What were GPT-4's accuracy and the effect of bias?* 52 %; bias lowered accuracy and patient trust.
4. *What's the bug in the original code?* Commands are detected with "does the text contain X", so a negation like "not DIAGNOSIS READY yet" is wrongly treated as a diagnosis.
</details>

---

## Part 4: What Assignment 2 actually asks

The assignment sheet is short. In plain words it says:

> **"Code at least 10 rules in your project's little language."**

And it expects you to understand (and our report explains) these six topics, which are effectively the **marking scheme**:

1. **External vs internal DSL** (Part 1)
2. **Syntax & grammar**: what valid text looks like (Part 2, stages 1–2)
3. **Representation**: the AST and data types (Part 2, stage 3)
4. **Semantics & evaluation**: what the rules *mean* and how they run (Part 2, stages 3½–4)
5. **Benefits vs trade-offs** (Part 1)
6. **When to build a DSL and when not to** (Part 1)

So the job is: **invent a little language that fits AgentClinic, build its reader, write 10+ rules in it, and explain the six topics.** That's what we did.

---

## Part 5: How our work maps onto all of this

### What we built, in one sentence

**ClinicRules**: an *external* little language for writing **clinical safety and policy rules** that run alongside the AI consultation. For example: *"if oxygen is below 92 %, flag it"* or *"don't accept a chest-pain diagnosis until an ECG was done"*.

### The four stages from Part 2, mapped to our files

| Stage | In our project | File |
|---|---|---|
| Grammar | the rules of our language | `clinic_dsl/grammar/ClinicRules.g4` |
| Lexer + parser | generated by ANTLR from the grammar | `clinic_dsl/grammar/generated/` |
| AST | our tree classes | `clinic_dsl/ast_nodes/nodes.py` |
| Visitor (parse tree → AST) | `AstBuilder` | `clinic_dsl/ast_nodes/builder.py` |
| Semantic check | catches wrong units, unknown fields, typos in test names | `clinic_dsl/semantics/checker.py` |
| Interpreter | runs the rules and produces actions | `clinic_dsl/engine/engine.py` |
| The rules themselves | **17 rules** (the assignment asks for at least 10) | `clinic_dsl/rules/clinic.crl` |

### When do our rules run?

At four moments ("events") in a consultation:
- **CASE_START**: when a new patient case begins (e.g. check the vital signs)
- **DOCTOR_TURN**: every time the doctor says something (e.g. refuse a repeated test)
- **TEST_RESULT**: when a test result comes back (e.g. a heart-attack pattern on the ECG)
- **DIAGNOSIS**: when the doctor tries to diagnose (e.g. block it if it's too early)

### Bonus

We also fixed the "contains" bug from Part 3 by writing a *second*, tiny grammar just for the doctor's commands (`DoctorCommand.g4`). Now "I am not DIAGNOSIS READY yet" is correctly treated as ordinary talk.

### Proof it works

- **205 automated tests** pass (`python -m pytest`).
- A **demo** runs everything without any AI or internet (`python -m clinic_dsl.demo.run_demo`).
- With our features switched off, the original program behaves **exactly** as before (a test proves this).

<details>
<summary><b>Self-check (Part 5), the "elevator pitch"</b></summary>

Say this out loud in under a minute, in your own words:

> "AgentClinic tests AI doctors in a simulated clinic. Its rules were buried in Python, and its command detection had a bug. We built ClinicRules, an external little language, with an ANTLR grammar, an AST built by a visitor, a semantic checker and an interpreter. We wrote 17 clinical rules, like oxygen alerts and 'ECG before a chest-pain diagnosis', which run at four events in the consultation. We also fixed the command bug with a second small grammar. 205 tests pass, and the original behaviour is unchanged when our feature is off."

If you can say that and explain every word in it, you're ready for `ONBOARDING.md`.
</details>

---

## What to do next

1. ✅ Finish this file, including every self-check.
2. ➡️ **`ONBOARDING.md`**: hands-on, step by step through the real code.
3. ➡️ **`VIVA_GUIDE.md`**: decisions, the 36 practice questions, weak points, glossary.
4. 📄 **`Assignment2_Report.pdf`**: the full written explanation (Sections 2, 5, 6 and 7 match Parts 1–2 above).
