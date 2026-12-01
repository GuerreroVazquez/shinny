from shiny import ui, render
from shiny.render import DataTable
from analysis import Analysis

samples_ui = ui.nav_panel(
    "Samples",
    ui.markdown(
        "Locked 60:40 test samples. **Sample** is the accession, **Age** the "
        "actual age, **Status** the study subgroup, **RidgeP / CatboostP** the "
        "predicted ages, and **Ridge_error / Catboost_error** the prediction "
        "minus the actual age. Use the search box to filter samples."
    ),
    ui.input_text("samples_search", "", placeholder="Search samples...", width="300px"),
    ui.output_data_frame("samples_table"),
)

def samples_server(input, output, session):
    @output
    @render.data_frame
    def samples_table():
        df = Analysis.sample_data().copy()
        df["Ridge_error"] = df["RidgeP"] - df["Age"]
        df["Catboost_error"] = df["CatboostP"] - df["Age"]
        cols = ["Sample", "Age", "Status", "RidgeP", "CatboostP", "Ridge_error", "Catboost_error"]
        result = df[cols].copy()
        numeric_cols = ["Age", "RidgeP", "CatboostP", "Ridge_error", "Catboost_error"]
        result[numeric_cols] = result[numeric_cols].round(2)
        search = input.samples_search()
        if search:
            mask = result.astype(str).apply(
                lambda col: col.str.contains(search, case=False, na=False)
            ).any(axis=1)
            result = result[mask]
        return DataTable(result, height="600px")
