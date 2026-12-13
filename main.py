"""
Lab Sample and Test Management System
Roles : Admin, Technician, Doctor, Patient
Data  : users.csv, samples.csv, tests.csv (created automatically)
Log   : activity_log.txt (every login, change and error is written here)
Needs : pip install pandas numpy matplotlib
"""

import os
import secrets
from abc import ABC, abstractmethod
from datetime import datetime

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

""" Constants """
LOG_FILE = "activity_log.txt"
ROLES = ("Admin", "Technician", "Doctor", "Patient")
STATUSES = ("PENDING", "COMPLETED", "APPROVED")
VISIBLE_TO_PATIENT = ("APPROVED")
#This is to make sure that patients can only see the test's results that are approved.
TESTS = {
    "Vitals" : "Blood Pressure",
    "Blood" : "Blood sugar (fasting)",
    "Urine" : "Urine Sugar",
}
#The type of test that can be performed on the sample.
SAMPLE_TYPES = tuple(TESTS) #tuples so that they cannot be changed later on.
#FILES dictionary contains the names of the files and their respective columns to be created in future if they do not exist.
FILES = {
    "users.csv" : ["username", "password", "role", "full_name", "phone"],
    "sample.csv" : ["sample_id", "patient", "type", "date"],
    "tests.csv" : ["test_id", "sample_id", "name", "result", "value", "condition", "status"]
}