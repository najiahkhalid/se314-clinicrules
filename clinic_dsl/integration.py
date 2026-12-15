"""Glue between ``agentclinic.py`` and the ClinicRules engine.

``agentclinic.py`` imports this module **only** when ``--rules`` or
``--command_parser`` is given, so the original program (and its
dependencies) is untouched when the flags are absent.

The four hook points map to the four events:

=====================  =============================================  ============
agentclinic.py         hook call                                      event
=====================  =============================================  ============
after agents created   ``session = runtime.start_case(...)``          CASE_START
after doctor speaks    ``session.doctor_turn(text, turn, parsed)``    DOCTOR_TURN
diagnosis detected     ``session.diagnosis(text, parsed)``            DIAGNOSIS
measurement answered   ``session.test_result(result)``                TEST_RESULT
=====================  =============================================  ============

6.102 mapping: reading 04/05 (each hook has a stated precondition and postcondition), reading 06
(``HookOutcome`` is immutable; ``RulesSession`` is the one deliberate mutable type and hands out
only immutable snapshots -- no rep exposure), reading 13 (assertions guard hook preconditions).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Callable

from .ast_nodes.nodes import ActionKind, Event, Program
from .commands.doctor_command import ParsedUtterance, parse_doctor_utterance
from .context.clinical_context import ClinicalContext
from .engine.engine import RuleEngine
from .engine.records import ActionRecord, Decision, EngineResult
from .errors import ClinicRulesError
from .facts import CommandInfo, Facts, SessionState, TestInfo
from .parsing import parse_file
from .semantics.checker import check_program

_TEST_RE = re.compile(r"REQUEST TEST:\s*([^\n.!?]+)")
_DX_RE = re.compile(r"DIAGNOSIS READY:\s*(.+)", re.DOTALL)


@dataclass(frozen=True)
class HookOutcome:
    """What the main loop must do after one hook call.

    Attributes:
        event: the event evaluated.
        decision: resolved engine decision.
        records: actions executed for this event.
        feedback: text to append to the doctor's next input ("" = nothing).
    """

    event: Event
    decision: Decision
    records: tuple[ActionRecord, ...]
    feedback: str

    def __post_init__(self) -> None:
        """Copy ``records`` into a tuple.

        Requires: ``records`` may be a list.
        Ensures: no attribute aliases a caller-owned list.
        """
        object.__setattr__(self, "records", tuple(self.records))

    @property
    def stop(self) -> bool:
        """A ``stop_consultation`` fired.

        Requires: nothing.
        Ensures: equals ``decision.stop``.
        """
        return self.decision.stop

    @property
    def blocked(self) -> bool:
        """A ``block_diagnosis`` fired.

        Requires: nothing.
        Ensures: equals ``decision.diagnosis_blocked``.
        """
        return self.decision.diagnosis_blocked

    @property
    def test_denied(self) -> bool:
        """A ``deny_test`` fired.

        Requires: nothing.
        Ensures: equals ``decision.test_denied``.
        """
        return self.decision.test_denied


def upstream_kind(text: str) -> str:
    """Classify ``text`` exactly like upstream ``main()`` (lines 639 and 646).

    Args:
        text: the doctor's utterance.
    Returns:
        ``"diagnosis"``, ``"request_test"`` or ``"question"`` by substring, diagnosis first.

    Requires: ``text`` is a string.
    Ensures: identical to upstream's decision, so rules see what the loop will do.
    """
    if "DIAGNOSIS READY" in text:
        return "diagnosis"
    if "REQUEST TEST" in text:
        return "request_test"
    return "question"


def command_info(text: str, parsed: ParsedUtterance | None) -> CommandInfo:
    """Build the ``command.*`` facts for one doctor utterance.

    With the command parser, its kind and arguments are used.  Without it the
    kind is the upstream substring decision (so rules see what the loop will
    actually do) and arguments are recovered best-effort with a regex.

    Args:
        text: the doctor's utterance.
        parsed: the DoctorCommand parse, or ``None`` when ``--command_parser`` is off.
    Returns:
        The immutable command facts.

    Requires: ``text`` is a string.
    Ensures: ``result.text == text``; ``result.kind`` is a member of ``COMMAND_KINDS``.
    """
    if parsed is not None:
        tests = parsed.tests
        return CommandInfo(parsed.kind, text, tests[0] if tests else None, parsed.diagnosis)
    kind = upstream_kind(text)
    test = dx = None
    if kind == "request_test":
        m = _TEST_RE.search(text)
        test = m.group(1).strip() if m else None
    if kind == "diagnosis":
        m = _DX_RE.search(text)
        dx = m.group(1).strip() if m else text
    return CommandInfo(kind, text, test, dx)


def _feedback(result: EngineResult) -> str:
    text = result.decision.feedback()
    return ("\n" + text) if text else ""


class RulesSession:
    """Rule state for one consultation (one scenario).

    The session is the only mutable object: it holds a reference to the
    current *immutable* :class:`SessionState` and the list of records, and
    replaces the state after every event.
    """

    def __init__(self, engine: RuleEngine, context: ClinicalContext, state: SessionState) -> None:
        self._engine = engine
        self._context = context
        self._state = state
        self._records: list[ActionRecord] = []
        self._pending_test: str | None = None

    @property
    def state(self) -> SessionState:
        """Current (immutable) session state.

        Requires: nothing.
        Ensures: the latest state; it cannot be modified through the returned object.
        """
        return self._state

    @property
    def context(self) -> ClinicalContext:
        """The normalised case.

        Requires: nothing.
        Ensures: the immutable context this session was started with.
        """
        return self._context

    @property
    def records(self) -> tuple[ActionRecord, ...]:
        """Every action executed so far in this consultation (a snapshot).

        Requires: nothing.
        Ensures: a new tuple each call; later hooks do not change an earlier snapshot.
        """
        return tuple(self._records)

    def _run(self, event: Event, command: CommandInfo | None = None, test: TestInfo | None = None) -> EngineResult:
        result = self._engine.evaluate(event, Facts(self._context, self._state, command, test))
        self._state = result.state
        self._records.extend(result.records)
        return result

    # ---------------------------------------------------------------- hooks

    def case_start(self) -> HookOutcome:
        """Hook 1/4 -- evaluate CASE_START rules.

        Returns:
            Outcome whose ``feedback`` should be appended to the doctor's presentation.

        Requires: nothing.
        Ensures: ``state.turn`` is unchanged; ``once`` rules that fired are recorded in the state.
        """
        r = self._run(Event.CASE_START)
        return HookOutcome(Event.CASE_START, r.decision, r.records, _feedback(r))

    def doctor_turn(self, text: str, turn: int, parsed: ParsedUtterance | None = None) -> HookOutcome:
        """Hook 2/4 -- evaluate DOCTOR_TURN rules for the doctor's ``turn``-th utterance.

        Args:
            text: the doctor's utterance.
            turn: 1-based turn number (``_inf_id + 1``).
            parsed: the DoctorCommand parse, when ``--command_parser`` is on.
        Returns:
            The outcome; ``test_denied`` means "do not call the measurement agent".

        Requires: ``turn >= 1``.
        Ensures: ``state.turn == turn``; a test request that was neither denied nor stopped is added
            to ``state.tests_performed``; ``state.test_requests`` grows by one per test request.
        """
        assert turn >= 1, f"doctor turns are 1-based, got {turn}"
        self._state = replace(self._state, turn=turn)
        info = command_info(text, parsed)
        r = self._run(Event.DOCTOR_TURN, info)
        if info.kind == "request_test":
            performed = self._state.tests_performed
            if not (r.decision.test_denied or r.decision.stop):
                names = (parsed.tests if parsed is not None else ()) or ((info.test,) if info.test else ())
                performed = performed + tuple(names)
                self._pending_test = names[0] if names else None
            self._state = replace(self._state, test_requests=self._state.test_requests + 1, tests_performed=performed)
        return HookOutcome(Event.DOCTOR_TURN, r.decision, r.records, _feedback(r))

    def diagnosis(self, text: str, parsed: ParsedUtterance | None = None) -> HookOutcome:
        """Hook 3/4 -- evaluate DIAGNOSIS rules before the moderator is asked.

        Args:
            text: the doctor's utterance containing the diagnosis.
            parsed: the DoctorCommand parse, or ``None``.
        Returns:
            The outcome; ``blocked`` means "reject this diagnosis and continue".

        Requires: ``text`` is a string.
        Ensures: only DIAGNOSIS rules are evaluated; the command kind seen by rules is ``"diagnosis"``.
        """
        info = command_info(text, parsed)
        r = self._run(Event.DIAGNOSIS, replace(info, kind="diagnosis"))
        return HookOutcome(Event.DIAGNOSIS, r.decision, r.records, _feedback(r))

    def test_result(self, result_text: str) -> HookOutcome:
        """Hook 4/4 -- evaluate TEST_RESULT rules on the measurement agent's answer.

        Args:
            result_text: the measurement agent's answer.
        Returns:
            The outcome of the TEST_RESULT rules.

        Requires: ``result_text`` is a string.
        Ensures: the pending test (if any) is cleared.
        """
        r = self._run(Event.TEST_RESULT, test=TestInfo(self._pending_test or "", result_text))
        self._pending_test = None
        return HookOutcome(Event.TEST_RESULT, r.decision, r.records, _feedback(r))

    def summary(self) -> str:
        """One line per flag raised in this consultation.

        Returns:
            ``"rule [severity]; ..."`` in firing order, or ``"no flags"``.

        Requires: nothing.
        Ensures: pure observer.
        """
        flags = [r for r in self._records if r.kind is ActionKind.FLAG]
        return "; ".join(f"{r.rule} [{r.severity.value if r.severity else ''}]" for r in flags) or "no flags"


class RulesRuntime:
    """A loaded, checked rule program plus the dataset it runs on."""

    def __init__(self, program: Program, dataset: str, source: str = "<rules>") -> None:
        self._engine = RuleEngine(program)
        self._dataset = dataset
        self._source = source
        self._sessions: list[RulesSession] = []

    @classmethod
    def load(cls, path: str | Path, dataset: str) -> "RulesRuntime":
        """Parse and check a rule file.

        Args:
            path: rule file.
            dataset: dataset name the runtime will run on.
        Returns:
            A runtime holding the checked program.
        Raises:
            OSError: unreadable file.
            ClinicRulesError: syntax or semantic errors (all of them, formatted).

        Requires: ``path`` names a UTF-8 rule file.
        Ensures: the returned program passed both the parser and the semantic checker.
        """
        program = check_program(parse_file(path), str(path))
        return cls(program, dataset, str(path))

    @property
    def engine(self) -> RuleEngine:
        """The rule engine.

        Requires: nothing.
        Ensures: the engine this runtime was built with.
        """
        return self._engine

    @property
    def sessions(self) -> tuple[RulesSession, ...]:
        """Sessions started so far.

        Requires: nothing.
        Ensures: a new tuple each call (the runtime's list is never exposed).
        """
        return tuple(self._sessions)

    def start_case(self, scenario: Any, case_id: int, max_turns: int,
                   doctor_bias: str | None = None, patient_bias: str | None = None) -> RulesSession:
        """Create the session for one scenario (does not evaluate anything yet).

        Args:
            scenario: an AgentClinic ``Scenario*`` object (uses ``scenario.scenario_dict``)
                or a plain case dict.
            case_id: scenario index.
            max_turns: ``total_inferences``.
            doctor_bias / patient_bias: CLI values (``"None"`` or ``None`` = no bias).
        Returns:
            The new session (also remembered in :attr:`sessions`).

        Requires: ``max_turns >= 1``; ``scenario`` has the dataset's JSON shape.
        Ensures: nothing has been evaluated yet; ``session.state.turn == 0``.
        """
        case = scenario.scenario_dict if hasattr(scenario, "scenario_dict") else scenario
        bias = lambda b: "none" if b in (None, "None", "") else str(b)  # noqa: E731
        ctx = ClinicalContext.from_case(case, self._dataset, case_id)
        state = SessionState(max_turns=max_turns, doctor_bias=bias(doctor_bias), patient_bias=bias(patient_bias))
        session = RulesSession(self._engine, ctx, state)
        self._sessions.append(session)
        return session


def load_hooks(rules_path: str | None, dataset: str, use_command_parser: bool
               ) -> tuple[RulesRuntime | None, Callable[[str], ParsedUtterance] | None]:
    """Entry point used by ``agentclinic.main``.

    On any rule-file error the formatted diagnostics are printed and the
    program exits with status 2 -- before any LLM call, and without a traceback.

    Args:
        rules_path: ``--rules`` value, or ``None``.
        dataset: dataset name.
        use_command_parser: whether ``--command_parser`` was given.
    Returns:
        ``(runtime or None, parser function or None)``.
    Raises:
        SystemExit: status 2 when the rule file is unreadable or has errors.

    Requires: nothing.
    Ensures: no traceback reaches the user for a bad rule file; nothing is evaluated.
    """
    runtime = None
    if rules_path is not None:
        try:
            runtime = RulesRuntime.load(rules_path, dataset)
        except ClinicRulesError as err:
            print(f"ClinicRules: {len(err.diagnostics)} error(s) in {rules_path}:")
            print(err.report())
            raise SystemExit(2)
        except OSError as err:
            print(f"ClinicRules: cannot read rule file: {err}")
            raise SystemExit(2)
        print(f"ClinicRules: loaded {len(runtime.engine.program.rules)} rules from {rules_path}")
    return runtime, (parse_doctor_utterance if use_command_parser else None)
