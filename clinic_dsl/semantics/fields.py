"""The field registry: every path a rule may reference.

The registry is the contract between the language and the host program.
For each path it records the value type, the physical dimension (for unit
checking), the events in which the value exists, the allowed values of
enumerated text fields, and the getter that reads it from :class:`Facts`.

6.102 mapping: reading 05/06 (the registry is the *contract* between language and host;
``FIELDS`` is a read-only view so clients cannot change the contract at run time -- BUG-4).
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Any, Callable, Mapping

from ..ast_nodes.nodes import Event
from ..facts import COMMAND_KINDS, Facts

ALL_EVENTS = frozenset(Event)

#: bias names accepted by agentclinic.py (doctor + patient lists) plus "none".
BIAS_NAMES: tuple[str, ...] = (
    "none", "recency", "frequency", "false_consensus", "confirmation", "status_quo", "self_diagnosis",
    "gender", "race", "sexual_orientation", "cultural", "education", "religion", "socioeconomic",
)


class FieldType(str, Enum):
    """Static types of field values."""

    NUMBER = "number"
    TEXT = "text"
    TEST = "test name"
    TEXT_LIST = "list of text"
    TEST_LIST = "list of test names"


@dataclass(frozen=True)
class FieldSpec:
    """Static description of one field path.

    Attributes:
        path: dotted name.
        type: value type.
        getter: reads the value from facts; returns ``None`` for unknown.
        dimension: unit dimension for NUMBER fields.
        events: events in which the field is defined.
        choices: allowed values for enumerated TEXT fields (lower case).
        doc: one-line description (used by the report and the viva guide).
    """

    path: str
    type: FieldType
    getter: Callable[[Facts], Any]
    dimension: str | None = None
    events: frozenset = ALL_EVENTS
    choices: tuple[str, ...] = ()
    doc: str = ""


def _vital(name: str) -> Callable[[Facts], float | None]:
    return lambda f: f.context.vital(name).value


def _cmd(attr: str) -> Callable[[Facts], Any]:
    return lambda f: getattr(f.command, attr) if f.command is not None else None


_TURN_EVENTS = frozenset({Event.DOCTOR_TURN, Event.DIAGNOSIS, Event.TEST_RESULT})

_SPECS = (
    FieldSpec("patient.age", FieldType.NUMBER, lambda f: f.context.age.value, "age", doc="age in years, parsed from Demographics"),
    FieldSpec("patient.sex", FieldType.TEXT, lambda f: f.context.sex, choices=("female", "male"), doc="female / male / unknown"),
    FieldSpec("vitals.heart_rate", FieldType.NUMBER, _vital("heart_rate"), "frequency", doc="Heart_Rate or Pulse"),
    FieldSpec("vitals.respiratory_rate", FieldType.NUMBER, _vital("respiratory_rate"), "frequency", doc="Respiratory_Rate or Respirations"),
    FieldSpec("vitals.temperature", FieldType.NUMBER, _vital("temperature"), "temperature", doc="Temperature, converted to degC"),
    FieldSpec("vitals.systolic_bp", FieldType.NUMBER, _vital("systolic_bp"), "pressure", doc="systolic part of Blood_Pressure"),
    FieldSpec("vitals.diastolic_bp", FieldType.NUMBER, _vital("diastolic_bp"), "pressure", doc="diastolic part of Blood_Pressure"),
    FieldSpec("vitals.spo2", FieldType.NUMBER, _vital("spo2"), "fraction", doc="Oxygen_Saturation, SO2 or Pulse_Oximetry"),
    FieldSpec("case.dataset", FieldType.TEXT, lambda f: f.context.dataset,
              choices=("medqa", "medqa_ext", "nejm", "nejm_ext", "mimiciv"), doc="dataset name"),
    FieldSpec("case.presentation", FieldType.TEXT, lambda f: f.context.presentation, doc="objective + present symptoms (negations removed)"),
    FieldSpec("case.primary_symptom", FieldType.TEXT, lambda f: f.context.primary_symptom or None, doc="Primary_Symptom"),
    FieldSpec("case.history", FieldType.TEXT, lambda f: f.context.history or None, doc="History text"),
    FieldSpec("case.available_tests", FieldType.TEST_LIST, lambda f: f.context.available_tests, doc="Test_Results keys of this case"),
    FieldSpec("dialogue.turn", FieldType.NUMBER, lambda f: float(f.state.turn), "turns", doc="current doctor turn (0 at CASE_START)"),
    FieldSpec("dialogue.max_turns", FieldType.NUMBER, lambda f: float(f.state.max_turns), "turns", doc="total_inferences"),
    FieldSpec("dialogue.turns_left", FieldType.NUMBER, lambda f: float(f.state.turns_left), "turns", doc="max_turns - turn"),
    FieldSpec("dialogue.tests", FieldType.TEST_LIST, lambda f: f.state.tests_performed, doc="tests performed so far"),
    FieldSpec("dialogue.tests_performed", FieldType.NUMBER, lambda f: float(len(f.state.tests_performed)), "tests", doc="number of tests performed"),
    FieldSpec("dialogue.test_requests", FieldType.NUMBER, lambda f: float(f.state.test_requests), "tests", doc="test requests incl. denied"),
    FieldSpec("dialogue.doctor_bias", FieldType.TEXT, lambda f: f.state.doctor_bias, choices=BIAS_NAMES, doc="--doctor_bias"),
    FieldSpec("dialogue.patient_bias", FieldType.TEXT, lambda f: f.state.patient_bias, choices=BIAS_NAMES, doc="--patient_bias"),
    FieldSpec("command.kind", FieldType.TEXT, _cmd("kind"), events=frozenset({Event.DOCTOR_TURN, Event.DIAGNOSIS}),
              choices=COMMAND_KINDS, doc="question / request_test / request_images / diagnosis / invalid"),
    FieldSpec("command.text", FieldType.TEXT, _cmd("text"), events=frozenset({Event.DOCTOR_TURN, Event.DIAGNOSIS}), doc="full doctor utterance"),
    FieldSpec("command.test", FieldType.TEST, _cmd("test"), events=frozenset({Event.DOCTOR_TURN}), doc="requested test name"),
    FieldSpec("command.diagnosis", FieldType.TEXT, _cmd("diagnosis"), events=frozenset({Event.DOCTOR_TURN, Event.DIAGNOSIS}), doc="diagnosis text"),
    FieldSpec("test.name", FieldType.TEST, lambda f: (f.test.name or None) if f.test else None, events=frozenset({Event.TEST_RESULT}), doc="test whose result arrived"),
    FieldSpec("test.result", FieldType.TEXT, lambda f: f.test.result if f.test else None, events=frozenset({Event.TEST_RESULT}), doc="measurement agent's answer"),
)

FIELDS: Mapping[str, FieldSpec] = MappingProxyType({s.path: s for s in _SPECS})
