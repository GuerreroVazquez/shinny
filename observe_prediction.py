from shiny import ui, render, reactive
from ploting_profiles import get_top_n_shap_values
from analysis import Analysis
from observe_lead_genes import top_genes_rv


DEFAULT_SPLIT = "60:40"


def _clamp_sample(value, n):
    try:
        value = int(value)
    except (TypeError, ValueError):
        value = 1
    return min(max(value, 1), n)


observe_pred_ui = ui.nav_panel(
    "Observe",
    ui.markdown(
        "Individual SHAP waterfall for one test sample. Each bar shows how "
        "much a gene pushes the predicted age above or below the model "
        "baseline. Choose the model and split above and step through samples "
        "with the arrows or sample number."
    ),
    ui.output_plot("shap_plot"),
    ui.layout_columns(
        ui.input_action_button("prev_sample", "⬅️"),
        ui.input_numeric("sample_number", "", 1, min=1, max=108),
        ui.input_action_button("next_sample", "➡️"),
    )
)

def observe_pred_server(input, output, session):
    @reactive.effect
    def _sync_sample_range():
        model = input.model()
        split = input.split()
        n = len(Analysis.shap_sample_ids(model, split))
        current = _clamp_sample(input.sample_number(), n)
        ui.update_numeric("sample_number", min=1, max=n, value=current)

    @output
    @render.plot
    def shap_plot():
        import shap
        model = input.model()
        split = input.split()
        ids = Analysis.shap_sample_ids(model, split)
        sample_number = _clamp_sample(input.sample_number(), len(ids)) - 1
        shap_values = Analysis.shap_values(model, split)
        shap_values_at_index = shap_values[sample_number]
        feature_names = shap_values.feature_names
        top_genes = get_top_n_shap_values(
            shap_values_at_index=shap_values_at_index,
            feature_names=feature_names,
            n=30,
        )
        Analysis.top_genes = top_genes
        top_genes_rv.set(list(top_genes))
        return shap.plots.waterfall(shap_values[sample_number])
