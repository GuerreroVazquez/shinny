import matplotlib.pyplot as plt
import pandas as pd
from shiny import ui, render
from ploting_profiles import plot_lfc

selected_genes_file = "data/selected_genes.txt"
with open(selected_genes_file, "r") as file:
    selected_genes = file.read().splitlines()

DISPLAY_ORDER = [
    "young.vs.middle",
    "middle.vs.old",
    "young.vs.old",
    "young.vs.middle_female",
    "middle.vs.old_female",
    "young.vs.old_female",
    "young.vs.middle_male",
    "middle.vs.old_male",
    "young.vs.old_male",
]

DISPLAY_LABELS = {
    "young.vs.middle": "Young vs Middle Age",
    "middle.vs.old": "Middle Age vs Old",
    "young.vs.old": "Young vs Old",
    "young.vs.middle_female": "Young vs Middle Age (Female)",
    "middle.vs.old_female": "Middle Age vs Old (Female)",
    "young.vs.old_female": "Young vs Old (Female)",
    "young.vs.middle_male": "Young vs Middle Age (Male)",
    "middle.vs.old_male": "Middle Age vs Old (Male)",
    "young.vs.old_male": "Young vs Old (Male)",
}

lfc_data = pd.read_csv("data/lfc_from_dds.csv", index_col=0)
lfc_data.index.name = None
lfc_data = lfc_data.reset_index().rename(columns={"index": "Symbol"})

columns_to_plot = [c for c in DISPLAY_ORDER if c in lfc_data.columns]
display_labels = [DISPLAY_LABELS.get(c, c) for c in columns_to_plot]

gene_choices = {g: f"★ {g}" for g in selected_genes}
symbol_lookup = {
    str(symbol).upper(): str(symbol)
    for symbol in lfc_data["Symbol"].dropna().unique()
}


def _not_found_figure(message):
    fig, ax = plt.subplots(figsize=(8, 2.5))
    ax.text(0.5, 0.5, message, ha="center", va="center")
    ax.axis("off")
    return fig


gene_lfc_ui = ui.nav_panel(
    "LogFoldChange",
    ui.markdown(
        "Log2 fold change for the selected gene across the nine age "
        "comparisons in the total cohort, females and males. Positive values "
        "(blue) are up-regulated and negative values (orange) are "
        "down-regulated; the bar length shows the absolute fold change. "
        "You can also type a gene name that is not in the drop-down."
    ),
    ui.input_selectize(
        "gene_lfc", 
        "Select Gene:", 
        choices=gene_choices,
        options={"create": True},
    ),
    ui.output_plot("lfc_output"),
)

def gene_lfc_server(input, output, session):
    @output
    @render.plot
    def lfc_output():
        selected_gene = input.gene_lfc()

        if not selected_gene:
            return

        symbol = symbol_lookup.get(str(selected_gene).strip().upper())
        if symbol is None:
            return _not_found_figure(
                f"{selected_gene} was not found in the fold-change data"
            )

        fig = plot_lfc(
            symbol=symbol,
            candidate_genes=lfc_data,
            columns_to_plot=columns_to_plot,
            labels=display_labels,
        )

        return fig


