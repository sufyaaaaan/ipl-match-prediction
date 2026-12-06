# Dataset and model validation against the literature (Lab 0/1)

## Dataset
`IPL_Dynamic_Match_Prediction_Final_Dataset.csv` - **290,752 rows x 40 columns**
(Lab requirement: >= 100k records and >= 35 features). Each row is the state of one
innings after one delivery; the **target** `target_team_won` is 1 if the batting
side went on to win the match (51.1% / 48.9% class balance, see `eda_summary.txt`).
Engineered columns (run rate, pressure index, phase flags, ...) are deterministic
functions of a few raw values, which is why the web form only asks for 14 inputs.

## Papers consulted (found by web search; abstracts/snippets reviewed, not full texts)
| Paper | What it supports |
|-------|------------------|
| Goel et al., *Journal of Sports Analytics* 7(3), 2021 - ball-by-ball IPL outcome prediction in the second innings | Task framing (outcome at every ball); reports ~76.5% accuracy for classical classifiers |
| Srikantaiah K C et al., "Prediction of IPL Match Outcome Using Machine Learning Techniques", arXiv:2110.01395 | Random Forest reported best of the compared models (88.10%) on pre-match data |
| Systematic review of ML in sports betting, arXiv:2410.21484 (cites Singh et al., 2019) | Reports Random Forest and XGBoost on IPL data; the XGBoost figure is secondary-reported and unverified here |
| Chakwate & Madhan, arXiv:2011.02122 (LSTM for cricket outcomes) | Notes few studies work at over/ball level; cites Jhawar et al. with Random Forest best (~75.7%) |
| ICRDICCT 2025, "Winning the IPL with Data" (SciTePress) | Random Forest compared with decision trees and KNN |

## Model choice and why
1. **Random Forest** - repeatedly reported as a strong performer on IPL data in the papers above; handles mixed categorical/numeric features, non-linear interactions (wickets x run rate x phase) and is robust to noisy engineered features.
2. **XGBoost** - gradient-boosted trees, the standard high-capacity tabular model and the other model family appearing in the literature for IPL data; it contrasts bagging (RF) with boosting.

Logistic regression was considered (one study found it best on a 2022 season subset)
but the assignment asks for two models; it is a candidate for future work.

## Important caveat the papers do not remove
Reported accuracies range from ~70% to 94%, and the high figures often come from
small, pre-match datasets or from validation that lets rows of the same match appear
in both train and test. Our own experiment reproduces this effect:
XGBoost scores **90.5%** accuracy on a plain random 80/20 row split but only **59.8%**
when whole matches are held out. We therefore select the model on the
**match-grouped 80/20 split** and report the random split only for comparison.
