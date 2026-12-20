"""Metadata for every source file: which exam/year/stage it is and how to parse it."""
import csv, re, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# exam code per state (used in refs like "RJS 2015")
EXAM = {
    "UP": "UP PCS-J", "RJ": "RJS", "BR": "BJS", "DL": "DJS", "MP": "MPCJ", "HR": "HCS-JB",
    "PB": "PCS-JB", "UK": "UJS", "CG": "CGCJ", "JH": "JJS", "HP": "HPJS", "MH": "MHCJ",
    "OD": "OJS", "WB": "WBJS", "GJ": "GJCJ", "KA": "KACJ", "KL": "KLJS", "TN": "TNCJ", "TS": "TSCJ",
    "AP": "APCJ", "AS": "AJS", "ML": "MLJS", "TR": "TRJS", "MN": "MNJS", "SK": "SKJS", "MZ": "MZJS",
    "GA": "GOACJ", "JK": "JKCJ", "NL": "NLJS", "AR": "ARJS",
}
STATE_NAME = {
    "UP": "Uttar Pradesh", "RJ": "Rajasthan", "BR": "Bihar", "DL": "Delhi", "MP": "Madhya Pradesh",
    "HR": "Haryana", "PB": "Punjab", "UK": "Uttarakhand", "CG": "Chhattisgarh", "JH": "Jharkhand",
    "HP": "Himachal Pradesh", "MH": "Maharashtra", "OD": "Odisha", "WB": "West Bengal", "GJ": "Gujarat", "KA": "Karnataka",
    "KL": "Kerala", "TN": "Tamil Nadu", "TS": "Telangana", "AP": "Andhra Pradesh", "AS": "Assam", "ML": "Meghalaya",
    "TR": "Tripura", "MN": "Manipur", "SK": "Sikkim", "MZ": "Mizoram", "GA": "Goa", "JK": "Jammu & Kashmir",
    "NL": "Nagaland", "AR": "Arunachal Pradesh",
}
PREFIX = [
    (r"^(uppcs-j|up-pcs-j|uttar-pradesh)", "UP"), (r"^(rajasthan|rjs)", "RJ"), (r"^(bihar|bpsc|32-bjs)", "BR"),
    (r"^(delhi|djs)", "DL"), (r"^madhya", "MP"), (r"^haryana", "HR"), (r"^punjab", "PB"),
    (r"^uttarakhand", "UK"), (r"^(chhattisgarh|cg-cj)", "CG"), (r"^jharkhand", "JH"),
    (r"^(himachal|hp-pyp)", "HP"), (r"^(maharashtra|mpsc|ma-cjp)", "MH"), (r"^odisha", "OD"), (r"^west-bengal", "WB"),
    (r"^gujarat", "GJ"), (r"^karnataka", "KA"), (r"^kerala", "KL"), (r"^tamil", "TN"), (r"^telangana", "TS"),
    (r"^andhra", "AP"), (r"^assam", "AS"), (r"^meghalaya", "ML"), (r"^tripura", "TR"), (r"^manipur", "MN"),
    (r"^sikkim", "SK"), (r"^mizoram", "MZ"), (r"^goa", "GA"), (r"^(jammu|j-?k)", "JK"), (r"^nagaland", "NL"),
    (r"^arunachal", "AR"),
]


def from_filename(fn):
    """Guess (state, year, stage, variant) from a descriptive file name."""
    n = fn.lower()
    st = next((s for p, s in PREFIX if re.search(p, n)), None)
    y = re.search(r"(20\d\d)", n)
    stage = "Mains" if "mains" in n else ("Key" if re.search(r"answer|key", n) else "Prelims")
    var = ""
    m = re.search(r"20\d\d-(i{1,2})-", n)
    if m:
        var = m.group(1).upper()
    return st, (int(y.group(1)) if y else None), stage, var


def load_downloads():
    rows = {}
    for r in csv.reader(open(os.path.join(ROOT, "data", "downloads.tsv")), delimiter="\t"):
        if len(r) >= 4 and r[3] == "ok":
            rows.setdefault(r[2], []).append(r[1])
    return rows


def ref(state, year, var=""):
    s = f"{EXAM[state]} {year}"
    return s + (f" ({var})" if var else "")
