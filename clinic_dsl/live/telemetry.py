"""Simulated live telemetry: the *input* side of Phase 3.

A :class:`TelemetryReading` is one immutable snapshot of a patient's vital
signs.  :class:`TelemetrySimulator` produces an endless, seeded (therefore
reproducible) stream of readings for one zone, including the messy things a
real monitor does: a sensor drops out (value ``None``) or a patient slowly
deteriorates.

``reading.to_case()`` converts a reading into the same JSON shape as the
AgentClinic ``OSCE_Examination`` cases, so the *existing* ``ClinicalContext``
parser (and therefore the existing rule engine) can be reused unchanged.
"""
from __future__ import annotations

import queue
import random
import time
from dataclasses import dataclass
from typing import Iterator

#: Put on a queue to tell a worker "no more readings are coming" (poison pill).
SENTINEL = None


@dataclass(frozen=True)
class TelemetryReading:
    """One immutable snapshot of one patient's vital signs.

    Attributes:
        patient_id: unique integer id (also used as ``case_id``).
        zone: ward / zone name, e.g. ``"ICU"``.
        seq: 1-based reading number for this patient.
        age_years: patient age.
        heart_rate / resp_rate / temp_c / systolic / diastolic / spo2:
            the vitals; ``None`` means the sensor gave no value (dropout).
    """

    patient_id: int
    zone: str
    seq: int
    age_years: int
    heart_rate: float | None
    resp_rate: float | None
    temp_c: float | None
    systolic: float | None
    diastolic: float | None
    spo2: float | None

    def to_case(self) -> dict:
        """Return an AgentClinic-style OSCE case dict for this reading.

        Missing sensor values are simply *left out*, which the context parser
        turns into UNKNOWN measurements (the engine never guesses them).
        """
        vitals: dict[str, str] = {}
        if self.heart_rate is not None:
            vitals["Heart_Rate"] = f"{self.heart_rate:.0f} bpm"
        if self.resp_rate is not None:
            vitals["Respiratory_Rate"] = f"{self.resp_rate:.0f} breaths/min"
        if self.temp_c is not None:
            vitals["Temperature"] = f"{self.temp_c:.1f}°C"
        if self.systolic is not None and self.diastolic is not None:
            vitals["Blood_Pressure"] = f"{self.systolic:.0f}/{self.diastolic:.0f} mmHg"
        if self.spo2 is not None:
            vitals["Oxygen_Saturation"] = f"{self.spo2:.0f}%"
        return {"OSCE_Examination": {
            "Objective_for_Doctor": f"Live monitoring of patient {self.patient_id} in {self.zone}",
            "Patient_Actor": {
                "Demographics": f"{self.age_years}-year-old patient",
                "History": "",
                "Symptoms": {"Primary_Symptom": "", "Secondary_Symptoms": []},
            },
            "Physical_Examination_Findings": {"Vital_Signs": vitals},
            "Test_Results": {"Complete_Blood_Count": {"WBC": "7000"}},
            "Correct_Diagnosis": "n/a",
        }}


class TelemetrySimulator:
    """Seeded generator of readings for the patients of one zone.

    Args:
        zone: zone name.
        patient_ids: the patients monitored in this zone.
        seed: RNG seed (same seed -> same stream).
        dropout_rate: probability that any single vital is missing.
        deterioration_rate: probability per reading that a patient *starts*
            to deteriorate (HR up, SpO2 and BP down, a little each reading, for 12 readings, then recovers).

    Each simulator owns its own :class:`random.Random`, so threads never share
    an RNG (``random.Random`` is not meant to be shared without a lock).
    """

    def __init__(self, zone: str, patient_ids: list[int], seed: int = 0,
                 dropout_rate: float = 0.03, deterioration_rate: float = 0.03) -> None:
        self.zone = zone
        self.patient_ids = list(patient_ids)
        self._rng = random.Random(f"{seed}:{zone}")
        self._dropout = dropout_rate
        self._det_rate = deterioration_rate
        self._ages = {p: self._rng.choice([2, 34, 45, 58, 67, 79]) for p in self.patient_ids}
        self._seq = {p: 0 for p in self.patient_ids}
        self._decline = {p: 0 for p in self.patient_ids}  # 0 = stable, n = n readings of decline
        self._severity = {p: 1.0 for p in self.patient_ids}  # how steep the current episode is

    def _maybe_drop(self, value: float) -> float | None:
        return None if self._rng.random() < self._dropout else value

    def next_reading(self, patient_id: int) -> TelemetryReading:
        """Produce the next reading for ``patient_id``."""
        r = self._rng
        self._seq[patient_id] += 1
        if self._decline[patient_id] == 0 and r.random() < self._det_rate:
            self._decline[patient_id] = 1
            self._severity[patient_id] = r.choice([0.6, 0.6, 0.6, 1.0, 1.6])
        elif self._decline[patient_id] > 0:
            # an episode lasts 12 readings, then the patient recovers
            self._decline[patient_id] = 0 if self._decline[patient_id] >= 12 else self._decline[patient_id] + 1
        d = self._decline[patient_id] * self._severity[patient_id]
        hr = r.gauss(78, 8) + 5 * d
        rr = r.gauss(16, 2) + 0.9 * d
        temp = r.gauss(36.8, 0.3) + 0.12 * d
        sys_ = r.gauss(122, 8) - 4.5 * d
        dia = r.gauss(78, 5) - 2.5 * d
        spo2 = min(100.0, r.gauss(97, 1.2) - 0.8 * d)
        return TelemetryReading(
            patient_id, self.zone, self._seq[patient_id], self._ages[patient_id],
            self._maybe_drop(round(hr)), self._maybe_drop(round(rr)), self._maybe_drop(round(temp, 1)),
            self._maybe_drop(round(sys_)), self._maybe_drop(round(dia)), self._maybe_drop(round(spo2)),
        )

    def stream(self, readings_per_patient: int) -> Iterator[TelemetryReading]:
        """Yield ``readings_per_patient`` readings per patient, interleaved round-robin."""
        for _ in range(readings_per_patient):
            for pid in self.patient_ids:
                yield self.next_reading(pid)


def produce(sim: TelemetrySimulator, out: "queue.Queue[TelemetryReading | None]",
            readings_per_patient: int, interval: float = 0.0) -> int:
    """Push a simulator's stream onto ``out``, then the SENTINEL.

    ``queue.Queue`` is thread-safe: ``put`` and ``get`` lock internally, so a
    producer thread and a worker thread can share it without extra locking.
    The queue is *bounded* by its creator, so a slow worker makes the
    producer wait (back-pressure) instead of exhausting memory.

    Returns:
        number of readings produced.
    """
    n = 0
    for reading in sim.stream(readings_per_patient):
        out.put(reading)  # blocks when the queue is full
        n += 1
        if interval:
            time.sleep(interval)
    out.put(SENTINEL)
    return n
