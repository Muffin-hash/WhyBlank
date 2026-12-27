"""Fixed reference information: NODI codes, statuses and column names."""


VERSION = "1.0"


API_URL = "https://echodata.epa.gov/echo/eff_rest_services.download_effluent_chart"


# NODI codes, descriptions and status, from EPA's "ICIS-NPDES DMR Summary and Data
# Element Dictionary" (page dated 5 Nov 2026). The 4th field (group) is this tool's
# own grouping to help exploration. It is NOT an EPA category.
NODI = {
    "1": ("Wrong Flow", "Inactive", "Other"),
    "2": ("Operation Shutdown", "Active", "No discharge / not required"),
    "3": ("Special Report Attached", "Active", "Reporting / administrative"),
    "4": ("Discharge to Lagoon/Groundwater", "Inactive", "No discharge / not required"),
    "5": ("Frozen Conditions", "Inactive", "Conditions prevented sampling"),
    "6": ("State-specific No Data Indicator - Invalid", "Active", "State-specific"),
    "7": ("No Influent", "Active", "No discharge / not required"),
    "8": ("Other (See Comments)", "Inactive", "Other"),
    "9": ("Conditional Monitoring - Not Required This Period", "Active", "No discharge / not required"),
    "A": ("General Permit Exemption", "Active", "No discharge / not required"),
    "B": ("Below Detection Limit/No Detection", "Active", "Below detection"),
    "C": ("No Discharge", "Active", "No discharge / not required"),
    "D": ("Lost Sample/Data Not Available", "Inactive", "Sampling or lab problem"),
    "E": ("Failed to Sample/Required Analysis Not Conducted", "Active", "Sampling or lab problem"),
    "F": ("Insufficient Flow for Sampling", "Active", "Conditions prevented sampling"),
    "G": ("Sampling Equipment Failure", "Inactive", "Sampling or lab problem"),
    "H": ("Invalid Test", "Inactive", "Sampling or lab problem"),
    "I": ("Land Applied", "Active", "No discharge / not required"),
    "J": ("Recycled - Water-Closed System", "Inactive", "No discharge / not required"),
    "K": ("Natural Disaster", "Inactive", "Conditions prevented sampling"),
    "L": ("DMR Received but not Entered", "Inactive", "Reporting / administrative"),
    "M": ("Laboratory Error", "Inactive", "Sampling or lab problem"),
    "N": ("Not Constructed", "Active", "No discharge / not required"),
    "P": ("Laboratory Error or Invalid Test", "Active", "Sampling or lab problem"),
    "Q": ("Not Quantifiable", "Active", "Other"),
    "R": ("Administratively Resolved", "Active", "Reporting / administrative"),
    "S": ("Fire Conditions", "Inactive", "Conditions prevented sampling"),
    "T": ("Environmental Conditions - Monitoring Not Possible", "Active", "Conditions prevented sampling"),
    "V": ("Weather Related", "Inactive", "Conditions prevented sampling"),
    "W": ("Dry Lysimeter/Well", "Active", "Conditions prevented sampling"),
    "X": ("Parameter/Value Not Reported", "Active", "Reporting / administrative"),
    "Y": ("State-specific No Data Indicator - Valid", "Active", "State-specific"),
    "Z": ("COVID19 valid Mar - Aug 2020 monitoring", "Inactive", "Other"),
}


STATUS_HELP = {
    "MEASURED": "A number was reported (a reported 0 counts as a number).",
    "NON_NUMERIC_RESULT": "No number, but a 'too numerous to count' qualifier was reported.",
    "MISSING_WITH_REASON": "No number; the record carries a NODI code explaining why.",
    "MISSING_UNKNOWN_CODE": "No number; the NODI code is not in this tool's reference table.",
    "MISSING_OVERDUE_IN_ECHO": "No number or NODI code; ECHO records a D80/D90 non-receipt code.",
    "NOT_YET_DUE": "No number yet, and the DMR due date is after the as-of date.",
    "OPTIONAL_NOT_REPORTED": "No number; the record says monitoring is optional.",
    "MISSING_UNEXPLAINED": "No number, NODI code or D80/D90. The data shows no reason. Review it.",
    "NO_SCHEDULED_PERIOD": "No number and no monitoring period (unscheduled limit set).",
    "UNREADABLE_VALUE": "The value field is not a single number. Check the source.",
    "CONFLICT_VALUE_AND_NODI": "Both a number and a NODI code are present. Check the source.",
}


REQUIRED = ["npdes_id", "perm_feature_nmbr", "parameter_code",
            "monitoring_period_end_date", "dmr_value_nmbr", "nodi_code"]


OPTIONAL = ["parameter_desc", "monitoring_location_code", "monitoring_location_desc",
            "statistical_base_code", "statistical_base_short_desc", "value_type_code",
            "limit_id", "limit_set_id", "limit_season_id", "limit_value_nmbr",
            "dmr_form_value_id", "dmr_value_qualifier_code", "dmr_unit_desc",
            "dmr_due_date", "value_received_date", "violation_code", "nodi_desc",
            "optional_monitoring_flag", "stay_type_code", "nmbr_of_report"]


SERIES = ["npdes_id", "perm_feature_nmbr", "parameter_code", "monitoring_location_code",
          "statistical_base_code", "value_type_code"]


SHOW = ["npdes_id", "perm_feature_nmbr", "parameter_code", "parameter_desc",
        "monitoring_location_desc", "statistical_base_short_desc", "value_type_code",
        "monitoring_period_end_date", "status", "nodi_code", "reason", "reason_group",
        "violation_code", "rule"]
