from shiny import ui

welcome_ui = ui.nav_panel(
    "Welcome",
    ui.div(
        {"style": "max-width: 850px; margin: 30px auto; padding: 0 20px;"},
        ui.h1("Welcome to the Muscle Ageing Explorer",
              class_="text-center mb-4"),
        ui.markdown(
            """
This Shiny application accompanies the study on
molecular signatures of skeletal muscle ageing.

## About the Study

We analysed RNA-Seq data from six independent experiments comprising
270 human muscle samples (*Vastus lateralis*). The final cohort contained
91 Young (< 35 years), 42 Middle Age (35–64 years) and 137 Old (≥ 65 years)
samples, with 45 female and 225 male samples.

This app presents the Chapter 2 analysis. Batch harmonisation uses frozen
surrogate-variable adjustment (fSVA), with preprocessing, feature selection,
scaling and hyperparameter selection fitted on the training data and then
applied to the held-out test set.

Both linear (Ridge regression) and non-linear (CatBoost) models were
developed to predict chronological age from gene expression profiles. These
metrics are **not directly comparable** with the original chapter values.
"""
        ),
        ui.hr(),
        ui.h4("Model Performance"),
        ui.HTML(
            """
<div style="display:flex; gap:20px; margin:15px 0 10px 0;">
  <div style="flex:1; padding:12px 18px; background:#eef7fb;
              border-left:4px solid #0072B2; border-radius:4px;">
    <strong>CatBoost 90:10</strong> (best model, n = 27)<br>
    R² = 0.868 (95% CI 0.747–0.938) &middot; RMSE = 7.88 years
  </div>
  <div style="flex:1; padding:12px 18px; background:#fdf6ee;
              border-left:4px solid #E69F00; border-radius:4px;">
    <strong>Ridge 90:10</strong> (n = 27)<br>
    R² = 0.505 &middot; RMSE = 15.26 years
  </div>
</div>
<div style="display:flex; gap:20px; margin:0 0 25px 0;">
  <div style="flex:1; padding:12px 18px; background:#eef7fb;
              border-left:4px solid #0072B2; border-radius:4px;">
    <strong>CatBoost 60:40</strong> (n = 108)<br>
    R² = 0.662 &middot; RMSE = 12.90 years
  </div>
  <div style="flex:1; padding:12px 18px; background:#fdf6ee;
              border-left:4px solid #E69F00; border-radius:4px;">
    <strong>Ridge 60:40</strong> (n = 108)<br>
    R² = 0.280 &middot; RMSE = 18.83 years
  </div>
</div>
<p style="font-size:0.9em; color:#555;">
The 90:10 test set contains only 27 samples and its confidence intervals are
wide; it is reported as a secondary generalisation check and must not be used
for model or feature selection. The 60:40 split provides 108 test samples.
</p>
"""
        ),
        ui.h4("Using This App"),
        ui.HTML(
            """
<table class="table table-bordered" style="width:100%;">
  <thead class="table-dark">
    <tr><th style="width:25%">Tab</th><th>Description</th></tr>
  </thead>
  <tbody>
    <tr><td>Samples</td><td>Locked-test sample metadata, predicted ages and prediction errors</td></tr>
    <tr><td>Selected Genes</td><td>Candidate-gene evidence: DE statistics, model membership and evidence tier</td></tr>
    <tr><td>LogFoldChange</td><td>Log₂ fold changes across the nine age and sex-stratified age comparisons</td></tr>
    <tr><td>Violin</td><td>Gene expression distributions by age group and sex</td></tr>
    <tr><td>Model Validation</td><td>Actual-versus-predicted age for Ridge and CatBoost at the 60:40 and 90:10 locked test sets</td></tr>
    <tr><td>SHAP</td><td>Individual SHAP waterfall plots and top features (Ridge and CatBoost, 60:40 and 90:10)</td></tr>
  </tbody>
</table>
"""
        ),
        ui.div(
            ui.markdown(
                """
**Unavailable analyses.** C. elegans orthologue filtering and GO/Reactome
enrichment could not be reproduced because the required external resources
were unavailable; they are omitted rather than fabricated. Cell-type expression
is shown from the external muscle atlas as descriptive data.
"""
            ),
            style="font-size:0.9em; color:#555;",
        ),
    ),
)
