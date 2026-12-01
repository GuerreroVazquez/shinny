import numpy as np
import pandas as pd
import plotly.express as px
from shiny import ui, render
from shinywidgets import output_widget, render_widget
from analysis import Analysis


SPLIT_CHOICES = ["60:40", "90:10"]
MODEL_CHOICES = {"CatBoost": "CatboostP", "Ridge": "RidgeP"}


def _metrics(actual, predicted):
    residual = predicted - actual
    r2 = 1.0 - np.sum(residual ** 2) / np.sum((actual - actual.mean()) ** 2)
    rmse = float(np.sqrt(np.mean(residual ** 2)))
    return float(r2), rmse


def _selection(split, model):
    df = Analysis.sample_data_for_split(split)
    prediction_column = MODEL_CHOICES[model]
    return df, df["Age"].to_numpy(float), df[prediction_column].to_numpy(float)


catboost_validation_ui = ui.nav_panel(
    "Model Validation",
    ui.markdown(
        "Compare actual and predicted ages on the locked test sets. Choose a "
        "train–test split and model; the R² and RMSE for that combination are "
        "shown above the plot. Points are coloured by study and the dashed "
        "line marks perfect prediction."
    ),
    ui.layout_columns(
        ui.input_select("val_split", "Train–test split", choices=SPLIT_CHOICES, selected="90:10"),
        ui.input_select("val_model", "Model", choices=list(MODEL_CHOICES), selected="CatBoost"),
    ),
    ui.output_ui("validation_metrics"),
    output_widget("catboost_validation_output"),
)


def catboost_validation_server(input, output, session):
    @output
    @render.ui
    def validation_metrics():
        split = input.val_split()
        model = input.val_model()
        df, actual, predicted = _selection(split, model)
        r2, rmse = _metrics(actual, predicted)
        return ui.markdown(
            f"**{model} {split} locked test** (n = {len(df)}): "
            f"R² = {r2:.3f}, RMSE = {rmse:.2f} years."
        )

    @output
    @render_widget
    def catboost_validation_output():
        split = input.val_split()
        model = input.val_model()
        df, actual, predicted = _selection(split, model)

        plot_df = pd.DataFrame(
            {
                "Actual": actual,
                "Predicted": predicted,
                "Study": df["Experiment"],
                "Subgroup": df["Status"],
                "Sample": df["Sample"],
            }
        )
        fig = px.scatter(
            plot_df,
            x="Actual",
            y="Predicted",
            color="Study",
            hover_data=["Subgroup", "Sample"],
            labels={
                "Actual": "Actual age (years)",
                "Predicted": "Predicted age (years)",
                "Study": "Study",
            },
            title=f"{model} {split} — actual versus predicted age",
        )
        low = float(min(actual.min(), predicted.min()))
        high = float(max(actual.max(), predicted.max()))
        fig.add_shape(
            type="line", x0=low, y0=low, x1=high, y1=high,
            line=dict(color="grey", dash="dash"),
        )
        fig.update_layout(legend_title_text="Study")
        return fig
