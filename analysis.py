from functools import cache
import pandas as pd
import pickle


SPLIT_FILES = {
    "60:40": "data/validation_sample_data.csv",
    "90:10": "data/validation_sample_data_90_10.csv",
}

SPLIT_SUFFIX = {"60:40": "60_40", "90:10": "90_10"}


class Analysis:

    top_genes = ["UNC13C", "EPB41L3", "LRRK2"]

    @staticmethod
    @cache
    def sample_data():
        return pd.read_csv(SPLIT_FILES["60:40"])

    @staticmethod
    @cache
    def sample_data_for_split(split):
        return pd.read_csv(SPLIT_FILES[split])

    @staticmethod
    @cache
    def proportion_cell_expression():
        return pd.read_csv(
            "data/single_cell/proportion_cell_type_div_grouped.csv", index_col=0
        )

    @staticmethod
    @cache
    def shap_values(model, split):
        suffix = SPLIT_SUFFIX[split]
        path = f"data/shap_values_{model.lower()}_{suffix}.pkl"
        with open(path, "rb") as handle:
            return pickle.load(handle)

    @staticmethod
    @cache
    def shap_sample_ids(model, split):
        suffix = SPLIT_SUFFIX[split]
        path = f"data/shap_sample_ids_{model.lower()}_{suffix}.csv"
        return pd.read_csv(path)["sample_id"].tolist()
