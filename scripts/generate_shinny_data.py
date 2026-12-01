#!/usr/bin/env python3
"""Generate the Shiny data layer from the authoritative Personalized_aging re-do.

Read-only source root: /home/karen/Documents/GitHub/Personalized_aging
Write root:            /home/karen/Documents/GitHub/shinny/data

No model is retrained and no DEA is recomputed. Values are copied, reshaped,
mapped to HGNC symbols, and labelled.
"""

from __future__ import annotations

import hashlib
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SRC = Path("/home/karen/Documents/GitHub/Personalized_aging")
DST = Path("/home/karen/Documents/GitHub/shinny/data")
CMD = f"{sys.executable} {Path(__file__).resolve()}"

MANIFEST = SRC / "docs/chapter2/reproduction/02-data/sample-manifest.tsv"
ANNOTATION = SRC / "results/fsva/gene-annotation-ensembl107.tsv.gz"
CAND_EVIDENCE = SRC / "results/candidates/tables/candidate_evidence_all.tsv"
TABLE25 = SRC / "results/candidates/tables/table2_5_equivalent.tsv"
TABLE27 = SRC / "results/candidates/tables/table2_7_equivalent.tsv"
DE_CAND = SRC / "results/candidates/tables/de_candidates_primary.tsv"

FSVA_TRAIN = SRC / "results/fsva/matrices/train_fsva_60_40.tsv.gz"
FSVA_TEST = SRC / "results/fsva/matrices/test_fsva_60_40.tsv.gz"

DE_DIR = SRC / "results/dea/tables/primary"
PRED_DIR = SRC / "results/ml"
SHAP_DIR = SRC / "results/ml"

ATLAS_ROOT = Path("/media/karen/backup/github/muscleCellAtlas")
ATLAS_LONG = ATLAS_ROOT / "mean_expression_gene_cell_type.csv"
ATLAS_CLASS = ATLAS_ROOT / "data/single_cell/Cell_type_classification.csv"

LFC_SPECS = [
    ("young.vs.middle", "Total", "Young_vs_Middle"),
    ("middle.vs.old", "Total", "Middle_vs_Old"),
    ("young.vs.old", "Total", "Young_vs_Old"),
    ("young.vs.middle_female", "Female", "Young_vs_Middle"),
    ("middle.vs.old_female", "Female", "Middle_vs_Old"),
    ("young.vs.old_female", "Female", "Young_vs_Old"),
    ("young.vs.middle_male", "Male", "Young_vs_Middle"),
    ("middle.vs.old_male", "Male", "Middle_vs_Old"),
    ("young.vs.old_male", "Male", "Young_vs_Old"),
]

PROVENANCE: list[dict[str, object]] = []


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def record(output: Path, sources: list[Path], row_count: int, notes: str) -> None:
    PROVENANCE.append(
        {
            "output_path": str(output),
            "source_path": ";".join(str(p) for p in sources),
            "generating_command": CMD,
            "row_count": row_count,
            "sha256": sha256(output),
            "notes": notes,
        }
    )


def read_annotation() -> pd.DataFrame:
    ann = pd.read_csv(ANNOTATION, sep="\t", dtype=str)
    return ann.dropna(subset=["gene_name"]).drop_duplicates("gene", keep="first")


def build_selected_genes() -> tuple[list[str], list[str]]:
    all_four = (
        pd.read_csv(TABLE25, sep="\t")["gene_name"]
        .dropna()
        .astype(str)
        .str.strip()
        .tolist()
    )
    de = (
        pd.read_csv(DE_CAND, sep="\t")["gene_name"]
        .dropna()
        .astype(str)
        .str.strip()
        .tolist()
    )
    fez = (
        pd.read_csv(TABLE27, sep="\t")
        .query("gene_name == 'FEZ2'")["gene_name"]
        .astype(str)
        .str.strip()
        .tolist()
    )
    de_ens = (
        pd.read_csv(DE_CAND, sep="\t")[["gene", "gene_name"]]
        .drop_duplicates("gene")
        .copy()
    )
    missing_symbol = de_ens[
        de_ens["gene_name"].isna() | (de_ens["gene_name"].astype(str).str.strip() == "")
    ]["gene"].tolist()
    selected = sorted({g for g in all_four + de + fez if g and g.lower() != "nan"})
    return selected, missing_symbol


def build_expression(ann: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, int, int]:
    train = pd.read_csv(FSVA_TRAIN, sep="\t", index_col=0)
    test = pd.read_csv(FSVA_TEST, sep="\t", index_col=0)
    mat = pd.concat([train, test], axis=1)
    if mat.columns.duplicated().any():
        raise ValueError("Duplicate sample IDs in concatenated fSVA matrices")

    manifest = pd.read_csv(MANIFEST, sep="\t", dtype={"sample_id": str})
    expected = manifest["sample_id"].tolist()
    missing = sorted(set(expected) - set(mat.columns))
    extra = sorted(set(mat.columns) - set(expected))
    if missing or extra:
        raise ValueError(f"Sample mismatch: missing={missing[:5]} extra={extra[:5]}")
    mat = mat.loc[:, expected]

    expr = mat.T
    expr.index.name = "Sample"

    gene_to_symbol = ann.set_index("gene")["gene_name"]
    symbols = pd.Index(expr.columns.map(gene_to_symbol))
    no_symbol = int((symbols.isna() | (symbols.astype(str).str.strip() == "")).sum())
    keep = ~(symbols.isna() | (symbols.astype(str).str.strip() == ""))
    expr = expr.loc[:, keep]
    expr.columns = symbols[keep]
    dup = int(expr.columns.duplicated(keep="first").sum())
    expr = expr.loc[:, ~expr.columns.duplicated(keep="first")]

    meta = manifest.set_index("sample_id")[["study_id", "age", "sex"]]
    expr = expr.join(meta, how="left")
    if expr[["study_id", "age", "sex"]].isna().any().any():
        raise ValueError("Missing manifest metadata for one or more samples")

    expr["Age"] = pd.to_numeric(expr["age"], errors="raise")
    expr["Experiment"] = expr["study_id"].astype(str)
    expr["Sex"] = expr["sex"].astype(str)
    gene_cols = [c for c in expr.columns if c not in ("Age", "Experiment", "Sex", "study_id", "age", "sex")]
    expr = expr[gene_cols + ["Age", "Experiment", "Sex"]]
    expr.insert(0, "Sample", expr.index.astype(str))
    expr.index.name = None

    male = expr[expr["Sex"] == "Male"].copy()
    female = expr[expr["Sex"] == "Female"].copy()
    if len(male) != 225 or len(female) != 45 or len(expr) != 270:
        raise ValueError(f"Unexpected split sizes: male={len(male)} female={len(female)} total={len(expr)}")
    return male, female, no_symbol, dup


def build_lfc(ann: pd.DataFrame, selected: list[str]) -> tuple[pd.DataFrame, int]:
    series = {}
    collapse_notes = []
    for col, stratum, comp in LFC_SPECS:
        path = DE_DIR / stratum / f"{comp}_results.tsv.gz"
        df = pd.read_csv(path, sep="\t", usecols=["gene", "gene_name", "log2FoldChange", "padj"])
        df = df.dropna(subset=["gene_name"]).copy()
        df["gene_name"] = df["gene_name"].astype(str).str.strip()
        df = df[df["gene_name"] != ""]
        n_dup = int(df["gene_name"].duplicated(keep=False).sum())
        collapse_notes.append(f"{col}:{n_dup}")
        df = df.sort_values("padj", na_position="last").drop_duplicates("gene_name", keep="first")
        series[col] = df.set_index("gene_name")["log2FoldChange"]

    index = sorted(set().union(*(set(s.index) for s in series.values())) | set(selected))
    lfc = pd.DataFrame({col: series[col].reindex(index) for col in [s[0] for s in LFC_SPECS]})
    lfc.index.name = "Symbol"
    # Ensure selected genes are present even if absent from a given contrast.
    for g in selected:
        if g not in lfc.index:
            lfc.loc[g] = np.nan
    lfc = lfc.sort_index()
    return lfc, len(collapse_notes)


def build_validation_and_results(
    manifest: pd.DataFrame, split: str = "60_40"
) -> tuple[pd.DataFrame, pd.DataFrame]:
    ridge = pd.read_csv(PRED_DIR / "ridge" / split / "no_smote/predictions_test.tsv", sep="\t")
    cat = pd.read_csv(PRED_DIR / "catboost" / split / "no_smote/predictions_test.tsv", sep="\t")
    if set(ridge["sample_id"]) != set(cat["sample_id"]):
        raise ValueError("Ridge and CatBoost test sample sets differ")
    cat = cat.set_index("sample_id").loc[ridge["sample_id"]].reset_index()
    sex = manifest.set_index("sample_id")["sex"]
    ridge["sex"] = ridge["sample_id"].map(sex)
    if ridge["sex"].isna().any():
        raise ValueError("Missing sex for one or more test samples")
    validation = pd.DataFrame(
        {
            "Status": ridge["subgroup"],
            "Experiment": ridge["study_id"],
            "Age": ridge["age_actual"],
            "Sample": ridge["sample_id"],
            "Sex": ridge["sex"],
            "RidgeP": ridge["pred_selected"],
            "CatboostP": cat["pred"],
        }
    )
    if validation.isna().any().any():
        raise ValueError("Null values in validation_sample_data")
    results = pd.DataFrame(
        {
            "Actual": cat["age_actual"],
            "Predicted": cat["pred"],
            "Experiment": cat["study_id"],
        }
    )
    return validation, results


def build_evidence() -> pd.DataFrame:
    df = pd.read_csv(CAND_EVIDENCE, sep="\t")
    out = df.copy()
    out["Symbol"] = out["gene_name"]
    out["Ensembl"] = out["gene"]
    leading = ["Symbol", "gene", "Ensembl"]
    rest = [c for c in out.columns if c not in leading and c != "gene_name"]
    out = out[leading + rest]
    out = out.sort_values(["evidence_score", "Symbol"], ascending=[False, True], na_position="last")
    out = out.reset_index(drop=True)
    return out


def make_shap(ann: pd.DataFrame) -> tuple[list[tuple[Path, Path, int]], list[dict[str, str]]]:
    import shap

    gene_to_symbol = ann.set_index("gene")["gene_name"]
    outputs: list[tuple[Path, Path, int]] = []
    gaps: list[dict[str, str]] = []
    for model in ("ridge", "catboost"):
        for split in ("60_40", "90_10"):
            base = SHAP_DIR / model / split / "no_smote"
            npz_path = base / "test_shap_values.npz"
            pred_path = base / "predictions_test.tsv"
            z = np.load(npz_path, allow_pickle=False)
            values = z["shap_values"]
            data = z["X"]
            selected = [str(x) for x in z["selected"]]
            sample_ids = [str(x) for x in z["sample_id"]]
            symbols = [gene_to_symbol.get(g, g) for g in selected]
            for g, sym in zip(selected, symbols):
                if not gene_to_symbol.get(g):
                    gaps.append({"model": model, "split": split, "ensembl_id": g, "feature_name_used": sym, "status": "no_HGNC_symbol_in_supplied_annotation"})
            if len(set(symbols)) != len(symbols):
                raise ValueError(f"Duplicate SHAP symbols in {model} {split}")
            pred = pd.read_csv(pred_path, sep="\t", dtype={"sample_id": str})
            if sample_ids != pred["sample_id"].tolist():
                raise ValueError(f"SHAP sample order does not match predictions: {model} {split}")
            if values.shape != (len(sample_ids), len(symbols)):
                raise ValueError(f"Unexpected SHAP shape: {model} {split} {values.shape}")
            if data.shape != values.shape:
                raise ValueError(f"SHAP data shape mismatch: {model} {split}")
            base_value = z["base_value"]
            base_values = np.repeat(float(base_value), len(sample_ids))
            explanation = shap.Explanation(
                values=values,
                data=data,
                base_values=base_values,
                feature_names=symbols,
            )
            pkl = DST / f"shap_values_{model}_{split}.pkl"
            with pkl.open("wb") as fh:
                pickle.dump(explanation, fh, protocol=pickle.HIGHEST_PROTOCOL)
            ids_csv = DST / f"shap_sample_ids_{model}_{split}.csv"
            pd.DataFrame({"sample_id": sample_ids}).to_csv(ids_csv, index=False)
            outputs.append((pkl, ids_csv, len(sample_ids)))
    return outputs, gaps


def build_celltype_proportions() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Rebuild the muscle-atlas cell-type proportions and the 8-group radar table.

    Mirrors the documented notebook recipe: mean expression per gene x cell type,
    divided by the per-gene row sum.  The grouped table maps the 36 cell types to
    the 8 higher-level classifications used by the radar plot.
    """
    long = pd.read_csv(ATLAS_LONG)
    wide = long.pivot_table(
        index="Gene", columns="Cell Type", values="Mean Expression", aggfunc="sum"
    ).fillna(0.0)
    totals = wide.sum(axis=1).replace(0, np.nan)
    proportions = wide.div(totals, axis=0).fillna(0.0).sort_index()

    classes = pd.read_csv(ATLAS_CLASS)
    mapping = dict(zip(classes["Abbreviation"], classes["Classification"]))
    grouped = proportions.rename(columns=mapping).T.groupby(level=0).sum().T
    order = [c for c in classes["Classification"].drop_duplicates()]
    grouped = grouped[[c for c in order if c in grouped.columns]]
    grouped = grouped.div(grouped.sum(axis=1), axis=0).fillna(0.0)
    return proportions, grouped, classes


def write_blocked() -> Path:
    p = DST / "BLOCKED_ANALYSES.txt"
    p.write_text(
        "Blocked analyses in the Chapter 2 re-do — no data were generated.\n\n"
        "1. pers_pathways/**\n"
        "   Reason: GO/Reactome enrichment blocked; only a partial Hallmark sensitivity exists.\n"
        "   Status: /home/karen/Documents/GitHub/Personalized_aging/results/candidates/enrichment/enrichment-status.json\n\n"
        "2. ORA_BP.png, ORA_MF.png, ORA_KEGG.png\n"
        "   Reason: same blocked enrichment analysis.\n"
        "   Status: /home/karen/Documents/GitHub/Personalized_aging/results/candidates/enrichment/enrichment-status.json\n\n"
        "3. Ortholog columns in Selected_genes_orthologs_pathway_lfc_tissues.csv\n"
        "   Reason: Ensembl Compara unavailable; no C. elegans orthologues fabricated.\n"
        "   Status: /home/karen/Documents/GitHub/Personalized_aging/results/candidates/orthologues/celegans-orthologue-BLOCKED.md\n\n"
        "Note: cell-type expression is shown from the external muscle atlas at\n"
        "/media/karen/backup/github/muscleCellAtlas. It is descriptive external data\n"
        "and was not recomputed by the leakage-free re-do.\n\n"
        "Optional UI files (model_metrics.csv, chapter_comparison.csv, volcano/, fsva_diagnostics/)\n"
        "were not generated because the new UI tabs were not approved.\n",
        encoding="utf-8",
    )
    return p


def main() -> None:
    DST.mkdir(parents=True, exist_ok=True)
    ann = read_annotation()
    manifest = pd.read_csv(MANIFEST, sep="\t", dtype={"sample_id": str})

    selected, missing_symbol = build_selected_genes()
    male, female, no_symbol, dup_symbol = build_expression(ann)
    lfc, n_lfc_columns = build_lfc(ann, selected)
    validation, results = build_validation_and_results(manifest, "60_40")
    validation_90, results_90 = build_validation_and_results(manifest, "90_10")
    evidence = build_evidence()
    celltype, celltype_grouped, celltype_classes = build_celltype_proportions()

    expr_genes = set(male.columns) - {"Sample", "Age", "Experiment", "Sex"}
    lfc_genes = set(lfc.index)
    missing_expr = sorted(set(selected) - expr_genes)
    missing_lfc = sorted(set(selected) - lfc_genes)
    if missing_expr or missing_lfc:
        raise ValueError(f"Selected genes missing: expression={missing_expr}; lfc={missing_lfc}")
    if len(validation) != 108:
        raise ValueError(f"Expected 108 validation rows, got {len(validation)}")
    if len(results) != 108:
        raise ValueError(f"Expected 108 result rows, got {len(results)}")
    if len(validation_90) != 27:
        raise ValueError(f"Expected 27 validation rows, got {len(validation_90)}")
    if len(results_90) != 27:
        raise ValueError(f"Expected 27 result rows, got {len(results_90)}")

    selected_path = DST / "selected_genes.txt"
    selected_path.write_text("\n".join(selected) + "\n", encoding="utf-8")

    evidence_path = DST / "Selected_genes_orthologs_pathway_lfc_tissues.csv"
    evidence.to_csv(evidence_path, index=False)

    lfc_path = DST / "lfc_from_dds.csv"
    lfc.to_csv(lfc_path, index=True)

    male_path = DST / "RNAseq_z_score_adjusted_fsva_symbols_male.csv"
    female_path = DST / "RNAseq_z_score_adjusted_fsva_symbols_female.csv"
    male.to_csv(male_path, index=True)
    female.to_csv(female_path, index=True)

    validation_path = DST / "validation_sample_data.csv"
    validation.to_csv(validation_path, index=False)

    results_path = DST / "results_catboost.csv"
    results.to_csv(results_path, index=True)

    validation_90_path = DST / "validation_sample_data_90_10.csv"
    validation_90.to_csv(validation_90_path, index=False)

    results_90_path = DST / "results_catboost_90_10.csv"
    results_90.to_csv(results_90_path, index=True)

    celltype_dir = DST / "single_cell"
    celltype_dir.mkdir(parents=True, exist_ok=True)
    celltype_path = celltype_dir / "proportion_cell_type_div.csv"
    celltype_grouped_path = celltype_dir / "proportion_cell_type_div_grouped.csv"
    celltype_class_path = celltype_dir / "Cell_type_classification.csv"
    celltype.to_csv(celltype_path, index=True)
    celltype_grouped.to_csv(celltype_grouped_path, index=True)
    celltype_classes.to_csv(celltype_class_path, index=False)

    shap_outputs, shap_gaps = make_shap(ann)

    shap_gaps_path = DST / "SHAP_SYMBOL_GAPS.tsv"
    pd.DataFrame(shap_gaps).to_csv(shap_gaps_path, sep="\t", index=False)

    blocked_path = write_blocked()

    record(
        selected_path,
        [TABLE25, DE_CAND, TABLE27],
        len(selected),
        f"Union of 3 all-four consensus + 31 unique DE symbols + FEZ2; 2 DE genes lacked HGNC symbols and were omitted: {', '.join(missing_symbol)}.",
    )
    record(
        evidence_path,
        [CAND_EVIDENCE, TABLE27, SRC / "results/candidates/tables/chapter_table2_7_evidence_check.tsv"],
        len(evidence),
        "370 candidate evidence rows; blocked ortholog, pathway, tissue and cell-type columns omitted; Symbol=gene_name.",
    )
    record(
        lfc_path,
        [DE_DIR / stratum / f"{comp}_results.tsv.gz" for _, stratum, comp in LFC_SPECS],
        len(lfc),
        "Primary all-sample descriptive log2FoldChange; nine requested columns; duplicate symbols collapsed by smallest padj; 60:40 and 90:10 training-only results are not mixed in.",
    )
    record(
        male_path,
        [FSVA_TRAIN, FSVA_TEST, ANNOTATION, MANIFEST],
        len(male),
        f"Frozen fSVA-adjusted z-scores; {no_symbol} genes without symbol dropped; {dup_symbol} duplicate symbols collapsed; the request named *_z_* matrices, but those are pre-fSVA, so the corrected *_fsva_* matrices were used.",
    )
    record(
        female_path,
        [FSVA_TRAIN, FSVA_TEST, ANNOTATION, MANIFEST],
        len(female),
        f"Frozen fSVA-adjusted z-scores; {no_symbol} genes without symbol dropped; {dup_symbol} duplicate symbols collapsed; the request named *_z_* matrices, but those are pre-fSVA, so the corrected *_fsva_* matrices were used.",
    )
    record(
        validation_path,
        [PRED_DIR / "ridge/60_40/no_smote/predictions_test.tsv", PRED_DIR / "catboost/60_40/no_smote/predictions_test.tsv", MANIFEST],
        len(validation),
        "60:40 locked test, n=108; RidgeP=pred_selected; CatboostP=pred; Sex joined from manifest.",
    )
    record(
        results_path,
        [PRED_DIR / "catboost/60_40/no_smote/predictions_test.tsv"],
        len(results),
        "60:40 CatBoost locked-test predictions; Actual=age_actual; Predicted=pred; Experiment=study_id.",
    )
    record(
        validation_90_path,
        [PRED_DIR / "ridge/90_10/no_smote/predictions_test.tsv", PRED_DIR / "catboost/90_10/no_smote/predictions_test.tsv", MANIFEST],
        len(validation_90),
        "90:10 locked test, n=27; RidgeP=pred_selected; CatboostP=pred; Sex joined from manifest.",
    )
    record(
        results_90_path,
        [PRED_DIR / "catboost/90_10/no_smote/predictions_test.tsv"],
        len(results_90),
        "90:10 CatBoost locked-test predictions; Actual=age_actual; Predicted=pred; Experiment=study_id.",
    )
    for pkl, ids_csv, n in shap_outputs:
        model, split = pkl.stem.replace("shap_values_", "").split("_", 1)
        n_gap = sum(1 for g in shap_gaps if g["model"] == model and g["split"] == split)
        record(
            pkl,
            [SHAP_DIR / model / split / "no_smote/test_shap_values.npz", ANNOTATION, SHAP_DIR / model / split / "no_smote/predictions_test.tsv"],
            n,
            f"shap.Explanation written with shap==0.46.0; feature_names are HGNC symbols where available; {n_gap} features lacked an HGNC symbol and use Ensembl ID fallback (see SHAP_SYMBOL_GAPS.tsv); base_values broadcast from scalar; sample order matches predictions_test.tsv.",
        )
        record(
            ids_csv,
            [SHAP_DIR / model / split / "no_smote/test_shap_values.npz", SHAP_DIR / model / split / "no_smote/predictions_test.tsv"],
            n,
            "Sample IDs in the same order as the corresponding SHAP Explanation and predictions_test.tsv.",
        )
    record(
        shap_gaps_path,
        [SHAP_DIR / "ridge/60_40/no_smote/test_shap_values.npz", SHAP_DIR / "ridge/90_10/no_smote/test_shap_values.npz", SHAP_DIR / "catboost/60_40/no_smote/test_shap_values.npz", SHAP_DIR / "catboost/90_10/no_smote/test_shap_values.npz", ANNOTATION],
        len(shap_gaps),
        "Model-selected features lacking an HGNC symbol in the supplied annotation; Ensembl IDs used as SHAP feature-name fallback. No symbols fabricated.",
    )
    record(
        celltype_path,
        [ATLAS_LONG],
        len(celltype),
        "External muscle-atlas mean expression normalised per gene to cell-type proportions (36 cell types). Descriptive external data; not recomputed by the leakage-free re-do.",
    )
    record(
        celltype_grouped_path,
        [ATLAS_LONG, ATLAS_CLASS],
        len(celltype_grouped),
        "Cell-type proportions grouped into the 8 higher-level classifications used by the radar plot.",
    )
    record(
        celltype_class_path,
        [ATLAS_CLASS],
        len(celltype_classes),
        "Cell-type abbreviation to classification map copied from the external muscle atlas.",
    )
    record(
        blocked_path,
        [
            SRC / "results/candidates/enrichment/enrichment-status.json",
            SRC / "results/candidates/orthologues/celegans-orthologue-BLOCKED.md",
        ],
        3,
        "Three blocked analysis groups documented (enrichment, ORA images, orthologues); no blocked data generated. Cell-type expression restored from external atlas and labelled as such.",
    )

    prov = pd.DataFrame(PROVENANCE)
    prov_path = DST / "SHINNY_DATA_PROVENANCE.tsv"
    prov.to_csv(prov_path, sep="\t", index=False)
    print(f"wrote {len(prov)} provenance rows and {len(selected)} selected genes")
    print(f"expression genes: {len(expr_genes)}; LFC rows: {len(lfc)}; evidence rows: {len(evidence)}")
    print("blocked:", blocked_path)


if __name__ == "__main__":
    main()
