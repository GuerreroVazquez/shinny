from functools import cache

import matplotlib.pyplot as plt
from shiny import ui, render
from ploting_profiles import prepare_box_plot_expression, prepare_violin_plot_expression
from data_cache import load_expression_data, META_COLUMNS


with open("data/selected_genes.txt") as f:
    selected_genes = f.read().splitlines()

gene_choices = {g: f"★ {g}" for g in selected_genes}


@cache
def _gene_lookup():
    return {
        str(gene).upper(): str(gene)
        for gene in load_expression_data().columns
        if gene not in META_COLUMNS
    }


def _not_found_figure(message):
    fig, ax = plt.subplots(figsize=(8, 2.5))
    ax.text(0.5, 0.5, message, ha="center", va="center")
    ax.axis("off")
    return fig

expression_ui = ui.nav_panel(
    "Violin",
    ui.page_fluid(
        ui.markdown(
            "Expression distribution of a selected gene. Choose a violin or "
            "box plot, group by the three age groups, and optionally split by "
            "sex. Stars mark significant pairwise t-tests between age groups."
        ),
        ui.page_sidebar(
            ui.sidebar(
                ui.input_selectize("gene_vb", "Gene", choices=gene_choices, options={"create": True}),
                ui.input_select("plot_type", "Plot", ["Violin Plot", "Box Plot"]),
                ui.input_checkbox("grouping", "Group by age group", True),
                ui.input_checkbox("split_sex", "Divide sex", False)
            ),
            ui.output_plot("ploting_plot")
        )
    )
)

def expression_server(input, output, session):
    @output
    @render.plot
    def ploting_plot():
        selected_gene = input.gene_vb()
        plot_type = input.plot_type()
        grouping = input.grouping()
        split_sex = input.split_sex()
        gene_data = load_expression_data()

        gene = _gene_lookup().get(str(selected_gene).strip().upper())
        if gene is None:
            return _not_found_figure(
                f"{selected_gene} was not found in the expression data"
            )

        if plot_type == "Violin Plot":
            fig = prepare_violin_plot_expression(gene_data=gene_data, gene=gene, age_group=grouping, sex_div=split_sex, save=None, plot=False, check_significance=True)
        elif plot_type == "Box Plot":
            fig = prepare_box_plot_expression(gene_data=gene_data, gene=gene, age_group=grouping, sex_div=split_sex, save=None, plot=False, check_significance=True)
        return fig
