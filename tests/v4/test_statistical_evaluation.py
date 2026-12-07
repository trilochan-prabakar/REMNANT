from __future__ import annotations
import pytest
from remnant.v4.oracle.recipient import OracleClassification
from remnant.v4.reporting.dataset import LabeledEvaluationRecord
from remnant.v4.reporting.metrics import EvaluationCase,evaluate_cases,wilson_interval
from remnant.v4.reporting.repetition import summarize_repetitions

def rec(cid,cls,valid=True,target="proxy-a",evidence="synthetic_fault_injection"):
 return LabeledEvaluationRecord(cid,"scenario-a","unsafe",OracleClassification(cls),valid,evidence,f"test:{cid}",target,None if valid else "incomplete_evidence")

def test_precision_and_coverage_intervals():
 m=evaluate_cases([EvaluationCase(True,OracleClassification.UNSAFE),EvaluationCase(False,OracleClassification.UNSAFE),EvaluationCase(False,OracleClassification.SAFE),EvaluationCase(True,OracleClassification.INCONCLUSIVE)])
 assert m.precision==pytest.approx(.5) and m.recall==pytest.approx(.5) and m.f1==pytest.approx(.5)
 assert m.precision_wilson_95==wilson_interval(1,2)
 assert m.overall_decisive_coverage_wilson_95==wilson_interval(3,4)
 assert m.positive_decisive_coverage_wilson_95==wilson_interval(1,2)
 assert m.negative_decisive_coverage_wilson_95==wilson_interval(2,2)

def test_zero_denominators_return_none_intervals():
 m=evaluate_cases([EvaluationCase(True,OracleClassification.INCONCLUSIVE)])
 assert m.precision is None and m.precision_wilson_95 is None
 assert m.false_positive_rate_wilson_95 is None

def test_repetition_counts_attempts_valid_runs_and_thresholds():
 s=summarize_repetitions([rec("1","unsafe"),rec("2","unsafe"),rec("3","inconclusive"),rec("4","safe",False)])[0]
 assert (s.attempted_runs,s.valid_runs,s.invalid_runs)==(4,3,1)
 assert s.classification_counts=={"inconclusive":1,"unsafe":2}
 assert s.modal_classification=="unsafe" and s.modal_classification_fraction==pytest.approx(2/3)
 assert s.decisive_runs==2 and s.decisive_repeatability==1
 assert s.achieved_repetition_thresholds==("exploratory",)

def test_repetition_groups_do_not_pool_targets_or_evidence():
 s=summarize_repetitions([rec("1","unsafe","proxy-a"),rec("2","safe",target="proxy-b"),rec("3","safe",evidence="synthetic_negative_control")])
 assert len(s)==3

def test_repetition_ties_are_deterministic():
 assert summarize_repetitions([rec("1","safe"),rec("2","unsafe")])[0].modal_classification=="safe"

def test_repetition_rejects_unlabeled_or_wrong_record_types():
 with pytest.raises(TypeError): summarize_repetitions([{"ground_truth":None}])

def test_wilson_validation():
 with pytest.raises(ValueError): wilson_interval(2,1)
 with pytest.raises(ValueError): wilson_interval(1,1,z=0)
 with pytest.raises(TypeError): wilson_interval(True,1)
