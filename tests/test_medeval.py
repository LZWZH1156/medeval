import json
import math

import pytest

from medeval import agreement, badcase, gsb, qc, report, retrieval, rubric, stats


def test_wilson_interval_contains_point_estimate():
    lo, hi = stats.wilson_interval(7, 10)
    assert 0 <= lo <= 0.7 <= hi <= 1
    lo0, hi0 = stats.wilson_interval(0, 10)
    assert lo0 == 0.0 and hi0 > 0


def test_bootstrap_ci_brackets_mean():
    lo, hi, point = stats.bootstrap_ci([1, 2, 3, 4, 5], n_resamples=200, seed=1)
    assert lo <= point <= hi


def test_sign_test_extreme():
    assert stats.sign_test(10, 0) < 0.01
    assert stats.sign_test(5, 5) == 1.0


def test_recall_precision_ndcg():
    assert retrieval.recall_at_k(["a", "b"], ["a"], 2) == 1.0
    assert retrieval.precision_at_k(["a", "x"], ["a"], 2) == 0.5
    assert retrieval.reciprocal_rank(["x", "a"], ["a"]) == 0.5
    assert retrieval.ndcg_at_k(["a", "b"], {"a": 3, "b": 1}, 2) == 1.0
    assert retrieval.ndcg_at_k(["b", "a"], {"a": 3, "b": 1}, 2) < 1.0


def test_evaluate_retrieval_mean():
    out = retrieval.evaluate_retrieval([
        {"query": "q1", "retrieved": ["a", "b"], "relevant": ["a"]},
        {"query": "q2", "retrieved": ["x", "y"], "relevant": ["a"]},
    ], ks=(1,))
    assert out["n_queries"] == 2
    assert out["mean"]["recall@1"] == 0.5


def test_cohens_kappa_perfect_and_chance():
    assert agreement.cohens_kappa([1, 1, 2, 2], [1, 1, 2, 2])["kappa"] == pytest.approx(1.0)
    k = agreement.cohens_kappa([1, 1, 2, 2], [1, 2, 1, 2])["kappa"]
    assert k == pytest.approx(0.0, abs=1e-9)


def test_fleiss_kappa_perfect():
    assert agreement.fleiss_kappa([[2, 0], [0, 2]])["kappa"] == pytest.approx(1.0)


def test_krippendorff_alpha_perfect_and_missing():
    ann = {"i1": {"a": "x", "b": "x"}, "i2": {"a": "y", "b": "y"}, "i3": {"a": "x"}}
    assert agreement.krippendorff_alpha(ann)["alpha"] == pytest.approx(1.0)


def test_krippendorff_alpha_interval():
    ann = {"i1": {"a": 1, "b": 1}, "i2": {"a": 5, "b": 5}, "i3": {"a": 3, "b": 3}}
    assert agreement.krippendorff_alpha(ann, level="interval")["alpha"] == pytest.approx(1.0)


def test_gsb_summary():
    out = gsb.gsb_summary(["A", "A", "B", "tie", "A", "B"])
    assert out["n"] == 6 and out["A"] == 3 and out["B"] == 2 and out["tie"] == 1
    assert out["win_rate_A"] == 0.5
    assert out["wilson_A"][0] <= 0.5 <= out["wilson_A"][1]


def test_gsb_by_slice():
    rows = [{"verdict": "A", "topic": "x"}, {"verdict": "B", "topic": "x"},
            {"verdict": "A", "topic": "y"}]
    out = gsb.gsb_by_slice(rows, "topic")
    assert out["x"]["A"] == 1 and out["y"]["win_rate_A"] == 1.0


def test_rubric_total_normalized():
    r = rubric.Rubric()
    low = {d.name: d.min_score for d in r.dimensions}
    high = {d.name: d.max_score for d in r.dimensions}
    assert r.total(low) == pytest.approx(0.0)
    assert r.total(high) == pytest.approx(1.0)


def test_rubric_rejects_out_of_range():
    r = rubric.Rubric()
    with pytest.raises(ValueError):
        r.validate({d.name: 99 for d in r.dimensions})


def test_judge_calibration():
    out = rubric.judge_calibration([1, 2, 3, 4, 5], [1, 2, 3, 4, 5])
    assert out["mae"] == 0.0 and out["pearson"] == pytest.approx(1.0)


def test_badcase_categorize_and_prioritize():
    cases = [
        {"id": "b1", "category": "expression", "severity": "minor"},
        {"id": "b2", "category": "safety_risk", "severity": "critical"},
    ]
    out = badcase.categorize(cases)
    assert out["critical_ids"] == ["b2"]
    assert badcase.prioritize(cases)[0]["id"] == "b2"
    with pytest.raises(ValueError):
        badcase.validate_badcase({"id": "x", "category": "y", "severity": "fatal"})


def test_qc_pass_and_fail():
    good = {f"i{i}": {"a": "ok", "b": "ok", "c": "ok"} for i in range(20)}
    assert qc.batch_qc(good)["pass"] is True
    bad = {f"i{i}": {"a": "ok", "b": "bad", "c": "ok"} for i in range(20)}
    assert qc.batch_qc(bad)["pass"] is False


def test_report_sections_render():
    g = gsb.gsb_summary(["A", "B", "tie"] * 4)
    md = report.build_report("T", [("gsb", report.gsb_section(g))])
    assert md.startswith("# T") and "GSB" in md
    data = json.loads(report.to_json({'a': (1, 2)}))
    assert data == {'a': [1, 2]}


def test_cli_demo(tmp_path, capsys):
    from medeval.cli import main
    rc = main(["demo", "--out", str(tmp_path / "demo.md")])
    assert rc == 0
    assert (tmp_path / "demo.md").exists()
    assert "检索指标" in (tmp_path / "demo.md").read_text(encoding="utf-8")


def test_io_roundtrip(tmp_path):
    from medeval import io
    p = tmp_path / "a.csv"
    p.write_text("item_id,annotator,label\nq1,a1,ok\nq1,a2,ok\n", encoding="utf-8")
    assert io.load_annotations(p) == {"q1": {"a1": "ok", "a2": "ok"}}



def test_xlsx_roundtrip(tmp_path):
    from medeval import xlsx
    p = tmp_path / "t.xlsx"
    xlsx.write_xlsx(p, [["item_id", "annotator", "label"], ["q1", "a1", "ok"], ["q1", "a2", "bad"], ["q2", "a1", 42], ["q2", "a2", 3.5]])
    rows = xlsx.read_xlsx(p)
    assert rows[0] == {"item_id": "q1", "annotator": "a1", "label": "ok"}
    assert rows[2] == {"item_id": "q2", "annotator": "a1", "label": 42}
    assert rows[3]["label"] == 3.5


def test_io_load_annotations_xlsx(tmp_path):
    from medeval import io, xlsx
    p = tmp_path / "ann.xlsx"
    xlsx.write_xlsx(p, [["item_id", "annotator", "label"], ["q1", "a1", "ok"], ["q1", "a2", "ok"], ["q2", "a1", "bad"], ["q2", "a2", "bad"]])
    assert io.load_annotations(p) == {"q1": {"a1": "ok", "a2": "ok"}, "q2": {"a1": "bad", "a2": "bad"}}


def test_pairwise_kappa_matrix_and_disagreements():
    ann = {"i1": {"a": "x", "b": "x", "c": "y"}, "i2": {"a": "y", "b": "y", "c": "y"},
           "i3": {"a": "x", "b": "y", "c": "y"}, "i4": {"a": "y", "b": "y", "c": "y"}}
    out = agreement.pairwise_kappa_matrix(ann)
    assert out["annotators"] == ["a", "b", "c"]
    assert out["matrix"][0][0] == 1.0
    assert out["lowest"]["pair"] == ["a", "c"]
    assert len(agreement.disagreement_items(ann)) == 2


def test_html_report_renders_table_and_list():
    from medeval import html_report
    md = "# 标题\n\n- a\n- b\n\n| k | v |\n| --- | --- |\n| 1 | 2 |"
    page = html_report.render_html("T", md)
    assert "<h1>标题</h1>" in page and "<li>a</li>" in page
    assert "<th>k</th>" in page and "<td>2</td>" in page and "<style>" in page


def test_cli_demo_html(tmp_path, capsys):
    from medeval.cli import main
    assert main(["demo", "--html", str(tmp_path / "d.html")]) == 0
    assert "<!DOCTYPE html>" in (tmp_path / "d.html").read_text(encoding="utf-8")


def test_guideline_templates_cover_three_topics():
    from medeval import guideline_sets as gs
    assert gs.list_topics() == ["ckd", "diabetes", "hypertension"]
    assert len(gs.all_templates()) == 9
    assert len(gs.get_template("hypertension")) == 3


def test_guideline_assess_answer_hit_rate():
    from medeval import guideline_sets as gs
    t = gs.get_template("hypertension")[0]
    out = gs.assess_answer(t, "一线药物包括 ACEI、ARB 与钙通道阻滞剂。")
    assert out["hits"] == ["ACEI", "ARB", "钙通道阻滞剂"]
    assert out["misses"] == ["噻嗪类利尿剂"]
    assert out["hit_rate"] == 0.75


def test_guideline_assess_batch_by_topic():
    from medeval import guideline_sets as gs
    records = [
        {"template_id": "hbp-001", "answer": "ACEI、ARB、钙通道阻滞剂、噻嗪类利尿剂"},
        {"template_id": "dm-001", "answer": "HbA1c 目标 7%，需个体化。"},
    ]
    out = gs.assess_batch(records)
    assert out["n"] == 2
    assert out["by_topic"]["高血压"] == 1.0
    assert out["mean_hit_rate"] == 1.0


def test_guideline_to_retrieval_queries():
    from medeval import guideline_sets as gs, retrieval
    t = gs.get_template("diabetes")[0]
    q = gs.to_retrieval_queries(t)
    assert q["query"] == t["query"]
    out = retrieval.evaluate_retrieval([dict(q, retrieved=["doc_dm_01"])], ks=(1,))
    assert out["mean"]["recall@1"] == pytest.approx(1 / 2)


def test_cli_guideline_export(tmp_path):
    from medeval.cli import main
    assert main(["guideline", "--topics", "ckd", "--export", str(tmp_path / "ckd.json")]) == 0
    import json
    assert len(json.loads((tmp_path / "ckd.json").read_text(encoding="utf-8"))) == 3
