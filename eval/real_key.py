"""Hand-made answer key for the 8 open-access papers in data/real (writes data/real/key.json).

Each entry is one result whose test statistic, degrees of freedom (none for z) and p-value are
printed together, so it can be checked as printed. Typed from the article text (Europe PMC
full-text XML) and checked against the PDF, before the model was run on these papers.
Labels (ok / inconsistent / decision error) are computed by eval/score_real.py with scipy.

  python eval/real_key.py
"""
import json, pathlib
from collections import Counter

OUT = pathlib.Path(__file__).resolve().parents[1] / "data" / "real" / "key.json"
K = []


def add(doc, where, test, stat, df1, df2, rel, p, quote):
    K.append(dict(doc=doc, where=where, test=test, stat=stat, df1=df1, df2=df2, p_rel=rel, p=p, quote=quote))


# r01 Howe, Fay, Saletta and Hovy (2023)
add("r01", "text", "t", "9.12", "88.9", None, "<", "0.001", "This difference was statistically significant, t(88.9) = 9.12, p < 0.001.")
add("r01", "text", "t", "0.06", "97.7", None, "=", "0.95", "This difference was not statistically different, t(97.7) = 0.06, p = 0.95.")
for s1, d1, p1, r1, s2, p2, r2 in [("14.1", "49.9", "0.001", "<", "11.8", "0.001", "<"),
                                   ("15.5", "49.2", "0.001", "<", "12.8", "0.001", "<"),
                                   ("12.1", "48.3", "0.001", "<", "8.2", "0.001", "<"),
                                   ("13.2", "47.1", "0.001", "<", "10.8", "0.001", "<"),
                                   ("12.6", "49.6", "0.001", "<", "10.2", "0.001", "<"),
                                   ("1.08", "48.4", "0.29", "=", "0.5", "0.62", "="),
                                   ("11.3", "49.0", "0.001", "<", "19.0", "0.001", "<")]:
    add("r01", "table", "t", s1, d1, None, r1, p1, f"Table 2, Survey 1: t({d1}) = {s1}, p {r1} {p1}")
    add("r01", "table", "t", s2, "399", None, r2, p2, f"Table 2, Survey 2: t(399) = {s2}, p {r2} {p2}")

# r02 Bartenschlager and Jansen (2023)
add("r02", "text", "chi2", "1.62", "4", None, "=", "0.805", "chi-square(4) = 1.62, p = 0.805")
add("r02", "text", "F", "5.23", "1", "158", "=", "0.024", "For PA, a main effect of condition emerged, F(1, 158) = 5.23, p = 0.024")
add("r02", "text", "F", "3.02", "1", "158", "=", "0.084", "F(1, 158) = 3.02, p = 0.084")
add("r02", "text", "F", "5.76", "1", "158", "=", "0.018", "F(1, 158) = 5.76, p = 0.018")
add("r02", "text", "F", "71.16", "1", "158", "<", "0.001", "the main effect of time was significant, F(1, 158) = 71.16, p < 0.001")
add("r02", "text", "chi2", "2.41", "2", None, "=", "0.299", "LR-test ... chi-square(2) = 2.41, p = 0.299")
add("r02", "text", "chi2", "0.18", "1", None, "=", "0.673", "the LR-test was not significant, chi-square(1) = 0.18, p = 0.673")
add("r02", "text", "chi2", "0.51", "1", None, "=", "0.477", "the LR-test showed no significant result, chi-square(1) = 0.51, p = 0.477")
add("r02", "text", "chi2", "0.151", "1", None, "=", "0.698", "chi-square(1) = 0.151, p = 0.698")

# r03 Estabrooks, Sohail, Song and Desmarais (2023)
add("r03", "text", "F", "51.297", "2", "240", "<", "0.001", "main effect of scale, F(2, 240) = 51.297, p < 0.001")
add("r03", "text", "t", "6.663", "122", None, "<", "0.001", "verbalizer subscale [M = 2.95, t(122) = 6.663, p < 0.001]")
add("r03", "text", "t", "9.485", "122", None, "<", "0.001", "spatial-visualizer subscale [M = 2.67, t(122) = 9.485, p < 0.001]")
add("r03", "text", "t", "3.610", "122", None, "<", "0.001", "verbalizer scale [t(122) = 3.610, p < 0.001]")
add("r03", "text", "t", "2.512", "80", None, "=", "0.014", "t(80) = 2.512, p = 0.014, Cohen's d = 0.229")
add("r03", "text", "F", "136.427", "1", "120", "<", "0.001", "main effect of congruence, F(1,120) = 136.427, p < 0.001")
add("r03", "text", "F", "413.287", "1", "120", "<", "0.001", "main effect of modality order, F(1,120) = 413.287, p < 0.001")
add("r03", "text", "F", "32.047", "1", "120", "<", "0.001", "interaction between the two variables, F(1,120) = 32.047, p < 0.001")
add("r03", "text", "F", "4.326", "1", "120", "<", "0.05", "main effect of modality order F(1,120) = 4.326, p < 0.05")
add("r03", "text", "F", "39.826", "1", "120", "<", "0.001", "congruence and modality order, F(1,120) = 39.826, p < 0.001")
add("r03", "text", "F", "2.68", "4", "118", "=", "0.035", "HV congruent trials F(4, 118) = 2.68, p = 0.035")
add("r03", "text", "F", "2.74", "4", "118", "=", "0.032", "VH congruent trials F(4, 118) = 2.74, p = 0.032")
add("r03", "text", "F", "1.96", "4", "118", "=", "0.106", "HV incongruent trials F(4, 118) = 1.96, p = 0.106")
add("r03", "text", "F", "2.22", "4", "118", "=", "0.071", "VH incongruent trials F(4, 118) = 2.22, p = 0.071")

# r04 Ye, Minato, Sakai, Sumioka, Hamilton and Ishiguro (2023)
for st, rel, p, q in [("8.98", "=", "0.005", "main effect for Digit-type: F(1, 40) = 8.98, p = 0.005"),
                      ("2.58", "=", "0.116", "main effect for Robot (F[1, 40] = 2.58, p = 0.116)"),
                      ("0.14", "=", "0.712", "interaction effect (F[1, 40] = 0.14, p = 0.712)"),
                      ("39.88", "<", "0.001", "Digit-type: F(1, 40) = 39.88, p < 0.001"),
                      ("0.07", "=", "0.793", "Robot was not significant (F[1, 40] = 0.07, p = 0.793)"),
                      ("5.03", "=", "0.031", "interaction effect between the two factors (F[1, 40] = 5.03, p = 0.031")]:
    add("r04", "text", "F", st, "1", "40", rel, p, q)
add("r04", "text", "t", "-1.56", "40", None, "=", "0.127", "interactive and noninteractive robot (t[40] = -1.56, p = 0.127)")
add("r04", "text", "t", "1.50", "40", None, "=", "0.142", "mirror-reversed digits (t[40] = 1.50, p = 0.142)")
for st, rel, p, q in [("82.77", "<", "0.001", "main effect of Digit-type (F(1, 40) = 82.77, p < 0.001"),
                      ("1.18", "=", "0.285", "main effect of Robot-type (F[1, 40] = 1.18, p = 0.285)"),
                      ("0.328", "=", "0.570", "interaction of these two factors (F[1, 40] = 0.328, p = 0.570)")]:
    add("r04", "text", "F", st, "1", "40", rel, p, q)
add("r04", "text", "t", "2.42", "40", None, "=", "0.02", "Intrinsic Motivation Inventory: t(40) = 2.42, p = 0.02")
add("r04", "text", "t", "3.06", "40", None, "=", "0.004", "Group Identification Questionnaire: t(40) = 3.06, p = 0.004")
add("r04", "text", "t", "3.78", "40", None, "=", "0.001", "Godspeed Questionnaire: t(40) = 3.78, p = 0.001")

# r05 Saito, Sato and Yoshikawa (2023)
add("r05", "text", "F", "2.18", "5", "35", "=", "0.079", "F(5,35) = 2.18, p = 0.079 for male faces")
add("r05", "text", "F", "1.05", "5", "30", "=", "0.41", "F(5,30) = 1.05, p = 0.41 for female faces")
add("r05", "text", "F", "1.22", "1", "107", "=", "0.272", "[F(1,107) = 1.22, p = 0.272, eta2 = 0.01]")

# r06 Chen and Ibasco (2023)
add("r06", "text", "F", "7.89", "1", "81", "=", "0.006", "feeling thermometer scores, F(1, 81) = 7.89, ... p = 0.006")
add("r06", "text", "F", "8.12", "1", "81", "=", "0.006", "stereotypes directed towards the outgroup, F(1, 81) = 8.12, ... p = 0.006")
add("r06", "text", "t", "7.30", "82", None, "=", "0.000", "empathy for the PRC Chinese, t(82) = 7.30, ... p = 0.000")
add("r06", "text", "t", "0.16", "82", None, "=", "0.87", "situational attributions ..., t(82) = 0.16, ... p = 0.87")
add("r06", "text", "F", "44.90", "4", "79", "=", "0.000", "feeling thermometer scores was significant, F(4, 79) = 44.90, R2 = 0.69, p = 0.000")
add("r06", "text", "t", "2.81", "82", None, "=", "0.006", "total effect of VRPT was significant, b = 7.58, SE = 2.70, t(82) = 2.81, p = 0.006")
add("r06", "text", "t", "0.35", "82", None, "=", "0.73", "direct effect ..., b = 1.18, SE = 3.38, t(82) = 0.35, p = 0.73")
add("r06", "text", "F", "26.03", "4", "79", "=", "0.000", "semantic-differential stereotypes was also significant, F(4, 79) = 26.03, R2 = 0.57, p = 0.000")
add("r06", "text", "t", "0.98", "82", None, "=", "0.329", "non-significant direct effect, b = 0.18, SE = 0.19, t(82) = 0.98, p = 0.329")

# r07 Teh and Yap (2023)
add("r07", "text", "t", "14.07", "19", None, "<", ".001", "higher social language scores ..., t(19) = 14.07, p < .001")
add("r07", "text", "F", "16.20", "1", "38", "<", ".001", "2-way interaction of social engagement x group, F(1, 38) = 16.20, p < .001")
add("r07", "text", "F", "260.47", "1", "38", "<", ".001", "main effects of social engagement F(1, 38) = 260.47, p < .001")
add("r07", "text", "F", "7.54", "1", "38", "<", ".01", "and group F(1, 38) = 7.54, p < .01")
add("r07", "text", "F", "11.98", "1", "38", "<", ".001", "difference between groups in the high-social condition (F(1, 38) = 11.98, p < .001")
add("r07", "table", "t", "8.69", "19", None, "<", ".001", "Table 3, ASD row: t(19) = 8.69, p < .001, d = 1.94")
add("r07", "table", "t", "14.07", "19", None, "<", ".001", "Table 3, TD row: t(19) = 14.07, p < .001, d = 3.15")

# r08 Townsend et al. (2020), Table 1 (z tests have no df)
for st, rel, p, row in [("-0.15", "=", "0.88", "Clinical Frailty Scale"),
                        ("-1.40", "=", "0.16", "Total Number of Medical Comorbidities"),
                        ("-1.35", "=", "0.18", "Total Number of Regular Medications"),
                        ("-9.52", "<", "0.001", "Physical Fatigue"),
                        ("-5.91", "<", "0.001", "Psychological Fatigue")]:
    add("r08", "table", "z", st, None, None, rel, p, f"Table 1, {row}: z = {st}, p {rel} {p}")

NOT_CHECKABLE = [
    dict(doc="r02", what="Table 2 (mixed model): 33 rows with estimate, SE, t and p", why="No degrees of freedom printed."),
    dict(doc="r04", what="r = 0.315, p = 0.045 (text) and the Table 3 correlations",
         why="No df or N printed with the result."),
    dict(doc="r05", what="t = -1.72, p = 0.046 and t = -0.05, p = 0.480 (regression, text)",
         why="No df printed. By hand with df about 107, two-sided p would be .088 and .96; the printed values "
             "match one-sided p (.044 and .48). The paper does not say the test was one-sided."),
    dict(doc="r06", what="t = 2.85, p = 0.006 (text)",
         why="No df in that clause. With the df of the other clauses (82), two-sided p = .0055: consistent."),
    dict(doc="r07", what="r = .67, p < .001 (240 words) and the Table 1 group comparisons (t without df)",
         why="No df printed. By hand with df 38 the Table 1 rows are consistent, except Age: t = -0.47 gives "
             "two-sided p = .64 (.637 to .645 with rounding), printed .65, a rounding-level difference."),
    dict(doc="r08", what="Table 1: t = 0.16, p = 0.44; t = -0.09, p = 0.54; t = -12.8; t = -18.6; three chi-square values",
         why="No df printed. By hand with df 126 (N = 128): t = 0.16 gives two-sided p = .87 and t = -0.09 gives .93; "
             "the printed .44 and .54 look like one-sided values. With df 1 (2 x 2 tables) the chi-square values "
             "9.95 (p = .0016) and 5.18 (p = .023) are consistent with the printed p."),
]

if __name__ == "__main__":
    OUT.write_text(json.dumps({"note": __doc__.strip().splitlines()[0], "results": K,
                               "not_checkable_as_printed": NOT_CHECKABLE}, indent=1, ensure_ascii=False), encoding="utf8")
    print(len(K), dict(Counter(k["doc"] for k in K)))
