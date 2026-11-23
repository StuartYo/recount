"""Hand-made answer key for the 6 new open-access papers in data/real2 (writes data/real2/key.json).

This is a held-out test set: the papers were chosen and this key was typed and frozen before any
Recount system (the regex baseline, the model, or the union mode) was run on them. It was typed by
an AI assistant (Claude) from the PDF text (pdfplumber) and checked against the publisher full text
(Europe PMC full-text XML); each entry carries a short excerpt so it can be checked against the PDF.

Each entry is one result whose test statistic, degrees of freedom (none for z) and p-value are
printed together in one sentence/clause or one table row (df may come from a column header).
Fields are the same as eval/real_key.py, plus `tail`:
  stat   as printed, minus sign written as ASCII "-" (the quote keeps the printed character, which
         is U+2212 in s01 and an ASCII hyphen in the PLOS ONE papers)
  df1/2  as printed; a thousands comma is dropped ("4,907" is stored as "4907", the quote keeps it);
         in s01 the df are printed as a subscript after the letter, e.g. t with subscript (118)
  p      as printed without the relation, including scientific notation ("1.108e-33")
  p_rel  "=", "<" or ">" (a printed "<=" would be stored as "<")
  tail   "two" unless the sentence itself says the test was one-tailed ("one"). For a one-tailed
         entry the printed p should equal one tail of the distribution, either P(T > t) or P(T < t)
         depending on the hypothesised direction (s03 uses both).
Results that cannot be checked as printed are listed in NOT_CHECKABLE with the reason.

  python eval/real2_key.py
"""
import json, pathlib
from collections import Counter

OUT = pathlib.Path(__file__).resolve().parents[1] / "data" / "real2" / "key.json"
K = []


def add(doc, where, test, stat, df1, df2, rel, p, quote, tail="two"):
    K.append(dict(doc=doc, where=where, test=test, stat=stat, df1=df1, df2=df2, p_rel=rel, p=p,
                  tail=tail, quote=quote))


# s01 Jung, Hwang and Lee (2024), Frontiers in Psychology. df printed as subscripts.
for st, rel, p, q in [("1.89", "=", "0.14", "no significant differences in mean age [F(3,116) = 1.89, p = 0.14]"),
                      ("1.03", "=", "0.38", "the number of cigarettes per day [F(3,116) = 1.03, p = 0.38]"),
                      ("0.99", "=", "0.40", "the age of first smoking [F(3,116) = 0.99, p = 0.40]"),
                      ("190.83", "<", "0.001", "[F(3,116) = 190.83, p < 0.001, eta_p2 = 0.83; t(118) = 23.43, ...]")]:
    add("s01", "text", "F", st, "3", "116", rel, p, q)
add("s01", "text", "t", "23.43", "118", None, "<", "0.001", "eta_p2 = 0.83; t(118) = 23.43, p < 0.001, MD(Mean Difference) = 21.87]")
for st, rel, p, q in [("10.17", "<", "0.001", "ASI-3 ... [MD (Mean Difference) = 22.93, t(118) = 10.17, p < 0.001]"),
                      ("4.09", "<", "0.001", "management of negative affect in SMQ ... [MD = 5.02, t(118) = 4.09, p < 0.001]"),
                      ("-3.02", "<", "0.01", "Self-efficacy in Smoking Cessation ... [MD = 2.38, t(118) = −3.02, p < 0.01]"),
                      ("-4.44", "<", "0.001", "PPFI was significantly lower [MD = 6.97, t(118) = −4.44, p < 0.001]"),
                      ("4.86", "<", "0.001", "subscale of avoidance in PPFI ... [MD = 4.88, t(118) = 4.86, p < 0.001]"),
                      ("4.35", "<", "0.001", "Psychological Reactance Scale ... [MD = 6.25, t(118) = 4.35, p < 0.001]"),
                      ("0.95", "=", "0.34", "time to first fixation on warnings ... [t(118) = 0.95, p = 0.34]"),
                      ("1.56", "=", "0.12", "fixation duration on warnings compared to brandings ... [t(118) = 1.56, p = 0.12]")]:
    add("s01", "text", "t", st, "118", None, rel, p, q)
add("s01", "text", "t", "0.60", "58", None, "=", "0.55", "distress tolerance ... [t(58) = 0.60, p = 0.55]")
add("s01", "text", "t", "2.54", "58", None, "<", "0.05", "a significant difference in performance [t(58) = 2.54, p < 0.05]")
for st, rel, p, q in [("30.55", "<", "0.001", "STAI-X-1 ... significant effect of stress [F(3,116) = 30.55, p < 0.001, eta_p2 = 0.21]"),
                      ("1.63", "=", "0.21", "but not anxiety [F(3,116) = 1.63, p = 0.21]"),
                      ("3.36", "=", "0.07", "no significant interaction between stress and anxiety [F(3,116) = 3.36, p = 0.07]"),
                      ("8.14", "<", "0.01", "Craving-VAS ... main effects of anxiety and stress [F(3,116) = 8.14, p < 0.01, eta_p2 = 0.07; ...]"),
                      ("34.96", "<", "0.001", "Craving-VAS ... [...; F(3,116) = 34.96, p < 0.001, eta_p2 = 0.23]"),
                      ("1.45", "=", "0.23", "Craving-VAS ... but no interaction [F(3,116) = 1.45, p = 0.23]"),
                      ("4.04", "<", "0.05", "time to first fixation ... interaction between time and anxiety [F(3,116) = 4.04, p < 0.05, eta_p2 = 0.03]"),
                      ("7.75", "<", "0.01", "fixation duration ... three-way interaction [F(3,116) = 7.75, p < 0.01, eta_p2 = 0.06]")]:
    add("s01", "text", "F", st, "3", "116", rel, p, q)
add("s01", "text", "F", "4.82", "2", "117", "<", "0.05", "PPFI by fixation group ... significant effect [F(2,117) = 4.82, p < 0.05, eta_p2 = 0.08]")
add("s01", "text", "F", "8.46", "3", "116", "<", "0.01", "PPFI two-way ANOVA ... significant interaction [F(3,116) = 8.46, p < 0.01, eta_p2 = 0.07]")

# s02 Wong, Williams, Williams and Baez-Mendoza (2024), Frontiers in Psychology
add("s02", "text", "t", "14.084", "254", None, "=", "1.108e-33", "n = 255, t(254) = 14.084, p = 1.108e-33, one-sample t-test with mean 0.5")
for st, d, p, q in [("0.890", "508", "0.374", "'white' versus 'black' (t(508) = 0.890, p = 0.374; independent samples t-test)"),
                    ("8.203", "508", "1.935e-15", "'female' over 'male' (t(508) = 8.203, p = 1.935e-15)"),
                    ("29.405", "507", "9.977e-112", "'happy' over 'angry' (t(507) = 29.405, p = 9.977e-112)"),
                    ("19.083", "508", "1.304e-61", "'well-dressed' over 'poorly-dressed' (t(508) = 19.083, p = 1.304e-61)")]:
    add("s02", "text", "t", st, d, None, "=", p, q)
for st, d2, rel, p, q in [
        ("278.450", "4907", "<", "0.001", "race and dress ... [F(1, 4,907) = 278.450, p < 0.001, Omega2 = 2.51%; ...]"),
        ("2.069", "4907", "=", "0.150", "race and dress ... F(1, 4,907) = 2.069, p = 0.150, Omega2 = 0.01%"),
        ("4.030", "4907", "=", "0.045", "race and dress ... F(1, 4,907) = 4.030, p = 0.045, Omega2 = 0.03%, respectively]"),
        ("39.995", "11009", "<", "0.001", "race and gender ... [F(1, 11,009) = 39.995, p < 0.001, Omega2 = 0.17%; ...]"),
        ("0.893", "11009", "=", "0.345", "race and gender ... F(1, 11,009) = 0.893, p = 0.345"),
        ("0.011", "11009", "=", "0.917", "race and gender ... F(1, 11,009) = 0.011, p = 0.917, ..., respectively]"),
        ("384.393", "4873", "<", "0.001", "race and emotion ... [F(1,4,873) = 384.393, p < 0.001, Omega2 = 3.56%; ...]"),
        ("0.691", "4873", "=", "0.406", "race and emotion ... F(1, 4,873) = 0.691, p = 0.406, Omega2 = -0.003%, respectively]"),
        ("921.597", "10931", "<", "0.001", "emotion and gender ... [F(1, 10,931) = 921.597, p < 0.001, Omega2 = 3.8%; ...]"),
        ("37.849", "10931", "=", "8e-10", "emotion and gender ... F(1, 10,931) = 37.849, p = 8e-10, Omega2 = 0.15%"),
        ("0.318", "10931", "=", "0.573", "emotion and gender ... F(1, 10,931) = 0.318, p = 0.573"),
        ("64.3", "10972", "=", "1.18e-15", "gender and dress ... [F(1, 10,972) = 64.3, p = 1.18e-15, Omega2 = 0.27%; ...]"),
        ("407.072", "10972", "=", "6.4e-89", "gender and dress ... F(1, 10,972) = 407.072, p = 6.4e-89, Omega2 = 1.71%"),
        ("0.675", "10972", "=", "0.411", "gender and dress ... F(1, 10,972) = 0.675, p = 0.411, Omega2 = 2.51%]"),
        ("115.746", "4842", "=", "1.08e-26", "dress and emotion ... [F(1, 4,842) = 115.746, p = 1.08e-26, Omega2 = 1.07%; ...]"),
        ("392.110", "4842", "=", "5.5e-84", "dress and emotion ... F(1, 4,842) = 392.110, p = 5.5e-84, Omega2 = 3.63%"),
        ("0.493", "4842", "=", "0.483", "dress and emotion ... F(1, 4,842) = 0.493, p = 0.483, Omega2 < 0.00%; Figure 3]")]:
    add("s02", "text", "F", st, "1", d2, rel, p, q)
for st, d, p, q in [("3.39", "5164", "0.0006", "female, happy, and well-dressed ... higher than chance [t(5164) = 3.39, p = 0.0006; ...]"),
                    ("14.69", "3054", "6.36e-49", "higher than chance [...; t(3054) = 14.69, p = 6.36e-49; ...]"),
                    ("11.43", "3147", "1.06e-29", "higher than chance [...; t(3147) = 11.43, p = 1.06e-29, respectively; one sample t-test against 0.5]"),
                    ("5.94", "5201", "2.87e-9", "male, angry, and poorly-dressed ... lower than chance [t(5201) = 5.94, p = 2.87e-9; ...]"),
                    ("21.12", "3148", "1e-92", "lower than chance [...; t(3148) = 21.12, p = 1e-92; ...]"),
                    ("12.75", "3068", "2.5e-36", "lower than chance [...; t(3068) = 12.75, p = 2.5e-36, respectively; one sample t-test against 0.5]"),
                    ("0.62", "3050", "0.53", "Black or White characters ... [t(3050) = 0.62, p = 0.53; ...]"),
                    ("1.15", "3123", "0.24", "Black or White characters ... [...; t(3123) = 1.15, p = 0.24, respectively; ...]"),
                    ("6.18", "508", "1.251e-09", "two agents ... significant increase ... [t(508) = 6.18, p = 1.251e-09; ...]"),
                    ("18.65", "508", "1.592e-59", "two agents ... [...; t(508) = 18.65, p = 1.592e-59; ...]"),
                    ("11.013", "508", "1.922e-25", "two agents ... [...; t(508) = 11.013, p = 1.922e-25, respectively]"),
                    ("0.569", "508", "0.57", "no significant changes in preference related to the race characteristics (t(508) = 0.569, p = 0.57; Figure 4)"),
                    ("5.0828", "137", "1.20e-06", "both female and male participants preferred female agents [t(137) = 5.0828, p = 1.20e-06, power = 99%; ...]"),
                    ("5.9032", "113", "3.81e-08", "preferred female agents [...; t(113) = 5.9032, p = 3.81e-08, power = 100%, respectively; ...]"),
                    ("3.59", "18", "0.00207", "black respondents showed an ingroup preference (t(18) = 3.59, p = 0.00207, power = 90.9%, ...)"),
                    ("0.3945", "209", "0.69359", "white respondents did not show a preference (t(209) = 0.3945, p = 0.69359, power = 6.0%; ...)"),
                    ("9.63", "28", "2.19e-10", "upper quartile (t(28) = 9.63, p = 2.19e-10, power = 100%; Paired samples t-test)"),
                    ("7.7372", "73", "4.38e-11", "lower quartile (t(73) = 7.7372, p = 4.38e-11, power = 100%; Paired samples t-test)")]:
    add("s02", "text", "t", st, d, None, "=", p, q)

# s03 Schachtman and Kaiser (2024), PLOS ONE
add("s03", "text", "chi2", "1.03", "1", None, "=", ".311", "did not vary by study condition (X2_S1(1, N = 296) = 1.03, p = .311; ...")
add("s03", "text", "chi2", "1.14", "1", None, "=", ".256", "... X2_S2(1, N = 601) = 1.14, p = .256; ...")
add("s03", "text", "chi2", "0.23", "1", None, "=", ".634", "... X2_S3(1, N = 587) = 0.23, p = .634)")
add("s03", "text", "t", "0.52", "295", None, "=", ".698", "Study 1: a one-tailed independent samples t-test ... by question number, t(295) = 0.52, p = .698, d = 0.06", tail="one")
add("s03", "text", "t", "0.43", "295", None, "=", ".668", "Study 1: a one-tailed independent samples t-test ... or time in seconds, t(295) = 0.43, p = .668, d = 0.05", tail="one")
add("s03", "text", "F", "0.04", "1", "289", "=", ".843", "Study 1: participant gender did not moderate the effect by question number (F(1, 289) = 0.04, p = .843, ...")
add("s03", "text", "F", "0.002", "1", "289", "=", ".961", "Study 1: ... or by time in seconds (F(1, 289) = 0.002, p = .961, ...")
add("s03", "text", "chi2", "12.45", "1", None, "<", ".001", "Study 2: the exclusions varied significantly by study condition, X2(1, N = 118) = 12.45, p < .001")
add("s03", "text", "t", "-2.16", "600", None, "=", ".984", "Study 2: a one-tailed independent samples t-test ... by question number, t(600) = -2.16, p = .984, d = -0.18", tail="one")
add("s03", "text", "t", "-1.77", "600", None, "=", ".961", "Study 2: a one-tailed ... or time in seconds t(600) = -1.77, p = .961, d = -0.14", tail="one")
add("s03", "text", "t", "-2.16", "600", None, "=", ".031", "un-preregistered two-tailed t-test ... by question number, t(600) = -2.16, p = .031, d = -0.18")
add("s03", "text", "t", "-1.77", "600", None, "=", ".077", "marginally significant by time in seconds, t(600) = -1.77, p = .077, d = -0.14")
for st, d2, p, q in [("4.56", "581", ".033", "Study 2: a main effect by question number ... (F(1, 581) = 4.56, p = .033, ..."),
                     ("4.04", "581", ".045", "qualified by a significant interaction, F(1, 581) = 4.04, p = .045, ..."),
                     ("8.50", "581", ".004", "men participants drove the main effect ... F(1, 581) = 8.50, p = .004, ..."),
                     ("0.01", "581", ".930", "Women did not differ significantly ... F(1, 581) = 0.01, p = .930, ..."),
                     ("2.61", "465", ".107", "failed the manipulation check were excluded, this interaction was not significant, F(1, 465) = 2.61, p = .107"),
                     ("5.24", "465", ".022", "However, the omnibus main effect held, F(1, 465) = 5.24, p = .022")]:
    add("s03", "text", "F", st, "1", d2, "=", p, q)
add("s03", "text", "chi2", "0.05", "1", None, "=", "0.816", "Study 3: the exclusions did not vary by study condition, X2(1, N = 59) = 0.05, p = 0.816")
add("s03", "text", "F", "0.80", "1", "574", "=", ".372", "Study 3: did not moderate the effect by question number (F(1, 574) = 0.80, p = .372, ...")
add("s03", "text", "F", "0.89", "1", "574", "=", ".347", "Study 3: ... or by time in seconds (F(1, 574) = 0.89, p = .347, ...")
for st, p, q in [("-1.19", ".236", "meta-analysis ... by question number: d = -0.06, SE = .05, Z = -1.19, 95% CI = [-0.16, 0.04], p = .236"),
                 ("-0.95", ".342", "meta-analysis ... by seconds: d = -0.05, SE = .05, Z = -0.95, 95% CI = [-0.15, 0.05], p = .342"),
                 ("-1.34", ".180", "meta-analyses ... sexual harassment: d = -0.07, SE = .05, Z = -1.34, 95% CI = [-0.17, 0.03], p = .180"),
                 ("-1.34", ".180", "meta-analyses ... psychological harm: d = -0.07, SE = .05, Z = -1.34, 95% CI = [-0.17, 0.03], p = .180"),
                 ("-0.60", ".594", "meta-analyses ... consequences for manager ...: d = -0.04, SE = .07, Z = -0.60, 95% CI = [-0.17, 0.09], p = .594")]:
    add("s03", "text", "z", st, None, None, "=", p, q)

# s04 Sun, Zuo, Chen and Zhu (2024), PLOS ONE
for st, d1, d2, rel, p, q in [
        ("7.795", "4", "39", "<", "0.001", "P2, no immediate reward: main effect of electrode site, F(4, 39) = 7.795, p < 0.001"),
        ("1.152", "4", "39", "=", "0.347", "P2, no immediate reward: interaction ..., F(4, 39) = 1.152, p = 0.347 > 0.05"),
        ("1.601", "1", "42", "=", "0.213", "P2, no immediate reward: main effect of diagnosticity ..., F(1, 42) = 1.601, p = 0.213 > 0.05"),
        ("15.321", "4", "39", "<", "0.001", "P2, immediate reward: main effect of electrode sites, F(4, 39) = 15.321, p<0.001"),
        ("0.249", "4", "39", "=", "0.909", "P2, immediate reward: no significant interaction ..., F(4, 39) = 0.249, p = 0.909>0.05"),
        ("4.602", "1", "42", "=", "0.038", "P2, immediate reward: The diagnosticity effect was significant, F(1, 42) = 4.602, p = 0.038<0.05"),
        ("19.445", "4", "39", "<", "0.001", "N2, no immediate reward: main effect of electrode sites, F(4, 39) = 19.445, p<0.001"),
        ("0.427", "4", "39", "=", "0.788", "N2, no immediate reward: no significant interaction ..., F(4, 39) = 0.427, p = 0.788>0.05"),
        ("3.277", "1", "42", "=", "0.077", "N2, no immediate reward: diagnosticity effect was not significant, F(1, 42) = 3.277, p = 0.077>0.05"),
        ("17.754", "4", "39", "<", "0.001", "N2, immediate reward: main effect of electrode sites, F(4, 39) = 17.754, p <0.001"),
        ("1.401", "4", "39", "=", "0.252", "N2, immediate reward: interaction ... was not significant, F(4, 39) = 1.401, p = 0.252>0.05"),
        ("4.515", "1", "42", "=", "0.040", "N2, immediate reward: the diagnosticity effect was significant, F(1, 42) = 4.515, P = 0.040<0.05")]:
    add("s04", "text", "F", st, d1, d2, rel, p, q)
for st, rel, p, q in [("0.187", "=", "0.853", "forwarding rate, no immediate reward group ..., t(42) = 0.187, p = 0.853>0.05"),
                      ("4.236", "<", "0.001", "forwarding rate, immediate reward group ..., t(42) = 4.236, p < 0.001"),
                      ("0.198", "=", "0.844", "attitude change, absence of immediate rewards ..., t(42) = 0.198, p = 0.844>0.05"),
                      ("2.493", "=", "0.017", "attitude change, immediate rewards present ..., t(42) = 2.493, p = 0.017<0.05")]:
    add("s04", "text", "t", st, "42", None, rel, p, q)

# s05 Lee and Kim (2024), PLOS ONE
for st, d1, d2, rel, p, q in [
        ("24.54", "2", "138", "<", ".0001", "response time ANOVA: main effect of block was observed, F(2,138) = 24.54, eta_p2 = 0.26, p < .0001"),
        ("22.26", "1", "69", "<", ".0001", "faster in block 3 ... than in block 1 ..., F(1,69) = 22.26, eta_p2 = 0.24, p < .0001"),
        ("40.81", "1", "69", "<", ".0001", "and in block 2 ... than in block 1, F(1,69) = 40.81, eta_p2 = 0.37, p < .0001"),
        ("11.42", "1", "69", "=", ".001", "A significant main effect of emotion was observed, F(1,69) = 11.42, eta_p2 = 0.14, p = .001"),
        ("4.68", "2", "138", "=", ".011", "There was a significant three-way interaction, F(2,138) = 4.68, eta_p2 = 0.06, p = .011"),
        ("16.96", "1", "69", "<", ".0001", "For block 2, there was a main effect of emotion, F(1,69) = 16.96, eta_p2 = 0.20, p < .0001"),
        ("7.64", "1", "69", "=", ".007", "For block 3, ... interaction effect of group and emotion, F(1,69) = 7.64, eta_p2 = 0.10, p = .007"),
        ("6.02", "3", "207", "=", ".001", "attentional orienting ... main effect of emotion, F(3,207) = 6.02, eta_p2 = 0.08, p = .001"),
        ("10.42", "1", "69", "=", ".002", "orienting ... happy faces than for fearful faces, F(1,69) = 10.42, eta_p2 = 0.13, p = .002"),
        ("14.19", "1", "69", "<", ".0001", "orienting ... and sad faces, F(1,69) = 14.19, eta_p2 = 0.17, p < .0001"),
        ("7.04", "1", "69", "=", ".010", "orienting scores for angry faces were greater than those for sad faces, F(1,69) = 7.04, eta_p2 = 0.09, p = .010"),
        ("8.23", "3", "207", "<", ".0001", "attentional disengagement ... main effect of emotion, F(3,207) = 8.23, eta_p2 = 0.11, p < .0001"),
        ("14.54", "1", "69", "<", ".0001", "disengagement ... angry faces than for happy faces, F(1,69) = 14.54, eta_p2 = 0.17, p < .0001"),
        ("5.19", "1", "69", "=", ".026", "disengagement ... and sad faces, F(1,69) = 5.19, eta_p2 = 0.07, p = .026"),
        ("22.74", "1", "69", "<", ".0001", "disengagement ... fearful faces were greater than for happy, F(1,69) = 22.74, eta_p2 = 0.25, p < .0001"),
        ("7.50", "1", "69", "=", ".008", "disengagement ... and sad faces, F(1,69) = 7.50, eta_p2 = 0.10, p = .008")]:
    add("s05", "text", "F", st, d1, d2, rel, p, q)

# s06 Ditrich, Reinhardt, Roth and Sassenberg (2024), PLOS ONE
for st, rel, p, row in [("37.14", "<", ".001", "1. Anxious"), ("34.15", "<", ".001", "2. Angry"), ("0.44", "=", ".648", "3. IER"),
                        ("0.85", "=", ".428", "4. Sympathy"), ("2.62", "=", ".074", "5. Support.")]:
    add("s06", "table", "F", st, "2", "253", rel, p, f"Table 1 (column F(2,253)), {row}: {st}, p {rel} {p}")
for st, rel, p, row in [("0.54", "=", ".593", "IER"), ("2.62", "=", ".010", "sympathy"), ("1.03", "=", ".306", "supportiveness")]:
    add("s06", "table", "t", st, "176", None, rel, p, f"Table 3 (column t(176)), {row}: {st}, p {rel} {p}")
for st, rel, p, q in [("19.53", "<", ".001", "within participants, sympathy positively relates to supportiveness, B = 0.55, SE = 0.03, z = 19.53, p < .001"),
                      ("3.99", "<", ".001", "Between participants, sympathy is related to IER, B = 0.32, SE = 0.08, z = 3.99, p < .001"),
                      ("8.36", "<", ".001", "and in turn predicts supportiveness, B = 0.74, SE = 0.09, z = 8.36, p < .001"),
                      ("-0.20", "=", ".845", "IER does not have a direct effect on supportiveness, B = -0.01, SE = 0.06, z = -0.20, p = .845"),
                      ("3.83", "<", ".001", "the indirect effect of IER on supportiveness via sympathy ..., B = 0.23, SE = 0.06, z = 3.83, p < .001")]:
    add("s06", "text", "z", st, None, None, rel, p, q)
for st, rel, p, row in [("31.44", "<", ".001", "Anger, Behaviour"), ("11.47", "<", ".001", "Anxiety, Behaviour"),
                        ("-1.46", "=", ".146", "Sympathy, Behaviour"), ("3.99", "<", ".001", "Sympathy, IER"),
                        ("-0.48", "=", ".631", "Sympathy, IER x Behaviour"), ("-2.31", "=", ".021", "Supportiveness, Behaviour"),
                        ("3.12", "=", ".002", "Supportiveness, IER"), ("0.05", "=", ".963", "Supportiveness, IER x Behaviour")]:
    add("s06", "table", "z", st, None, None, rel, p, f"Table 6 (z, p), {row}: z = {st}, p {rel} {p}")
add("s06", "table", "t", "-36.27", "296.53", None, "<", ".001",
    "Table 7 (column t(372)), Anger: -36.27 with footnote a 'df anger = 296.53', p < .001")
for st, rel, p, row in [("-0.74", "=", ".463", "IER"), ("2.42", "=", ".016", "sympathy"), ("3.70", "<", ".001", "supportiveness")]:
    add("s06", "table", "t", st, "372", None, rel, p, f"Table 7 (column t(372)), {row}: {st}, p {rel} {p}")
for st, rel, p, q in [("-1.09", "=", ".277", "meta-analytical ... IER x Behaviour interaction ... was r = -0.04, SE = 0.03, z = -1.09, p = .277"),
                      ("0.51", "=", ".613", "For supportiveness ... r = 0.02, SE = 0.03, z = 0.51, p = .613"),
                      ("5.89", "<", ".001", "meta-analytical main effect of IER on sympathy ... r = 0.23, SE = 0.04, z = 5.89, p < .001"),
                      ("4.19", "<", ".001", "main effect of IER on supportiveness ... r = 0.22, SE = 0.05, z = 4.19 p < .001")]:
    add("s06", "text", "z", st, None, None, rel, p, q)

NOT_CHECKABLE = [
    dict(doc="s01", what="Tables 1 to 5: t and F test statistics with significance stars",
         why="No df and no p-value printed in the tables (stars only). The same results appear in the text with df and p."),
    dict(doc="s02", what="r = 0.523, p = 4.102e-14 (Pearson correlation across all characteristics, text)",
         why="No df or N printed with the correlation."),
    dict(doc="s02", what="F(1, 4,873) < 0.001, p = 0.987 (race and emotion, text)",
         why="The statistic is printed only as an upper bound (F < 0.001), not as a value."),
    dict(doc="s02", what="Partial correlations r = -0.067, -0.1408, -0.0709, -0.084, 0.061, 0.003, 0.006, 0.02 with p (text, n = 255 participants)",
         why="Partial correlations: the df depends on the number of controlled variables, which is not printed. "
             "With df = 253 the small r would not give the printed small p (e.g. r = -0.067 gives two-sided p about .29), "
             "so the p-values were probably computed over trials, not participants; cannot be checked as printed."),
    dict(doc="s02", what="Tables 4 and 6 (LME coefficients): estimate, SE, t-stat and p",
         why="No df printed (Table 4 gives the number of observations, not df)."),
    dict(doc="s02", what="p-values without a statistic (all p < 1e-32; p = 0.22; p = 0.054; demographic LME p-values)",
         why="No test statistic printed."),
    dict(doc="s03", what="r = 0.96, p < .001; r = 0.97, p < .001; r = 0.96, p < .001 (correlations of the two threshold measures)",
         why="No df or N printed with the correlation."),
    dict(doc="s03", what="Ten t-tests whose sentence does not say one- or two-tailed: Study 1 t(295) = 0.09, 0.25, 0.49; "
                         "Study 2 t(600) = -1.45, -1.26 and t(599) = -1.06; Study 3 t(586) = 0.07, -0.04, -0.74, -1.09",
         why="One-sided unclear. The paper pre-registered one-tailed tests for Studies 1 and 2 and a two-tailed power analysis "
             "for Study 3. By hand the printed p fit one-tailed values (e.g. t(295) = 0.09 gives one-tailed p = .46 or .54, "
             "printed .535), not two-tailed ones."),
    dict(doc="s04", what="Mauchly's test of sphericity p < 0.001 (four times)",
         why="No test statistic or df printed."),
    dict(doc="s05", what="t = 2.74, p = .008; t = 2.15, p = .035 (two-sample t tests) and the PROCESS moderation t values "
                         "(t = 1.97, p = .052; t = 2.44, p = .017; t = .48, p = .63; t = -1.37, p = .17; t = 2.17, p = .03; t = 2.09, p = .04)",
         why="No df printed. By hand with df 69 (two groups of 35 and 36) the two-sample t tests give p = .0078 and .035: consistent."),
    dict(doc="s05", what="Table 1: t and p for the group comparisons (16 rows, several negative with U+2212)",
         why="No df printed in the table (group sizes n = 35 and 36 are in the header, df not)."),
    dict(doc="s05", what="F(1,69) and F(2,138) values reported with 'ns' or no p (e.g. F(1,69) = 0.179, ns; F(1,69) = 1.90), and 'Fs < 0.09', 'Fs < 0.8'",
         why="No p-value printed."),
    dict(doc="s06", what="Tables 2, 4 and 8 (regression): B, SE, beta, t and p",
         why="The df are printed only in the table footnote ('df for main effects: 252; df for interactions: 250' etc.), "
             "not in the row or column header."),
    dict(doc="s06", what="Pairwise contrasts in Study 1 text (p = .001, p < .001, p = .011, ...)",
         why="No test statistic printed."),
]

if __name__ == "__main__":
    OUT.write_text(json.dumps({"note": __doc__.strip().splitlines()[0], "results": K,
                               "not_checkable_as_printed": NOT_CHECKABLE}, indent=1, ensure_ascii=False), encoding="utf8")
    print(len(K), dict(Counter(k["doc"] for k in K)))
