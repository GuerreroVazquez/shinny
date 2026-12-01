from shiny import ui, render
from shiny.render import DataTable
import pandas as pd

gene_data = pd.read_csv("data/Selected_genes_orthologs_pathway_lfc_tissues.csv")
gene_data = gene_data.drop(
    columns=[
        c for c in gene_data.columns
        if c.startswith("in_chapter") or c.endswith("_present") or "_rank" in c
    ]
)
for column in gene_data.select_dtypes(include="number").columns:
    if column == "de_best_padj":
        gene_data[column] = gene_data[column].map(
            lambda value: f"{value:.2e}" if pd.notna(value) else ""
        )
    else:
        gene_data[column] = gene_data[column].round(2)

gene_ui = ui.nav_panel(
    "Selected Genes",
    ui.markdown(
        "Candidate-gene evidence. **Symbol / gene / Ensembl** identify the "
        "gene; **model_consistency**, **best_model_set** and the `in_*`, "
        "`both_*` and `all_four` columns show in which models and splits it "
        "was selected; the **de_*** columns summarise differential-expression "
        "evidence (best comparison, direction, log2 fold change, statistic "
        "and BH-adjusted p-value); **evidence_tier** and **evidence_score** "
        "rank overall support. Orthologue, pathway and tissue-expression "
        "columns are omitted because those analyses were unavailable."
    ),
    ui.tags.style(
        """
        shiny-data-frame .shiny-data-grid > table > thead > tr > th,
        shiny-data-frame .shiny-data-grid > table > tbody > tr > td {
            border-right: 1px solid #d6d6d6;
        }
        """
    ),
    ui.input_text("gene_search", "", placeholder="Search genes...", width="300px"),
    ui.output_data_frame("gene_table"),
)

def gene_server(input, output, session):
    @output
    @render.data_frame
    def gene_table():
        result = gene_data
        search = input.gene_search()
        if search:
            mask = result.astype(str).apply(
                lambda col: col.str.contains(search, case=False, na=False)
            ).any(axis=1)
            result = result[mask]
        return DataTable(result, height="600px")
