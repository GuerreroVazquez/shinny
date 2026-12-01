import pandas as pd
from functools import cache

MALE_EXPRESSION = "data/RNAseq_z_score_adjusted_fsva_symbols_male.csv"
FEMALE_EXPRESSION = "data/RNAseq_z_score_adjusted_fsva_symbols_female.csv"
META_COLUMNS = {"Sample", "Age", "Experiment", "Sex"}


@cache
def load_expression_data():
    male = pd.read_csv(MALE_EXPRESSION, index_col=0)
    female = pd.read_csv(FEMALE_EXPRESSION, index_col=0)
    return pd.concat([male, female], axis=0, ignore_index=True)


@cache
def get_all_gene_names():
    return sorted(set(load_expression_data().columns) - META_COLUMNS)
