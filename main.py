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