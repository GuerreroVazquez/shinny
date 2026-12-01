from shiny import ui, render, reactive
from shinywidgets import output_widget, render_widget
from ploting_profiles import generate_goScatter
from analysis import Analysis


# Reactive value that holds the current top genes so other servers can update it
top_genes_rv = reactive.Value(list(Analysis.top_genes))

observe_lead_ui = ui.nav_panel(
    "Cell-type expression",
    ui.markdown(
        "Average expression of the leading genes across muscle cell types from "
        "the external muscle atlas (https://www.muscleageingcellatlas.org/), "
        "grouped into eight higher-level cell classes: Connective Tissue, "
        "Lymphoid, Muscle Cells, Myeloid, Nervous System, Red Blood Cell, "
        "Support Cells and Vascular Cells. Each axis is one class and values "
        "are per-gene proportions. These are descriptive external atlas values; "
        "genes absent from the atlas are listed below the selector."
    ),
    ui.layout_columns(
        ui.output_ui("dynamic_select"),
        ui.output_ui("genes_without_data_box"),
    ),
    output_widget("spidy_plot"),
)


def observe_lead_server(input, output, session):
    @reactive.Calc
    def split_genes_by_data():
        selected_genes = top_genes_rv()
        genes_with_data = []
        genes_without_data = []
        cell_expr = Analysis.proportion_cell_expression()
        for gene in selected_genes:
            if gene in cell_expr.index:
                genes_with_data.append(gene)
            else:
                genes_without_data.append(gene)
        return genes_with_data, genes_without_data

    @output
    @render.ui
    def dynamic_select():
        genes_with_data, _ = split_genes_by_data()
        return ui.input_select(
            "see_genes",
            "Select options below:",
            {gene: gene for gene in genes_with_data},
            selected=genes_with_data,
            multiple=True,
        )

    @output
    @render.ui
    def genes_without_data_box():
        _, genes_without_data = split_genes_by_data()
        value = ", ".join(genes_without_data)
        textarea_id = "genes_without_data_textarea"
        return ui.tags.div(
            ui.tags.label("Genes without atlas data", **{"for": textarea_id}),
            ui.tags.textarea(
                value,
                id=textarea_id,
                readonly=True,
                rows="3",
                style="width: 100%;",
            ),
        )

    @output
    @render_widget
    def spidy_plot():
        see_genes = list(input.see_genes())
        return generate_goScatter(
            genes=see_genes,
            expression=Analysis.proportion_cell_expression(),
        )
