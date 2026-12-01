from shiny import ui, reactive
from analysis import Analysis
from observe_prediction import observe_pred_ui, observe_pred_server
from observe_lead_genes import observe_lead_server, observe_lead_ui


gene_influence_ui = ui.nav_panel(
    "SHAP",
    ui.markdown(
        "Explore individual model explanations and cell-type expression for "
        "the leading genes. Choose the model and train–test split, then use "
        "the tabs below to see one sample or the atlas cell-type profile."
    ),
    ui.layout_columns(
        ui.input_select("model", "Model", choices=["Ridge", "Catboost"]),
        ui.input_select("split", "Train–test split", choices=["60:40", "90:10"]),
    ),
    ui.layout_sidebar(
        ui.sidebar(
            ui.input_text("sample_index", "Sample:", value="1"),
            ui.input_text("actual_age", "Actual Age:", value=""),
            ui.input_text("predicted_age", "Predicted Age:", value=""),
            ui.input_text("sarcopenic", "Subgroup:", value=""),
            ui.input_text("sample_id", "Sample id:", value=""),
            ui.input_text("experiment", "Experiment:", value=""),
        ),
        ui.page_fluid(
            ui.navset_pill(
                observe_pred_ui,
                observe_lead_ui,
                id="geneInfluence",
            )
        )
    )
)

def gene_influence_server(input, output, session):
    observe_pred_server(input=input, output=output, session=session)
    observe_lead_server(input=input, output=output, session=session)

    @reactive.effect
    def update_sample():
        split = input.split()
        sample_data = Analysis.sample_data_for_split(split)
        current_sample = input.sample_number()
        try:
            current_sample = int(current_sample)
        except (TypeError, ValueError):
            current_sample = 1
        current_sample = min(max(current_sample, 1), len(sample_data))

        sample_info = sample_data.iloc[current_sample - 1]
        model_name = input.model()
        prediction_column = "RidgeP" if model_name == "Ridge" else "CatboostP"

        ui.update_text("sample_index", value=str(current_sample))
        ui.update_text("actual_age", value=str(sample_info["Age"]))
        ui.update_text("predicted_age", value=str(sample_info[prediction_column]))
        ui.update_text("sarcopenic", value=str(sample_info["Status"]))
        ui.update_text("sample_id", value=str(sample_info["Sample"]))
        ui.update_text("experiment", value=str(sample_info["Experiment"]))
